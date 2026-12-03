"""Pool the reported systems' results into the gold spans, as TREC does.

The `also` spans (other passages that answer as fully) were pooled once, from the top
5 of 8 first-stage systems (finalize_qa.py). Systems built later (rerank, translation
union, the wide pool, the agent) return passages none of those ranked, and an answer
there counts as a miss even when it answers the question as well as the gold: in the
2026-11-13 served run, the top passage for "the longest a worker under 20 can be paid
the youth wage" (29 U.S.C. 206(g): "during the first 90 consecutive calendar days")
was a miss because the gold is the next sentence.

This judges, with the same prompts and models as finalize_qa.py (DeepSeek V3.2 finds
the candidates that give the same answer, gpt-oss-120b confirms each), the top
`--depth` of the systems in REPORTED (served now and before, hybrid, agent): those gain
most from it, the other ablation rows (fixed windows, BM25, dense) only where they share
a passage with them; then re-scores every stored result file (rebuild the
summaries after with run_retrieval.py --set <set>, which prints them). New spans are added to the set's `also`, with meta.also_repooled listing
them, so a later reader sees what came from here.

    cd backend && uv run python ../eval/repool.py --dry-run            # count only
    cd backend && AWS_PROFILE=<profile> uv run python ../eval/repool.py

The test sets are pooled once, after every system in FINAL_SYSTEMS has been run on them
(run_retrieval.py), with all of those systems (docs/decisions.md, "A fresh test set"):

    cd backend && uv run python ../eval/repool.py --final --dry-run    # every file there?
    cd backend && AWS_PROFILE=<profile> uv run python ../eval/repool.py --final
"""

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
from pathlib import Path

from evalset import (
    DATA,
    LLM_CACHE,
    doc_texts,
    load_items,
    overlaps,
    reference,
    save_items,
    score,
)
from finalize_qa import (
    CONFIRM_MODEL,
    CONFIRM_SYSTEM,
    JUDGE_MODEL,
    JURISDICTION,
    confirm,
    field_prompt,
    judge_generated,
    sha256,
)
from fresh_real import FRESH_SOURCES
from opensearchpy import OpenSearch
from sample_passages import set_docs

from sdrag.common.config import settings
from sdrag.common.llm import BedrockChat, CachedChat
from sdrag.common.text import is_korean

SETS = ("labor_gen_dev", "realestate_gen_dev", "labor_gen_dev2", "labor_real_dev2", "realestate_gen_dev2",
        "realestate_real_dev2")  # fmt: skip
RESULTS = DATA / "eval" / "results" / "retrieval-70docs"
# the systems README.md and docs/decisions.md compare: served (now and before), the
# hybrid baseline, the agent
REPORTED = ["wide+rerank+jur@chunks-structure", "bilingual_union+rerank+jur@chunks-structure",
            "hybrid@chunks-structure", "agent+rerank@chunks-structure"]  # fmt: skip
# the test sets: scored once on the final code, pooled with every system reported on them
# (the ablation table, the served basic and agent modes), fixed windows included
FINAL_SETS = ("mixed_gen_test", "mixed_real_test", "mixed_gen_test_supplement")
FINAL_SYSTEMS = [
    *(f"{m}@{i}" for i in ("chunks-structure", "chunks-fixed") for m in ("bm25", "dense", "hybrid")),
    "hybrid+rerank@chunks-structure",
    "bilingual_union+rerank@chunks-structure", "bilingual_union+rerank@chunks-fixed",
    "wide+rerank+jur@chunks-structure", "agent+pool+rerank+jur@chunks-structure",
]  # fmt: skip


def system_of(path) -> str:
    """"hybrid+rerank@chunks-structure~glm-4.7.jsonl" -> "hybrid+rerank@chunks-structure"."""
    return path.name.split("~")[0].removesuffix(".jsonl")


def missing_systems(results: Path, sets, systems) -> dict[str, list[str]]:
    """Per set, the systems with no result file yet: pooling without them would score the
    test sets on a pool that lacks their passages, and the test sets are scored once."""
    out = {}
    for name in sets:
        have = {system_of(p) for p in (results / name).glob("*.jsonl")}
        if lost := [s for s in systems if s not in have]:
            out[name] = lost
    return out


