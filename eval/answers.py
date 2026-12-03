"""Answer quality: correct, grounded in what it cites, citing the gold, declining when
the corpus has no answer.

Runs the served pipeline (service.RagService, basic mode) on a stratified sample of
the test set and on every real question the corpus cannot answer (``--set labor``),
or on the real-estate test set and its unanswerable real questions (``--set realestate``), then:

- correctness (judge vs the reference answer and its passage, eval/judges.py):
  correct | partial | wrong | no_answer
- groundedness (judge vs the cited sources' text): supported | partly | unsupported,
  i.e. does the answer say anything its citations do not
- citation hit (computed): does a cited chunk overlap a gold or also span
- unanswerable questions: does the answer decline (judge: declined | answered)

The judge is DeepSeek V3.2, of neither the answer model's (GLM) nor the question
writer's (Qwen) family; its prompts are below. Outputs per item and a summary go to
data/eval/results/answers/<version>/ (one folder per measured version).

    cd backend && AWS_PROFILE=... uv run python ../eval/answers.py --version v6-country-filter [--n 100]
"""

import argparse
import datetime as dt
import json
import random
import statistics
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from evalset import DATA, LLM_CACHE, Item, disagreeing, doc_texts, load_items, overlaps, reference
from judges import correct_prompt, correct_user, correct_user_v3, wide_passage
from sample_passages import set_docs

from sdrag.agent.answer import KST
from sdrag.common.config import settings
from sdrag.common.llm import BedrockChat, CachedChat, parse_json
from sdrag.common.search_client import make_client
from sdrag.retrieval.embed import TitanEmbedder
from sdrag.service import RagService

RESULTS = DATA / "eval" / "results" / "answers"
# --set fresh: (file, part); the supplement is never in the combined column
FRESH_PARTS = (("mixed_gen_test", "generated"), ("mixed_real_test", "real"),
               ("mixed_gen_test_supplement", "supplement"))  # fmt: skip
JUDGE_MODEL = "deepseek.v3.2"
SEED = 20261112

# the correctness judge: eval/judges.py (v2; v1 graded the versions before 2026-11-13)

GROUNDED_SYSTEM = """You check whether an answer is supported by the sources it cites.
Given an answer with [n] citations and the text of those sources, decide:
- "supported": every factual statement in the answer is stated in the cited sources.
- "partly": most is, but at least one statement is not in any cited source.
- "unsupported": the main claim is not in the cited sources.
A statement that the documents do not answer the question counts as supported.
Return only JSON: {"grade": "supported" | "partly" | "unsupported", "why": "<one sentence>"}"""

DECLINE_SYSTEM = """A user asked a question that the document collection cannot answer. Did the answer decline (say the documents do not answer it, possibly pointing to related provisions), or did it answer as if the documents did?
Return only JSON: {"grade": "declined" | "answered", "why": "<one sentence>"}"""


def sample(items, texts, n: int):
    """n items spread over (question language, answer language, file type)."""
    rng = random.Random(SEED)
    cells: dict[tuple, list] = {}
    for it in sorted(items, key=lambda i: i.qid):
        key = (
            it.q_lang,
            "+".join(sorted(it.answer_langs(texts))),
            "+".join(sorted(it.file_types(texts))),
        )
        cells.setdefault(key, []).append(it)
    for v in cells.values():
        rng.shuffle(v)
    out = []
    while len(out) < n and any(cells.values()):
        for k in sorted(cells):
            if cells[k] and len(out) < n:
                out.append(cells[k].pop())
    return out


