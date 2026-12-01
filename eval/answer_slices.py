"""Answer accuracy of one stored answer run, by question language, the gold documents'
file type and field (the brief asks for results split; the retrieval summaries already
are); on the test set also by part and by whether its two reference answers agree. No
model calls: the grades are the run's own.

    cd backend && uv run python ../eval/answer_slices.py v11-final
    cd backend && uv run python ../eval/answer_slices.py <run> <generated> <real> <supplement>   # a rehearsal
writes data/eval/results/answers/<version>/slices.md
"""

import json
import sys
from collections import defaultdict

from evalset import DATA, disagreeing, doc_texts, load_items
from sample_passages import set_docs

RESULTS = DATA / "eval" / "results" / "answers"
# result file of the run -> (label, the set files its items come from)
SETS = (("labor_gen_dev2_sample", "labor", ("labor_gen_dev2",)),
        ("realestate_gen_dev2", "realestate", ("realestate_gen_dev2",)),
        ("mixed_test", "test set", ("mixed_gen_test", "mixed_real_test", "mixed_gen_test_supplement")))  # fmt: skip
PART_OF_FILE = {"mixed_gen_test": "generated", "mixed_real_test": "real",
                "mixed_gen_test_supplement": "supplement"}  # fmt: skip
REALESTATE_DOCS = set_docs("realestate")


def main(version: str, test_sets: list[str] | None = None) -> None:
    """test_sets: other files for the test run's three parts (a rehearsal)."""
    global SETS, PART_OF_FILE
    if test_sets:
        SETS = (*SETS[:2], ("mixed_test", "rehearsal", tuple(test_sets)))
        PART_OF_FILE = dict(zip(test_sets, PART_OF_FILE.values(), strict=True))
    texts = doc_texts()
    disagree = disagreeing() or set()
    note = ("Share graded correct: judge v3 (reported) / judge v2 (stricter). \"mixed\": "
            "questions whose gold spans documents of more than one file type. On the test set "
            "every slice but \"part\" leaves the supplement out (reported apart).")
    lines = [f"# Answer accuracy by slice (`{version}`)", "", note, ""]
    found = 0
    for name, label, set_files in SETS:
        path = RESULTS / version / f"{name}.jsonl"
        if not path.exists():
            continue
        found += 1
        item_by_qid, part_of = {}, {}
        for f in set_files:
            for i in load_items(DATA / "eval" / f"{f}.jsonl"):
                item_by_qid[i.qid], part_of[i.qid] = i, PART_OF_FILE.get(f, "")
        rows = [json.loads(x) for x in path.read_text("utf-8").splitlines() if x]

        def slice_value(key, it, qid, part_of=part_of):
            types = sorted(it.file_types(texts))
            return {
                "lang": it.q_lang,
                "type": types[0] if len(types) == 1 else "mixed",
                "field": "realestate" if any(g.doc_id in REALESTATE_DOCS for g in it.gold) else "labor",
                "part": part_of[qid],
                "answers": "disagree" if qid in disagree else "agree",
            }[key]  # fmt: skip

        slices = [("lang", "question language"), ("type", "file type"), ("field", "field")]
        if any(part_of.values()):
            slices += [("part", "part (generated / real / supplement)"),
                       ("answers", "the two reference answers agree")]  # fmt: skip
        for key, title in slices:
            agg = defaultdict(lambda: [0, 0, 0])
            for r in rows:
                if key != "part" and part_of[r["qid"]] == "supplement":
                    continue
                if key == "answers" and part_of[r["qid"]] != "generated":
                    continue  # real questions have one answer
                a = agg[slice_value(key, item_by_qid[r["qid"]], r["qid"])]
                a[0] += 1
                a[1] += r["correct"]["grade"] == "correct"
                a[2] += r["correct_v2"]["grade"] == "correct"
            lines += [f"## {label}, by {title}", "", "| slice | n | correct (v3) | correct (v2) |",
                      "|---|---|---|---|"]  # fmt: skip
            lines += [f"| {k} | {n} | {c / n:.0%} | {c2 / n:.0%} |" for k, (n, c, c2) in sorted(agg.items())]
            lines.append("")
    if not found:
        raise SystemExit(f"no answer file of a known set in {RESULTS / version}")
    out = RESULTS / version / "slices.md"
    out.write_text("\n".join(lines), "utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:5] or None)
