"""Run retrieval systems over an evaluation set and score them.

For every (system, question): the top 20 chunks (id, document, range, heading, page),
the latency, and the scores of evalset.score. Raw per-question output goes to
<out>/<system>.jsonl (the brief asks for it), the summary to <out>/summary.md and
summary.json, broken down by question -> answer language, answer file type and
question kind.

Systems are named <mode>[+rerank][+jur]@<index>, e.g. hybrid@chunks-structure or
wide+rerank+jur@chunks-structure (served); modes are the Searcher methods (bm25,
dense, hybrid, per_language, bilingual, bilingual_union, bilingual_union_dense, wide) and
agent (sdrag.agent).
"+rerank" reorders the first stage's candidates with the LLM reranker (20 for most modes,
30 for bilingual_union, about 70 for wide, 78 at most); "+jur" first asks
which country's law the question is about and searches only that country's statutes
(retrieval/jurisdiction.py, as served). --llm picks the model for these LLM steps.

Cost per query: tokens actually sent, at list prices (PRICES; US on-demand list
prices from third-party trackers, 2026-11-12: Sydney may be somewhat higher).

Latency is measured end to end from this process against the local OpenSearch, so
it includes the query embedding call to Bedrock (no embedding cache here, so every
system pays its own call, as a deployed service would).

    cd backend && AWS_PROFILE=<profile> uv run python ../eval/run_retrieval.py \\
        --set ../data/eval/labor_gen_dev.jsonl --systems bm25@chunks-structure hybrid@chunks-structure

The untouched test set is three files, each run and summarized on its own:
mixed_gen_test.jsonl, mixed_gen_test_supplement.jsonl (its scanned tables and US
statute + regulation pairs, 2026-11-29) and mixed_real_test.jsonl.
"""

import argparse
import json
import statistics
import time
from collections import defaultdict
from dataclasses import asdict
from pathlib import Path

from evalset import LLM_CACHE, disagreeing, doc_texts, load_items, score
from opensearchpy import OpenSearch
from sample_passages import set_docs

from sdrag.agent.search import SearchAgent, add_agent_hits
from sdrag.common.config import settings
from sdrag.common.llm import BedrockChat, CachedChat
from sdrag.retrieval.embed import TitanEmbedder
from sdrag.retrieval.index import PUBLIC, list_documents
from sdrag.retrieval.jurisdiction import jurisdiction
from sdrag.retrieval.rerank import LlmReranker, LlmTranslator
from sdrag.retrieval.search import Searcher
from sdrag.service import is_other_country

DEPTH = 20
# USD per 1M tokens (input, output)
PRICES = {
    "amazon.titan-embed-text-v2:0": (0.02, 0.0),
    # ap-southeast-2 on-demand list prices, AWS Price List API, 2026-11-14
    "zai.glm-4.7": (0.62, 2.27),
    "zai.glm-5": (1.03, 3.30),
    "deepseek.v3.2": (0.64, 1.91),
    "openai.gpt-oss-120b-1:0": (0.155, 0.62),
    "qwen.qwen3-next-80b-a3b": (0.15, 1.20),
    "qwen.qwen3-235b-a22b-2507-v1:0": (0.22, 0.88),  # not in the price list: estimate
}


class Meter:
    """Token totals of the embedder and the LLMs, read before and after each query.
    `read` gives the embedder's input tokens, then each chat's input and output tokens;
    the cost of their difference is priced per model."""

    def __init__(self, embedder, chat, *more):
        self.embedder, self.chats = embedder, [chat, *more]

    def read(self) -> tuple[int, ...]:
        toks = [self.embedder.input_tokens]
        for c in self.chats:
            toks += [c.input_tokens, c.output_tokens]
        return tuple(toks)

    def cost(self, used: tuple[int, ...]) -> float:
        e_in = PRICES[self.embedder.model_id][0]
        total = used[0] * e_in
        for i, c in enumerate(self.chats):
            c_in, c_out = PRICES.get(c.model_id, (0.0, 0.0))
            total += used[1 + 2 * i] * c_in + used[2 + 2 * i] * c_out
        return total / 1e6