def candidates(set_name: str, qid: str, item, depth: int,
               rows_by_file: dict) -> list[tuple[str, str]]:  # fmt: skip
    """(index, chunk id) in any system's top `depth` for this question, not already gold
    or also. The index comes with the id: "doc#12" is a different passage in the per-article
    and the fixed-window index."""
    seen, out = set(), []
    for file_name, row_by_qid in rows_by_file.items():
        index = file_name.split("~")[0].removesuffix(".jsonl").split("@")[1]
        r = row_by_qid.get(qid)
        for h in (r or {}).get("retrieved", [])[:depth]:
            key = (index, h["chunk_id"])
            rel = [*item.gold, *item.also]
            if key in seen or any(overlaps(h, g) for g in rel):
                continue
            seen.add(key)
            out.append(key)
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--depth", type=int, default=5)
    parser.add_argument(
        "--systems",
        nargs="*",
        default=REPORTED,
        help="result-file prefixes to pool (default: the systems the README reports)",
    )
    parser.add_argument("--sets", nargs="*",
                        help="sets to pool (default: the six dev sets; with --final the three test sets)")  # fmt: skip
    parser.add_argument("--dry-run", action="store_true", help="count the candidates only")
    parser.add_argument("--final", action="store_true",
                        help="the test sets with every system in FINAL_SYSTEMS (all must have run)")  # fmt: skip
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    args.sets = args.sets or ([] if args.final else list(SETS))
    if args.final:  # --sets with --final: a rehearsal of the final pooling on other sets
        args.sets, args.systems = args.sets or list(FINAL_SETS), FINAL_SYSTEMS
        if lost := missing_systems(RESULTS, args.sets, args.systems):
            raise SystemExit(f"not run yet, nothing pooled: {lost}")
    client = OpenSearch(hosts=[settings.opensearch_url], timeout=60)
    texts = doc_texts()
    judge_chat = CachedChat(BedrockChat(JUDGE_MODEL, settings.aws_region), LLM_CACHE)
    confirmer = CachedChat(BedrockChat(CONFIRM_MODEL, settings.aws_region), LLM_CACHE)
    # the real test questions' sources (efl-, dolf-, ...) next to the development ones
    for prefix, (_, where) in FRESH_SOURCES.items():
        JURISDICTION[prefix] = where
    realestate_docs = set_docs("realestate")
    # the tuning items' spans (finalize_qa.py drops a test item that shares one)
    tuning = []
    for tuning_set in ("labor_gen_dev.jsonl", "realestate_gen_dev.jsonl", "labor_real_dev.jsonl"):
        for it in load_items(DATA / "eval" / tuning_set):
            tuning.extend([*it.gold, *it.also])

    def chunk(key: tuple[str, str]) -> dict:
        index, cid = key
        body = {"size": 1, "query": {"term": {"chunk_id": cid}},
                "_source": ["doc_id", "title", "heading", "text", "start", "end"]}  # fmt: skip
        hits = client.search(index=index, body=body)["hits"]["hits"]
        return hits[0]["_source"] | {"chunk_id": cid} if hits else None  # re-chunked since

    log = {}
    for name in args.sets:
        path = DATA / "eval" / f"{name}.jsonl"
        items = load_items(path)
        files = sorted((RESULTS / name).glob("*.jsonl"))  # all are re-scored below
        pooled = [p for p in files if system_of(p) in args.systems]
        rows_by_file = {
            p.name: {
                json.loads(x)["qid"]: json.loads(x) for x in p.read_text("utf-8").splitlines() if x
            }
            for p in pooled
        }
        todo = [
            (it, candidates(name, it.qid, it, args.depth, rows_by_file)) for it in items if it.gold
        ]
        n_candidates = sum(len(c) for _, c in todo)
        print(
            f"{name}: {len(items)} items, {len(pooled)} systems pooled, {n_candidates} candidates",
            flush=True,
        )
        if args.dry_run:
            continue

        def judge_one(job):
            it, keys = job
            if not keys:
                return it, []
            cands = [c for c in (chunk(x) for x in keys) if c]
            if not cands:
                return it, []
            # judged as the set was built: in the item's field's words (finalize_qa.py
            # do_generated, fresh_real.py), a real question with its country rule
            field = it.meta.get("field") or (
                "realestate" if any(g.doc_id in realestate_docs for g in it.gold) else "labor"
            )
            rule = ""
            if it.kind == "real":
                # a real question: its gold quote stands in for the reference, as when
                # the set was built (fresh_real.py confirms against the best passage)
                ref = it.gold[0].quote
                where = JURISDICTION.get(it.qid.split("-")[0])
                if where:
                    law = where[1]
                elif is_korean(it.gold[0].quote):  # a source not in the table: its gold says
                    law = "Korean law"
                else:
                    law = "US federal law"
                rule = (
                    f"\nThe question was asked by a real user about {law}. Passages from "
                    "another country's law never count, however close."
                )
            else:
                # the reference answer as corrected (reference_fixes.json), as grading uses
                ref = reference(it) or it.gold[0].quote
            probe = replace(it, meta=it.meta | {"check_answer": ref})
            found, _ = judge_generated(judge_chat, texts, probe, cands, field, rule)
            system = field_prompt(CONFIRM_SYSTEM, field) + rule
            kept = []
            for g in found:
                if confirm(confirmer, it.question, ref, g, texts, system):
                    kept.append(g)
            return it, kept

        with ThreadPoolExecutor(args.workers) as ex:
            results = list(ex.map(judge_one, todo))
        added = with_new = 0
        for it, new in results:
            # one passage found in both indexes (per article and fixed windows) is added once
            kept = []
            for g in new:
                if not any(overlaps(vars(g), h) for h in [*it.gold, *it.also, *kept]):
                    kept.append(g)
            new = kept
            if new:
                it.also = [*it.also, *new]
                earlier = it.meta.get("also_repooled", [])
                it.meta = it.meta | {"also_repooled": [*earlier, *(asdict(g) for g in new)]}
                added += len(new)
                with_new += 1
        save_items(path, items)
        # The test sets dropped every item whose answer a tuning item shares
        # (finalize_qa.py). Pooling adds spans without that check: count the ones that
        # overlap a tuning item's spans (reported, not dropped after the fact).
        shared_with_tuning = 0
        for it, new in results:
            for g in new:
                if any(overlaps(vars(g), h) for h in tuning):
                    shared_with_tuning += 1
        log[name] = {"candidates": n_candidates, "added": added,
                     "items_with_new_also": with_new,
                     "added_shared_with_tuning": shared_with_tuning}  # fmt: skip
        print(f"  added {added} also-spans ({shared_with_tuning} shared with a tuning item)",
              flush=True)  # fmt: skip

        # re-score every stored result file of this set with the new spans
        by_qid = {it.qid: it for it in items}
        for p in files:
            rows = [json.loads(x) for x in p.read_text("utf-8").splitlines() if x]
            for r in rows:
                it = by_qid.get(r["qid"])
                if it and it.gold:
                    r["scores"] = asdict(score(r["retrieved"], it.gold, it.also))
            p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), "utf-8")
    if not args.dry_run:
        sums_path = DATA / "eval" / "SHA256SUMS"  # the sets changed: their checksums too
        sums = {ln.split()[1]: ln for ln in sums_path.read_text().splitlines() if ln}
        sums |= {f"{n}.jsonl": f"{sha256(DATA / 'eval' / f'{n}.jsonl')}  {n}.jsonl" for n in args.sets}
        sums_path.write_text("".join(v + "\n" for v in sums.values()))
        out = DATA / "eval" / "results" / "repool.json"  # keeps the other sets' entries
        earlier = json.loads(out.read_text("utf-8")) if out.exists() else {}
        out.write_text(json.dumps(earlier | log, indent=1), "utf-8")
        print(
            "then: uv run python ../eval/run_retrieval.py --set ../data/eval/<set>.jsonl  (summaries)"
        )


if __name__ == "__main__":
    main()
