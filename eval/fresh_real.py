"""The real-question part of the untouched test set (2026-11-29): gold by pooling, as for the
other real sets, on questions no set had used.

Question titles (no answers) from public FAQ pages no earlier set took them from, kept
verbatim (data/eval/mixed_real_fresh_candidates.csv; column `field` = labor | realestate):
easylaw.go.kr 백문백답 topics and US agency FAQ pages that labor_real_test,
realestate_real_test and mixed_real_heldout did not use. Same procedure and models as those
sets (finalize_qa.py, realestate_real.py): the 8-system pool (top 10, then 25 when nothing
answers) is judged with the source's jurisdiction stated and in the question's field's
words; the best answering passage is the gold, others confirmed by a third family are
``also``; an item whose answer is a tuning item's is dropped. Unlike the earlier real sets no gold is added by hand: a question the judge finds
no answer for goes to ``mixed_real_fresh_unanswerable.jsonl``. Like the generated part, it is
scored once, at the final deploy (docs/decisions.md, "A fresh test set").

    cd backend && AWS_PROFILE=<profile> SDRAG_EMBED_CACHE_DIR=../data/raw/cache/embed \\
        uv run python ../eval/fresh_real.py
"""

import csv
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from evalset import CACHE, EMBED_CACHE, Item, doc_texts, load_items, overlaps, save_items
from finalize_qa import (
    CONFIRM_MODEL,
    CONFIRM_SYSTEM,
    JUDGE_MODEL,
    JURISDICTION,
    OUT,
    POOL_DEPTH,
    POOL_RETRIEVERS,
    REAL_SYSTEM,
    confirm,
    field_prompt,
    judge_real,
    pool,
    sha256,
)  # fmt: skip
from opensearchpy import OpenSearch

from sdrag.common.config import settings
from sdrag.common.llm import BedrockChat, CachedChat
from sdrag.retrieval.embed import CachedEmbedder, TitanEmbedder
from sdrag.retrieval.search import Searcher

# the sources of the new questions, as the judge is told them (finalize_qa.JURISDICTION)
EASYLAW = ("easylaw.go.kr, the Korean government's guide to everyday law", "Korean law")
FRESH_SOURCES = {
    "efl": ("easylaw", EASYLAW),
    "efr": ("easylaw", EASYLAW),
    "dolf": (
        "dol-osha",
        ("dol.gov or osha.gov, US Department of Labor websites", "US federal law"),
    ),
    "cfpbf": ("cfpb", JURISDICTION["cfpb"]),
    "hudf": ("hud", ("hud.gov, the US housing department's website", "US federal law")),
}
NAMES = ("mixed_real_fresh.jsonl", "mixed_real_fresh_unanswerable.jsonl")


def main() -> None:
    JURISDICTION.update({k: v for k, (_, v) in FRESH_SOURCES.items()})
    texts = doc_texts()
    client = OpenSearch(hosts=[settings.opensearch_url], timeout=60)
    emb = CachedEmbedder(
        TitanEmbedder(settings.embed_model, settings.aws_region, settings.embed_dims), EMBED_CACHE
    )
    searchers = [(Searcher(client, idx, emb), mode) for mode, idx in POOL_RETRIEVERS]
    judge = CachedChat(BedrockChat(JUDGE_MODEL, settings.aws_region), CACHE / "llm")
    confirmer = CachedChat(BedrockChat(CONFIRM_MODEL, settings.aws_region), CACHE / "llm")
    with (OUT / "mixed_real_fresh_candidates.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    def one(r):
        real_prompt = field_prompt(REAL_SYSTEM, r["field"])
        call = (judge, texts, r["qid"], r["question"])
        best, also, info = judge_real(*call, pool(searchers, r["question"], POOL_DEPTH["real"]),
                                      system=real_prompt)  # fmt: skip
        if best is None:  # a deeper pool before calling it unanswerable
            best, also, info = judge_real(*call, pool(searchers, r["question"], POOL_DEPTH["real_retry"]),
                                          system=real_prompt)  # fmt: skip
            info["retry"] = True
        if best:
            system = field_prompt(CONFIRM_SYSTEM, r["field"])
            also = [
                g for g in also if confirm(confirmer, r["question"], best.quote, g, texts, system)
            ]
        return r, best, also, info

    with ThreadPoolExecutor(6) as ex:
        out = list(ex.map(one, rows))
    # as for the generated part (finalize_qa.py): an item whose answer is a tuning item's is dropped
    tuning = [h for n in ("labor_gen_dev.jsonl", "realestate_gen_dev.jsonl", "labor_real_dev.jsonl")
              for it in load_items(OUT / n) for h in [*it.gold, *it.also]]  # fmt: skip
    real, unanswerable, log, shared = [], [], [], []
    for r, best, also, info in out:
        if best and any(overlaps(vars(g), h) for g in [best, *also] for h in tuning):
            shared.append(r["qid"])
            continue
        meta = {"topic": r["topic"], "url": r["url"], "license": r["license"], "field": r["field"],
                "judge_note": info.get("note", "")}  # fmt: skip
        source = FRESH_SOURCES[r["qid"].split("-")[0]][0]
        item = Item(
            r["qid"], r["question"], r["lang"], [best] if best else [], "real", source, meta, also
        )
        (real if best else unanswerable).append(item)
        log.append({"qid": r["qid"], **info})
    save_items(OUT / NAMES[0], real)
    save_items(OUT / NAMES[1], unanswerable)
    (CACHE / "qa" / "mixed_real_fresh_log.jsonl").write_text(
        "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in log), "utf-8"
    )
    sums = {ln.split()[1]: ln for ln in (OUT / "SHA256SUMS").read_text().splitlines() if ln}
    sums |= {n: f"{sha256(OUT / n)}  {n}" for n in NAMES}
    (OUT / "SHA256SUMS").write_text("".join(v + "\n" for v in sums.values()))
    print(
        f"mixed_real_fresh {len(real)} (+{len(unanswerable)} unanswerable); dropped, answer shared with a tuning item: {shared}"
    )
    print("answered by field and language:", Counter((i.meta["field"], i.q_lang) for i in real))
    print("unanswerable:", Counter((i.meta["field"], i.q_lang) for i in unanswerable))


if __name__ == "__main__":
    main()
