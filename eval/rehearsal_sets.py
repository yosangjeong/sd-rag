"""Small stand-ins for the test sets, drawn from development sets, to rehearse the final
measurement end to end (eval/rehearse_final.sh) without reading a test item.

    rehearsal_gen          10 generated (5 labor, 5 real estate; *_gen_dev2)
    rehearsal_real          4 real questions (mixed_real_dev2)
    rehearsal_supp          2 table questions (labor_gen_dev2), in the supplement's place
    rehearsal_unanswerable  3 real questions the corpus cannot answer (labor_real_dev2_unanswerable)

    cd backend && uv run python ../eval/rehearsal_sets.py          # writes them
    cd backend && uv run python ../eval/rehearsal_sets.py --remove
"""

import random
import sys

from evalset import DATA, load_items, save_items

SEED = 20261202
NAMES = ("rehearsal_gen", "rehearsal_real", "rehearsal_supp", "rehearsal_unanswerable")


def pick(name: str, n: int, rng, keep=lambda it: True, skip=()) -> list:
    items = [it for it in load_items(DATA / "eval" / f"{name}.jsonl") if keep(it) and it.qid not in skip]
    return rng.sample(sorted(items, key=lambda it: it.qid), n)


def main() -> None:
    if sys.argv[1:] == ["--remove"]:
        for n in NAMES:
            (DATA / "eval" / f"{n}.jsonl").unlink(missing_ok=True)
        return
    rng = random.Random(SEED)
    supp = pick("labor_gen_dev2", 2, rng, keep=lambda it: it.kind == "table")
    gen = pick("labor_gen_dev2", 5, rng, skip={it.qid for it in supp}) + pick("realestate_gen_dev2", 5, rng)
    sets = {"rehearsal_gen": gen, "rehearsal_real": pick("mixed_real_dev2", 4, rng),
            "rehearsal_supp": supp,
            "rehearsal_unanswerable": pick("labor_real_dev2_unanswerable", 3, rng)}  # fmt: skip
    qids = [it.qid for items in sets.values() for it in items]
    assert len(qids) == len(set(qids)), "a question in two rehearsal sets"
    for name, items in sets.items():
        save_items(DATA / "eval" / f"{name}.jsonl", items)
        print(name, len(items))


if __name__ == "__main__":
    main()