def judge(llm, system: str, user: str) -> dict:
    out = parse_json(llm.complete(system, user, max_tokens=300).text)
    # a list or a reply without a grade must not stop the summary after a paid run
    return out if isinstance(out, dict) and isinstance(out.get("grade"), str) else {"grade": "unparsed"}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--n", type=int, help="items to sample (labor: 100 unless given; others: all)"
    )
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--version", required=True, help="folder name under results/answers/")
    parser.add_argument("--set", choices=("labor", "realestate", "mixed_real_dev2", "fresh"), default="labor",
                        help="fresh: the untouched test set (mixed_gen_test, its supplement and its real-question part)")  # fmt: skip
    parser.add_argument(
        "--n-test", type=int, help="test items to run (default --n; 0: unanswerable only)"
    )
    parser.add_argument("--fresh-sets", nargs=4, metavar=("GENERATED", "REAL", "SUPPLEMENT", "UNANSWERABLE"),
                        help="--set fresh on other set files (a rehearsal of the final run: no test item is read)")  # fmt: skip
    parser.add_argument("--answer-model", help="a different model for the answer step only")
    parser.add_argument("--reuse", action="store_true",
                    help="keep the version's existing result files, run only what is missing")  # fmt: skip
    args = parser.parse_args()
    texts = doc_texts()
    part_of: dict[str, str] = {}  # qid -> part of the set, for the summary's columns
    if args.set == "labor":
        test = sample(load_items(DATA / "eval" / "labor_gen_dev2.jsonl"), texts, args.n or 100)
        unanswerable = load_items(DATA / "eval" / "labor_real_dev2_unanswerable.jsonl")
    elif args.set == "realestate":
        test = sample(load_items(DATA / "eval" / "realestate_gen_dev2.jsonl"), texts, args.n or 100)
        unanswerable = load_items(DATA / "eval" / "realestate_real_dev2_unanswerable.jsonl")
    elif args.set == "fresh":  # every reported answer number (2026-11-29): the untouched set
        # generated, real, and the supplement (scanned tables, US statute + regulation
        # pairs; reported apart: its overlap rule is looser), each row tagged with its part
        test = []
        parts = FRESH_PARTS
        if args.fresh_sets:
            parts = tuple(zip(args.fresh_sets[:3], (p for _, p in FRESH_PARTS), strict=True))
        for name, part in parts:
            items = load_items(DATA / "eval" / f"{name}.jsonl")
            part_of |= {it.qid: part for it in items}
            test += items
        if args.n is not None:  # a sample spread over language and file type
            test = sample(test, texts, args.n)
        unanswerable_path = DATA / "eval" / f"{args.fresh_sets[3] if args.fresh_sets else 'mixed_real_test_unanswerable'}.jsonl"
        unanswerable = load_items(unanswerable_path) if unanswerable_path.exists() else []
    else:  # the held-out real questions (2026-11-14): labor and real estate together
        test = load_items(DATA / "eval" / "mixed_real_dev2.jsonl")
        unanswerable = [
            Item(x["qid"], x["question"], "en" if x["qid"].startswith("enh") else "ko", [],
                 "real", "heldout", {"reason": x["reason"]})
            for x in json.loads((DATA / "eval" / "mixed_real_dev2_unanswerable.json").read_text("utf-8"))
        ]  # fmt: skip
    # the judge's prompt names the item's field, read from its gold documents: the held-out
    # set mixes both (it used the labor prompt for all until 2026-11-29)
    realestate_docs = set_docs("realestate")

    def field_of(item) -> str:
        return "realestate" if any(g.doc_id in realestate_docs for g in item.gold) else "labor"

    if args.n_test is not None:
        test = test[: args.n_test]

    client = make_client(settings.opensearch_url, settings.aws_region)
    emb = TitanEmbedder(settings.embed_model, settings.aws_region, settings.embed_dims)
    answer_chat = BedrockChat(args.answer_model, settings.aws_region) if args.answer_model else None
    service = RagService(client, settings.index, emb,
                         BedrockChat(settings.llm_model, settings.aws_region), answer_chat)  # fmt: skip
    jllm = CachedChat(BedrockChat(JUDGE_MODEL, settings.aws_region), LLM_CACHE)

    def run(it, answerable: bool) -> dict:
        today = dt.datetime.now(KST).date().isoformat()  # the date the answer step used
        reply = service.ask("eval", it.question)
        ans = reply.answer
        row = {"qid": it.qid, "question": it.question, "answer": ans.text,
               "cited": [c.chunk_id for c in ans.citations], "cited_n": [c.n for c in ans.citations],
               "rewritten_for": ans.rewritten_for, "unchecked_figures": ans.unchecked_figures,
               "latency_ms": round(reply.latency_ms),
               "tokens": [reply.input_tokens, reply.output_tokens]}  # fmt: skip
        if it.qid in part_of:
            row["part"] = part_of[it.qid]
        if not answerable:
            row["decline"] = judge(
                jllm, DECLINE_SYSTEM, f"Question: {it.question}\n\nAnswer: {ans.text}"
            )
            return row
        gold = it.gold[0]
        row["citation_hit"] = any(
            overlaps(vars(c), s) for c in ans.citations for s in [*it.gold, *it.also]
        )
        ref = reference(it)  # evalset.reference: fixes, then checker, writer, real
        sources = [(c.n, texts[c.doc_id].text[c.start : c.end]) for c in ans.citations]
        # judge v3 (eval/judges.py) also sees the cited sources and today's date; v2 is
        # kept beside it so this version compares with the earlier ones
        row["today"] = today
        row["correct"] = judge(
            jllm,
            correct_prompt(field_of(it), 3),
            correct_user_v3(it.question, ref, gold.quote, ans.text, sources, today),
        )
        row["correct_v2"] = judge(
            jllm, correct_prompt(field_of(it)), correct_user(it.question, ref, gold.quote, ans.text)
        )
        # judge v4: the v2 prompt with the gold widened to whole articles, split tables and
        # the next article (judges.wide_passage; from the final re-measure on)
        spans = [(s.start, s.end) for s in [*it.gold, *it.also] if s.doc_id == gold.doc_id]
        passage = wide_passage(client, settings.index, gold.doc_id, spans)
        row["correct_v4"] = judge(
            jllm, correct_prompt(field_of(it)), correct_user(it.question, ref, passage, ans.text)
        )
        cited_text = "\n\n".join(f"[{n}] {s[:2000]}" for n, s in sources)
        row["grounded"] = judge(
            jllm, GROUNDED_SYSTEM, f"Answer: {ans.text}\n\nCited sources:\n{cited_text or '(none)'}"
        )
        return row

    out_dir = RESULTS / args.version
    out_dir.mkdir(parents=True, exist_ok=True)
    out_files = {
        "labor": ("labor_gen_dev2_sample", "labor_real_dev2_unanswerable"),
        "realestate": ("realestate_gen_dev2", "realestate_real_dev2_unanswerable"),
        "mixed_real_dev2": ("mixed_real_dev2", "mixed_real_dev2_unanswerable"),
        "fresh": ("mixed_test", "mixed_test_unanswerable"),
    }[args.set]

    def run_all(name: str, items, answerable: bool) -> list[dict]:
        """Each row is appended to the file as it finishes, so an error after hours of
        paid answers loses nothing; --reuse keeps the rows there and runs only the rest."""
        path = out_dir / f"{name}.jsonl"
        done = {}
        if args.reuse and path.exists():
            for line in path.read_text("utf-8").splitlines():
                try:
                    r = json.loads(line)
                except json.JSONDecodeError:  # the last line of a run killed mid-write
                    continue
                done[r["qid"]] = r
        elif path.exists() and path.read_text("utf-8").strip():
            # paid answers are there (answers are not cached): never erase them by a re-run
            raise SystemExit(f"{path} has answers: add --reuse to go on, or move it away")
        else:
            path.write_text("", "utf-8")
        lock = threading.Lock()

        def one(it) -> dict:
            row = run(it, answerable)
            with lock, path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
            return row

        todo = [it for it in items if it.qid not in done]
        print(f"{name}: {len(done)} kept, {len(todo)} to run", flush=True)
        with ThreadPoolExecutor(args.workers) as ex:
            new = {r["qid"]: r for r in ex.map(one, todo)}
        rows = [done.get(it.qid) or new[it.qid] for it in items]  # the set's order
        # rows of earlier runs outside this one's items (another --n, --n-test 0) are kept
        wanted = {it.qid for it in items}
        kept = rows + [r for q, r in done.items() if q not in wanted]
        path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in kept), "utf-8")
        return rows

    rows = run_all(out_files[0], test, True)
    un_rows = run_all(out_files[1], unanswerable, False)

    def share(rs, key):
        if not rs:
            return "-"
        c = Counter(r[key]["grade"] for r in rs)
        return ", ".join(f"{k} {v / len(rs):.0%}" for k, v in c.most_common())

    # generated items whose two answers disagree are reported apart, never removed
    # (eval/answer_agreement.py); real questions have one answer and always count
    disagree = disagreeing() or set()

    def measures(rs, un_rs) -> list[tuple[str, str]]:
        agree = [r for r in rs if r["qid"] not in disagree]
        lat = [r["latency_ms"] for r in rs + un_rs]
        return [
            ("correctness (vs reference)", share(rs, "correct")),
            ("correctness, judge v4 (whole articles)", share([r for r in rs if "correct_v4" in r], "correct_v4")),
            ("groundedness (vs cited sources)", share(rs, "grounded")),
            *([("correctness, without items whose two answers disagree", f"{share(agree, 'correct')} ({len(agree)} of {len(rs)})")]
              if disagree else []),
            ("a citation overlaps the gold", f"{sum(r['citation_hit'] for r in rs) / len(rs):.0%}" if rs else "-"),
            ("unanswerable: declined", share(un_rs, "decline")),
            ("latency p50", f"{statistics.median(lat) / 1000:.1f} s" if lat else "-"),
            ("items", f"{len(rs)} + {len(un_rs)} unanswerable"),
        ]  # fmt: skip

    # columns: the whole set, then each part (--set fresh); the supplement stays out of
    # the combined column, as it is reported apart
    columns = {"Result": (rows, un_rows)}
    if part_of:
        part = lambda r: part_of.get(r["qid"], "")
        columns = {"generated + real": ([r for r in rows if part(r) != "supplement"], un_rows),
                   "generated": ([r for r in rows if part(r) == "generated"], []),
                   "real": ([r for r in rows if part(r) == "real"], un_rows),
                   "supplement (apart)": ([r for r in rows if part(r) == "supplement"], [])}  # fmt: skip
    table = {name: measures(*v) for name, v in columns.items()}
    labels = [label for label, _ in next(iter(table.values()))]
    lines = [
        (
            "# Answer quality (served pipeline: wide pool + rerank + "
            f"{args.answer_model or 'GLM-4.7'} answers)"
        ),
        "",
        (
            f"{ {'labor': 'Labor test sample', 'realestate': 'Real-estate test', 'fresh': 'Fresh test set'}.get(args.set, 'Held-out real questions') }: {len(rows)} items "
            f"spread over language and file type; unanswerable: {len(un_rows)} real questions the "
            f"corpus does not answer. Judge: {JUDGE_MODEL} (prompts in eval/answers.py)."
        ),
        "",
        "| Measure | " + " | ".join(table) + " |",
        "|---|" + "---|" * len(table),
        *(
            f"| {label} | " + " | ".join(dict(m)[label] for m in table.values()) + " |"
            for label in labels
        ),
    ]
    summary = f"summary-{args.set}.md"
    (out_dir / summary).write_text("\n".join(lines) + "\n", "utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
