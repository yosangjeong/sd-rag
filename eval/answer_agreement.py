"""Do the two answers each generated item carries agree?

Every generated item has two answers written independently from the same passage: the
question writer's (Qwen, ``meta.answer``) and the checker's (DeepSeek, which saw only the
question and the passage, ``meta.check_answer``; it is the reference answer). When they
differ, the question may read two ways, and an item graded against one reading can mark
a correct answer, or a correct retrieval, wrong.

A third family (gpt-oss-120b, which wrote neither answer) compares them with the gold
passage and its surrounding text. Items are not removed (the sets are hashed and the
fresh test set is scored once): the verdicts go to data/eval/answer_agreement.json, and
run_retrieval.py and answers.py report every set in full and without the items whose
answers disagree. Decided 2026-11-29, before the fresh set was scored
(docs/decisions.md, "Answer agreement").

    cd backend && AWS_PROFILE=<profile> uv run python ../eval/answer_agreement.py [--estimate]
"""

import argparse
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from evalset import CACHE, DATA, doc_texts, load_items
from finalize_qa import sha256

from sdrag.common.config import settings
from sdrag.common.llm import BedrockChat, CachedChat, parse_json

MODEL = "openai.gpt-oss-120b-1:0"
SETS = ("labor_gen_dev", "labor_gen_test", "realestate_gen_dev", "realestate_gen_test",
        "mixed_gen_fresh", "mixed_gen_fresh_supplement")  # fmt: skip
OUT = DATA / "eval" / "answer_agreement.json"
VERDICTS = ("same", "ambiguous", "a_wrong", "b_wrong", "both_wrong")

SYSTEM = """You compare two answers to one test question for a legal search engine (Korean and US statutes). Two models wrote them independently from the same passage. You are given the question, the passage (the part the answer comes from, and the text around it), answer A and answer B.
- "same": the two give the same answer to the question: the same facts, numbers, periods, conditions or procedure. Different wording, or one adding a detail the other leaves out without contradicting it, is still "same".
- Otherwise say why they differ:
  - "ambiguous": the question can reasonably be read in two ways, and each answer fits one reading of it.
  - "a_wrong" or "b_wrong": the question is clear and that answer misreads the passage.
  - "both_wrong": the question is clear and neither answer matches the passage.
Return only JSON: {"verdict": "same" | "ambiguous" | "a_wrong" | "b_wrong" | "both_wrong", "why": "<one sentence>"}"""


def prompt(it, texts) -> str:
    parts = []
    for g in it.gold:
        d = texts[g.doc_id]
        b = d.block_at(g.start)
        context = d.text[max(b.start, g.start - 400) : min(b.end, g.end + 400)]
        parts.append(
            f"Passage ({d.title} > {b.heading or ''}):\n{g.quote}\n\nSurrounding text:\n{context}"
        )
    return (f"Question: {it.question}\n\n" + "\n\n".join(parts)
            + f"\n\nAnswer A: {it.meta.get('answer', '')}\nAnswer B: {it.meta.get('check_answer', '')}")  # fmt: skip


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--estimate", action="store_true", help="count prompt characters, call nothing"
    )
    args = parser.parse_args()
    texts = doc_texts()
    items = [i for s in SETS for i in load_items(DATA / "eval" / f"{s}.jsonl")]
    users = {i.qid: prompt(i, texts) for i in items}
    if args.estimate:
        chars = sum(len(SYSTEM) + len(u) for u in users.values())
        print(f"{len(items)} items, {chars:,} prompt characters")
        return
    llm = CachedChat(BedrockChat(MODEL, settings.aws_region), CACHE / "llm")

    def one(it) -> tuple[str, dict]:
        out = parse_json(llm.complete(SYSTEM, users[it.qid], max_tokens=1500).text) or {}
        verdict = out.get("verdict") if out.get("verdict") in VERDICTS else "unparsed"
        return it.qid, {"verdict": verdict, "why": out.get("why", "")}

    with ThreadPoolExecutor(6) as ex:
        rows = dict(ex.map(one, items))
    by_set = {s: Counter(rows[i.qid]["verdict"] for i in load_items(DATA / "eval" / f"{s}.jsonl"))
              for s in SETS}  # fmt: skip
    OUT.write_text(json.dumps({
        "note": "Two independent answers per generated item compared by gpt-oss-120b "
                "(eval/answer_agreement.py): A = the question writer's (meta.answer, Qwen), "
                "B = the checker's (meta.check_answer, DeepSeek; the reference answer). "
                "Items not 'same' are reported apart; none is removed.",
        "model": MODEL,
        "counts": {s: dict(c) for s, c in by_set.items()},
        "flags": {q: r for q, r in sorted(rows.items()) if r["verdict"] != "same"},
    }, ensure_ascii=False, indent=1) + "\n", "utf-8")  # fmt: skip
    sums_path = DATA / "eval" / "SHA256SUMS"
    sums = {ln.split()[1]: ln for ln in sums_path.read_text().splitlines() if ln}
    sums[OUT.name] = f"{sha256(OUT)}  {OUT.name}"
    sums_path.write_text("".join(v + "\n" for v in sums.values()))
    for s, c in by_set.items():
        print(s, dict(c))


if __name__ == "__main__":
    main()