def run_system(system: str, items, client, embedder, chat, rerank_chat=None,
               aux_chat=None, sink=None) -> list[dict]:  # fmt: skip
    """rerank_chat: the reranker's model when it is not `chat`'s; aux_chat: the chat
    for translation, jurisdiction and statute terms (a cached one keeps them the same
    across runs that compare rerankers); sink: called with each row as it is made (main
    writes it to disk at once, so a failure mid-run keeps the rows already paid for)."""
    aux = aux_chat or chat
    spec, index = system.split("@")
    mode, *stages = spec.split("+")
    # the public corpus only: user uploads in the same index must not change the scores
    searcher = Searcher(client, index, embedder, LlmTranslator(aux), owners=[PUBLIC])
    reranker = LlmReranker(rerank_chat or chat) if "rerank" in stages else None
    by_country = "jur" in stages  # the served filter: the question's country only
    agent = None
    if mode == "agent":
        docs = list_documents(client, index, [PUBLIC])
        agent = SearchAgent(chat.client, chat.model_id, searcher, docs)
        all_docs = docs
    chats = [chat] + ([rerank_chat] if rerank_chat else [])
    meter = Meter(embedder, *chats)
    rows = []
    for item in items:
        before = meter.read()
        t0 = time.perf_counter()
        steps = None
        country = searcher.country = jurisdiction(aux, item.question) if by_country else None
        if agent:
            # as served: the agent's document list matches what it can search, set again
            # for every question (a question with no country must not keep the list of
            # the question before it)
            if country:
                agent.documents = [d for d in all_docs if not is_other_country(d, country)]
            else:
                agent.documents = all_docs
            pool = None
            if (
                "pool" in stages
            ):  # agent+pool: on top of the basic mode's wide pool, as served
                pool = searcher.wide(item.question, size=DEPTH)
                queries = list(searcher.last_queries)
            res = agent.run(item.question)
            hits, steps = res.hits[:DEPTH], res.steps
            if pool is not None:
                hits = add_agent_hits(pool, hits)
                searcher.last_queries = queries + [
                    q for q in searcher.last_queries if q not in queries
                ]
            chat.input_tokens += res.input_tokens  # the agent calls Converse itself
            chat.output_tokens += res.output_tokens
        elif mode.removeprefix("bilingual")[:1].isdigit():  # bilingual0.5: translation weight 0.5
            hits = searcher.bilingual(
                item.question, size=DEPTH, translation_weight=float(mode.removeprefix("bilingual"))
            )
        else:
            hits = getattr(searcher, mode)(item.question, size=DEPTH)
        if reranker:
            hits = reranker.rerank(item.question, hits, searcher.last_queries or None)
            searcher.last_queries = []
        latency_ms = 1000 * (time.perf_counter() - t0)
        used = tuple(a - b for a, b in zip(meter.read(), before, strict=True))
        retrieved = [
            {k: h.source.get(k) for k in ("doc_id", "start", "end", "heading", "page_start")}
            | {"chunk_id": h.chunk_id}
            for h in hits
        ]
        scores = score(retrieved, item.gold, item.also)
        rows.append({
            "qid": item.qid, "question": item.question, "latency_ms": round(latency_ms, 1),
            "embed_tokens": used[0], "llm_tokens": list(used[1:]),
            "cost_usd": meter.cost(used),
            **({"country": country} if by_country else {}),
            "scores": asdict(scores), "retrieved": retrieved,
        } | ({"agent_steps": steps} if steps is not None else {}))  # fmt: skip
        if sink:
            sink(rows[-1])
    return rows


DISAGREE = disagreeing()


REALESTATE_DOCS = set_docs("realestate")


