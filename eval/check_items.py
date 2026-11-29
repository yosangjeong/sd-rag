"""Check the evaluation items themselves: is each reference answer right, and each
question answerable as asked?

Answer grading compares a system's answer with the item's reference answer: the one
the DeepSeek checker wrote from the question and the gold passage alone (``check_answer``;
the question writer's own ``answer`` only where that is missing, which no item is). A reference that misreads the
passage (it says "included" where the statute says "not included") or a question that
is garbled makes a correct answer look wrong. Looking only at the items our system
missed would favor our system, so every item used for answer grading is checked the
same way: the answer-quality samples (labor 100, real estate 82) and the single-file
rows (50).

The checker is gpt-oss-120b, a third family (neither the question writer nor the
DeepSeek judge). It sees the question, the reference and the gold passage with its
surrounding text. Every item it flags is then checked against the statutes (by Claude Code, the coding
assistant); the confirmed ones, with the reason, go to data/eval/item_flags.json, which answers.py and single_file.py
report with and without.

    cd backend && AWS_PROFILE=<profile> uv run python ../eval/check_items.py
"""

import argparse
import csv
import json
from concurrent.futures import ThreadPoolExecutor

from evalset import CACHE, DATA, doc_texts, load_items, reference

from sdrag.common.config import settings
from sdrag.common.llm import BedrockChat, CachedChat, parse_json

CHECK_MODEL = "openai.gpt-oss-120b-1:0"
OUT = DATA / "eval" / "results" / "item-check.jsonl"

CHECK_SYSTEM = """You check items of an evaluation set for a legal document search engine (Korean and US statutes). Each item has a question, a reference answer written by a model from a passage, and that passage with its surrounding text.
Judge the item, not any system's answer:
- "reference": "ok" if the reference answer is what the passage says for this question; "wrong" if it contradicts or misreads the passage (for example says a rule applies where the passage says it does not, or gives a different number); "incomplete" if it leaves out part of what the question asks and the passage states.
- "question": "ok" if a careful reader can tell what is asked; "unclear" if it is garbled, self-contradictory or asks something other than what the reference answers.
Return only JSON: {"reference": "ok" | "wrong" | "incomplete", "question": "ok" | "unclear", "why": "<one sentence>"}"""


REAL_SETS = ("labor_real_dev", "labor_real_test", "realestate_real_test", "mixed_real_heldout",
             "mixed_real_fresh")  # fmt: skip


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--set", choices=("answers", "real"), default="answers",
                        help="real: every real question, against the reference written "
                             "for it (eval/real_references.py, 2026-11-29)")  # fmt: skip
    args = parser.parse_args()
    texts = doc_texts()
    out_path = OUT if args.set == "answers" else OUT.with_name("item-check-real.jsonl")
    if args.set == "real":
        items = {i.qid: i for s in REAL_SETS for i in load_items(DATA / "eval" / f"{s}.jsonl")}
        qids = sorted(items)
    else:
        items = {
            i.qid: i
            for s in ("labor_gen_test", "realestate_gen_test")
            for i in load_items(DATA / "eval" / f"{s}.jsonl")
        }
        answers = DATA / "eval" / "results" / "answers" / "v6-country-filter"
        qids = []
        for name in ("labor_gen_test_sample", "realestate_gen_test"):
            qids += [
                json.loads(x)["qid"]
                for x in (answers / f"{name}.jsonl").read_text("utf-8").splitlines()
                if x
            ]
        with (DATA / "eval" / "single_file" / "compare.csv").open(encoding="utf-8") as f:
            qids += [r["qid"] for r in csv.DictReader(f)]
        qids = sorted(set(qids))
    llm = CachedChat(BedrockChat(CHECK_MODEL, settings.aws_region), CACHE / "llm")

    def one(qid: str) -> dict:
        it = items[qid]
        g = it.gold[0]
        d = texts[g.doc_id]
        b = d.block_at(g.start)
        context = d.text[max(b.start, g.start - 400) : min(b.end, g.end + 400)]
        # the answer-sample run (2026-11-13) used the item's own reference, as cached
        ref = (
            reference(it)
            if args.set == "real"
            else it.meta.get("check_answer") or it.meta.get("answer", "")
        )
        user = (f"Question: {it.question}\nReference answer: {ref}\n\n"
                f"Passage ({d.title} > {b.heading or ''}), the part the reference was written from:\n"
                f"{g.quote}\n\nSurrounding text:\n{context}")  # fmt: skip
        out = parse_json(llm.complete(CHECK_SYSTEM, user, max_tokens=1500).text) or {}
        return {"qid": qid, "question": it.question, "reference": ref,
                "check": {k: out.get(k, "unparsed") for k in ("reference", "question", "why")}}  # fmt: skip

    with ThreadPoolExecutor(6) as ex:
        rows = list(ex.map(one, qids))
    out_path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), "utf-8")
    flagged = [r for r in rows if r["check"]["reference"] != "ok" or r["check"]["question"] != "ok"]
    print(f"{len(rows)} items checked, {len(flagged)} flagged -> {out_path}")
    for r in flagged:
        c = r["check"]
        print(f"{r['qid']} ref={c['reference']} q={c['question']}: {c['why']}")


if __name__ == "__main__":
    main()
