"""A human check of the answer judge on the fresh test set, after it is scored.

LLM-as-judge correctness is a lower bound (eval/judges.py, results/answers/judge-agreement.md):
the judge often calls a right answer wrong. To say how far off it is on the reported
numbers, a person grades a sample of the fresh-set answers against the statutes, without
seeing the judge's grade, and the two are compared.

Fixed before the fresh set was scored (2026-11-29, docs/decisions.md "Development sets
and a human check"): 25 answerable items, drawn with answers.sample (spread over question
language, answer language and file type, with its fixed seed) from the fresh run's rows.

    cd backend && uv run python ../eval/human_check.py export --version <fresh version>
    # fill the "human" column of human-sheet.csv: correct | partial | wrong | no_answer
    cd backend && uv run python ../eval/human_check.py compare --version <fresh version>
"""

import argparse
import csv
import json
from collections import Counter

from answers import RESULTS, sample
from evalset import DATA, doc_texts, load_items, reference

N = 25
GRADES = ("correct", "partial", "wrong", "no_answer")
SETS = ("mixed_gen_test", "mixed_real_test", "mixed_gen_test_supplement")


def export(version: str) -> None:
    out = RESULTS / version
    if (out / "human-sheet.csv").exists():  # it may hold an hour or two of hand grading
        raise SystemExit(f"{out / 'human-sheet.csv'} exists: move it away first to export again")
    answer_by_qid = {
        r["qid"]: r
        for r in (
            json.loads(x) for x in (out / "mixed_test.jsonl").read_text("utf-8").splitlines() if x
        )
    }
    texts = doc_texts()
    items = [
        i for s in SETS if (DATA / "eval" / f"{s}.jsonl").exists()
        for i in load_items(DATA / "eval" / f"{s}.jsonl") if i.qid in answer_by_qid
    ]  # fmt: skip
    picked = sample(items, texts, N)
    with (out / "human-sheet.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["qid", "question", "answer", "reference", "gold_passage", "human", "note"])
        for it in picked:
            g = it.gold[0]
            d = texts[g.doc_id]
            b = d.block_at(g.start)
            passage = d.text[max(b.start, g.start - 400) : min(b.end, g.end + 400)]
            w.writerow([it.qid, it.question, answer_by_qid[it.qid]["answer"], reference(it),
                        f"{d.title} > {b.heading or ''}\n{passage}", "", ""])  # fmt: skip
    judge_grades = {it.qid: answer_by_qid[it.qid]["correct"]["grade"] for it in picked}
    (out / "human-key.json").write_text(json.dumps(judge_grades, indent=1) + "\n", "utf-8")
    print(
        f"{len(picked)} items -> {out / 'human-sheet.csv'} (the judge's grades are in human-key.json)"
    )


def compare(version: str) -> None:
    out = RESULTS / version
    judge_grades = json.loads((out / "human-key.json").read_text("utf-8"))
    with (out / "human-sheet.csv").open(encoding="utf-8") as f:
        human = {r["qid"]: r["human"].strip() for r in csv.DictReader(f)}
    bad = [q for q, g in human.items() if g not in GRADES]
    if bad:
        raise SystemExit(f"grade every row ({', '.join(GRADES)}); missing or unknown: {bad}")
    pairs = Counter((judge_grades[q], human[q]) for q in human)
    agree = sum(v for (j, h), v in pairs.items() if j == h)
    lines = [
        f"# Human check of the answer judge ({version})",
        "",
        (
            f"{len(human)} fresh-set answers graded by a person against the statutes, blind to "
            f"the judge (eval/human_check.py). Same grade: {agree} of {len(human)}."
        ),
        "",
        "| judge \\ human | " + " | ".join(GRADES) + " |",
        "|---" * (len(GRADES) + 1) + "|",
        *[f"| {j} | " + " | ".join(str(pairs[(j, h)]) for h in GRADES) + " |" for j in GRADES],
        "",
        (
            f"Judge correct: {sum(1 for g in judge_grades.values() if g == 'correct')}; "
            f"human correct: {sum(1 for g in human.values() if g == 'correct')}."
        ),
    ]
    (out / "human-agreement.md").write_text("\n".join(lines) + "\n", "utf-8")
    print("\n".join(lines))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("step", choices=("export", "compare"))
    parser.add_argument(
        "--version", required=True, help="the fresh run's folder under results/answers/"
    )
    args = parser.parse_args()
    (export if args.step == "export" else compare)(args.version)


if __name__ == "__main__":
    main()