def slice_values(item, texts) -> dict[str, str]:
    """The report's breakdowns: question -> answer language, file type, kind (generated
    or real), field (from the gold documents; it matches every real item's meta.field)."""
    a_langs = "+".join(sorted(item.answer_langs(texts)))
    ftypes = "+".join(sorted(item.file_types(texts)))
    field = "realestate" if any(g.doc_id in REALESTATE_DOCS for g in item.gold) else "labor"
    out = {"all": "all", "lang": f"{item.q_lang}->{a_langs}", "file_type": ftypes,
           "kind": item.kind, "field": field}  # fmt: skip
    # generated items: do the writer's and the checker's answers agree (answer_agreement.py)
    if DISAGREE is not None and item.source.startswith("generated"):
        out["answers"] = "disagree" if item.qid in DISAGREE else "agree"
    return out


METRICS = [("span_hit", 1), ("span_hit", 5), ("span_hit", 10), ("span_recall", 10),
           ("span_mrr", None), ("span_ndcg10", None), ("doc_hit", 10)]  # fmt: skip


def metric(row: dict, name: str, k) -> float:
    v = row["scores"][name]
    if k is None:
        return v
    return v[k] if k in v else v[str(k)]  # int keys in memory, str keys after JSON


def summarize(results: dict[str, list[dict]], items, texts) -> dict:
    slices_by_qid = {item.qid: slice_values(item, texts) for item in items}
    out: dict = {}
    for system, rows in results.items():
        cells: dict[tuple, list[dict]] = defaultdict(list)
        for r in rows:
            for g, v in slices_by_qid[r["qid"]].items():
                cells[(g, v)].append(r)
        out[system] = {
            f"{g}={v}": {
                "n": len(rs),
                **{f"{m}@{k}" if k else m: round(statistics.mean(metric(r, m, k) for r in rs), 4)
                   for m, k in METRICS},
                "latency_ms_p50": round(statistics.median(r["latency_ms"] for r in rs), 1),
                "latency_ms_p95": round(sorted(r["latency_ms"] for r in rs)[int(0.95 * (len(rs) - 1))], 1),
                "cost_usd_per_query": statistics.mean(r["cost_usd"] for r in rs),
            }
            for (g, v), rs in sorted(cells.items())
        }  # fmt: skip
    return out


def to_markdown(summary: dict) -> str:
    cols = [f"{m}@{k}" if k else m for m, k in METRICS]
    lines = []
    keys = sorted({c for s in summary.values() for c in s}, key=lambda c: (c != "all=all", c))
    for cell in keys:
        lines.append(f"\n### {cell}\n")
        lines.append("| system | n | " + " | ".join(cols) + " | p50 ms | p95 ms |")
        lines.append("|---" * (len(cols) + 4) + "|")
        for system, s in summary.items():
            if cell in s:
                c = s[cell]
                lines.append(f"| {system} | {c['n']} | " + " | ".join(f"{c[x]:.3f}" for x in cols)
                             + f" | {c['latency_ms_p50']:.0f} | {c['latency_ms_p95']:.0f} |")  # fmt: skip
    return "\n".join(lines) + "\n"


def stored(folder: Path) -> dict[str, list[dict]]:
    """A set's result rows per system label (an interrupted run's empty file left out)."""
    results = {p.stem: [json.loads(x) for x in p.read_text("utf-8").splitlines() if x]
               for p in sorted(folder.glob("*.jsonl"))}  # fmt: skip
    return {k: v for k, v in results.items() if v}


