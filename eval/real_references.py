"""Reference answers for the real questions, written the way the generated items' are.

The real sets keep the FAQ question titles only (not the sites' answers), so their
items carried no reference answer, and answer grading saw only the gold passage for
them. Here the generated items' checker (DeepSeek V3.2) writes one from the question and
the gold passage(s) alone, as it wrote ``meta.check_answer`` for the generated items. The
set files are not touched (they are hashed); the answers go to
data/eval/real_references.json, which answers.py reads after the corrected references
(reference_fixes.json). Decided 2026-11-29, before the fresh set was scored.

    cd backend && AWS_PROFILE=<profile> uv run python ../eval/real_references.py
"""

import json
from concurrent.futures import ThreadPoolExecutor

from evalset import CACHE, DATA, doc_texts, load_items
from finalize_qa import sha256
from generate_qa import CHECK_MODEL

from sdrag.common.config import settings
from sdrag.common.llm import BedrockChat, CachedChat, parse_json

SETS = ("labor_real_dev", "labor_real_test", "realestate_real_test", "mixed_real_heldout",
        "mixed_real_fresh")  # fmt: skip
OUT = DATA / "eval" / "real_references.json"

SYSTEM = """You write the reference answer for a test question of a legal search engine (Korean and US statutes). You are given the question and the passage(s) that answer it, with the text around them.
Answer the question from the passage(s) only, in one or two short sentences, in the language of the question. Do not add anything the passage does not say.
Return only JSON: {"answer": "..."}"""


def prompt(it, texts) -> str:
    parts = []
    for g in it.gold:
        d = texts[g.doc_id]
        b = d.block_at(g.start)
        context = d.text[max(b.start, g.start - 400) : min(b.end, g.end + 400)]
        parts.append(
            f"Passage ({d.title} > {b.heading or ''}):\n{g.quote}\n\nSurrounding text:\n{context}"
        )
    return f"Question: {it.question}\n\n" + "\n\n".join(parts)


def main() -> None:
    texts = doc_texts()
    items = [i for s in SETS for i in load_items(DATA / "eval" / f"{s}.jsonl")]
    llm = CachedChat(BedrockChat(CHECK_MODEL, settings.aws_region), CACHE / "llm")

    def one(it) -> tuple[str, str]:
        out = parse_json(llm.complete(SYSTEM, prompt(it, texts), max_tokens=400).text) or {}
        return it.qid, (out.get("answer") or "").strip()

    with ThreadPoolExecutor(6) as ex:
        refs = dict(ex.map(one, items))
    empty = sorted(q for q, a in refs.items() if not a)
    OUT.write_text(json.dumps({
        "note": "Reference answers for the real questions, written by the generated items' "
                "checker (DeepSeek V3.2) from the question and the gold passage(s) alone "
                "(eval/real_references.py). Corrections in reference_fixes.json come first.",
        "model": CHECK_MODEL,
        "refs": dict(sorted(refs.items())),
    }, ensure_ascii=False, indent=1) + "\n", "utf-8")  # fmt: skip
    sums_path = DATA / "eval" / "SHA256SUMS"
    sums = {ln.split()[1]: ln for ln in sums_path.read_text().splitlines() if ln}
    sums[OUT.name] = f"{sha256(OUT)}  {OUT.name}"
    sums_path.write_text("".join(v + "\n" for v in sums.values()))
    print(f"{len(refs)} reference answers, {len(empty)} empty: {empty}")


if __name__ == "__main__":
    main()