def combined_summary(sets: list[Path], out: Path | None, texts) -> None:
    """One summary over several sets' stored rows (no searches): the generated and the
    real test set reported together, weighted by question, latency percentiles over all
    rows. Only systems run on every set are included."""
    folders = [s.parent / "results" / "retrieval-70docs" / s.stem for s in sets]
    per_set = [stored(f) for f in folders]
    systems = sorted(set.intersection(*(set(r) for r in per_set)))
    items = [it for s in sets for it in load_items(s)]
    if len({it.qid for it in items}) != len(items):
        raise SystemExit("the sets share question ids: cannot combine")
    results = {k: [r for rs in per_set for r in rs[k]] for k in systems}
    out = out or sets[0].parent / "results" / "retrieval-70docs" / "+".join(s.stem for s in sets)
    out.mkdir(parents=True, exist_ok=True)
    summary = summarize(results, items, texts)
    (out / "summary.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False), "utf-8")
    (out / "summary.md").write_text(to_markdown(summary), "utf-8")
    skipped = sorted(set().union(*per_set) - set(systems))
    print(to_markdown({s: {"all=all": v["all=all"]} for s, v in summary.items()}))
    print(f"-> {out}" + (f"; not on every set, left out: {skipped}" if skipped else ""))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--set", type=Path, nargs="+", required=True,
                        help="several sets (no --systems): one summary over their stored rows, "
                             "e.g. the generated and real test sets together")  # fmt: skip
    parser.add_argument("--systems", nargs="*", default=[], help="none: only rebuild the summary")
    parser.add_argument(
        "--out", type=Path, help="default: ../data/eval/results/retrieval-70docs/<set name>"
    )
    parser.add_argument("--llm", default="zai.glm-4.7", help="reranker and translator model")
    parser.add_argument(
        "--rerank-llm", help="another model for the reranker only (labels ~rr-<model>)"
    )
    parser.add_argument("--cache-aux", action="store_true",
                    help="cache translation, jurisdiction and statute-terms replies (LLM_CACHE), "
                         "so runs comparing rerankers share them")  # fmt: skip
    args = parser.parse_args()
    texts = doc_texts()
    if len(args.set) > 1:
        if args.systems:
            raise SystemExit("several sets: summary only (run the systems per set)")
        return combined_summary(args.set, args.out, texts)
    args.set = args.set[0]
    items = load_items(args.set)
    out = args.out or args.set.parent / "results" / "retrieval-70docs" / args.set.stem
    out.mkdir(parents=True, exist_ok=True)
    client = OpenSearch(hosts=[settings.opensearch_url], timeout=60)
    embedder = TitanEmbedder(settings.embed_model, settings.aws_region, settings.embed_dims)
    chat = BedrockChat(args.llm, settings.aws_region)
    aux = CachedChat(chat, LLM_CACHE) if args.cache_aux else None
    rerank_chat = BedrockChat(args.rerank_llm, settings.aws_region) if args.rerank_llm else None
    for system in args.systems:
        uses_llm = "+rerank" in system or system.startswith(("bilingual", "agent"))
        label = f"{system}~{args.llm.split('.', 1)[1]}" if uses_llm else system  # e.g. ~glm-4
        if rerank_chat and "+rerank" in system:
            label += f"~rr-{args.rerank_llm.split('.', 1)[1].split(':')[0]}"
        # Rows go to <label>.jsonl.partial as they are made. Run again after a failure,
        # and the questions already there are not asked again (they were paid for).
        # The file becomes <label>.jsonl, in the set's order, when every question is in.
        partial = out / f"{label}.jsonl.partial"
        done = {}
        if partial.exists():
            for line in partial.read_text("utf-8").splitlines():
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:  # the last line, cut by a kill
                    continue
                done[row["qid"]] = row
            print(f"{label}: {len(done)} questions kept from an interrupted run")
        todo = [it for it in items if it.qid not in done]
        with partial.open("a", encoding="utf-8") as f:

            def write_row(row: dict, f=f, done=done) -> None:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
                f.flush()
                done[row["qid"]] = row

            run_system(system, todo, client, embedder, chat, rerank_chat, aux, sink=write_row)
        rows = [done[it.qid] for it in items]
        (out / f"{label}.jsonl").write_text(
            "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), "utf-8"
        )
        partial.unlink()
        print(f"{label}: done ({len(rows)} questions)")
    # the summary covers every system run on this set so far, not only this run's
    results = stored(out)
    summary = summarize(results, items, texts)
    (out / "summary.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False), "utf-8")
    (out / "summary.md").write_text(to_markdown(summary), "utf-8")
    print(to_markdown({s: {"all=all": v["all=all"]} for s, v in summary.items()}))


if __name__ == "__main__":
    main()
