"""README's result tables, printed from the stored summaries (run_retrieval.py writes
them), so no number is copied by hand.

    cd backend && uv run python ../eval/report_tables.py            # the test sets (final)
    cd backend && uv run python ../eval/report_tables.py --dev      # the development record
    # the same tables from other sets (eval/rehearse_final.sh: its stand-in sets)
    cd backend && uv run python ../eval/report_tables.py --sets <gen> <real> <supplement>

Each table is a list of (label, set folder, system) rows; a system is the result-file
label without its model suffix ("wide+rerank+jur@chunks-structure" for
"...~glm-4.7"), and a missing one stops the script rather than leaving a blank cell.
Formatting follows README: two decimals, p50 in seconds ("<0.1 s"), dollars a query to
three places ("0" below half a tenth of a cent: only query embeddings).
"""

import json
import sys

from evalset import DATA

RESULTS = DATA / "eval" / "results" / "retrieval-70docs"
SERVED = "wide+rerank+jur@chunks-structure"
HYBRID = "hybrid@chunks-structure"
AGENT = "agent+pool+rerank+jur@chunks-structure"
# chunking, search, system: the brief's comparisons, one row each
ABLATION = [
    ("fixed windows", "BM25", "bm25@chunks-fixed"),
    ("fixed windows", "dense", "dense@chunks-fixed"),
    ("fixed windows", "hybrid", "hybrid@chunks-fixed"),
    ("per article", "BM25", "bm25@chunks-structure"),
    ("per article", "dense", "dense@chunks-structure"),
    ("per article", "hybrid", HYBRID),
    ("per article", "hybrid + reranker", "hybrid+rerank@chunks-structure"),
    ("per article", "+ translation candidates", "bilingual_union+rerank@chunks-structure"),
    ("per article", "**served** (+ wider pool, jurisdiction)", SERVED),
]
SLICES = [
    ("lang=ko->ko", "Korean question -> Korean document"),
    ("lang=ko->en", "Korean -> English"),
    ("lang=en->en", "English -> English"),
    ("lang=en->ko", "English -> Korean"),
    ("file_type=pdf", "text PDF"),
    ("file_type=hwpx", "HWPX"),
    ("file_type=docx", "DOCX"),
    ("file_type=scan", "scanned PDF (OCR)"),
    ("kind=table", "answer in a table"),
    ("field=labor", "labor"),
    ("field=realestate", "real estate"),
    ("kind=real", "real user questions"),
    ("answers=agree", "generated, the two reference answers agree"),
    ("answers=disagree", "generated, the two reference answers disagree"),
]


def summary(folder: str) -> dict:
    path = RESULTS / folder / "summary.json"
    if not path.exists():
        raise SystemExit(f"no {path}: run run_retrieval.py --set ... on it first")
    return json.loads(path.read_text("utf-8"))


def system_summary(summ: dict, system: str, folder: str) -> dict:
    """The summary of `system`: its label with the model suffix and nothing more (a
    "~labor-prompts" variant is another run, not this one)."""
    keys = [k for k in summ if k == system or (k.startswith(system + "~") and k.count("~") == 1)]
    if len(keys) != 1:
        raise SystemExit(f"{folder}: {system} matches {keys or 'nothing'} in {sorted(summ)}")
    return summ[keys[0]]


def f2(x: float) -> str:
    return f"{x:.2f}"


def p50(ms: float) -> str:
    return "<0.1 s" if ms < 100 else f"{ms / 1000:.1f} s"


def dollars(x: float) -> str:
    # query embeddings (about $0.00001) round to nothing, as README says
    return "0" if round(x, 3) == 0 else f"{x:.3f}"


def headline(sets: list[tuple[str, str]]) -> str:
    """hit@10 / MRR of the served system against plain hybrid search, per set."""
    out = ["| Set | Questions | Served | Hybrid (BM25 + vectors) |", "|---|---|---|---|"]
    for label, folder in sets:
        summ = summary(folder)
        served = system_summary(summ, SERVED, folder)["all=all"]
        hybrid = system_summary(summ, HYBRID, folder)["all=all"]
        out.append(f"| {label} | {served['n']} "
                   f"| **{f2(served['span_hit@10'])} / {f2(served['span_mrr'])}** "
                   f"| {f2(hybrid['span_hit@10'])} / {f2(hybrid['span_mrr'])} |")  # fmt: skip
    return "\n".join(out)


def ablation(folder: str) -> str:
    summ = summary(folder)
    out = ["| Chunking | Search | hit@1 | hit@10 | MRR | nDCG@10 | p50 | $/query |",
           "|---|---|---|---|---|---|---|---|"]  # fmt: skip
    for chunking, search, system in ABLATION:
        overall = system_summary(summ, system, folder)["all=all"]
        cells = [f2(overall["span_hit@1"]), f2(overall["span_hit@10"]), f2(overall["span_mrr"]),
                 f2(overall["span_ndcg10"])]  # fmt: skip
        if system == SERVED:
            cells = [f"**{c}**" for c in cells]
        out.append(f"| {chunking} | {search} | " + " | ".join(cells)
                   + f" | {p50(overall['latency_ms_p50'])}"
                   + f" | {dollars(overall['cost_usd_per_query'])} |")  # fmt: skip
    return "\n".join(out)


def slices(folder: str) -> str:
    """hit@10 / MRR by slice, hybrid against served; slices the set has no item of are left out."""
    summ = summary(folder)
    hybrid, served = system_summary(summ, HYBRID, folder), system_summary(summ, SERVED, folder)
    out = ["| Slice | n | hybrid | served |", "|---|---|---|---|"]
    for key, label in SLICES:
        if key in served:
            out.append(f"| {label} | {served[key]['n']} "
                       f"| {f2(hybrid[key]['span_hit@10'])} / {f2(hybrid[key]['span_mrr'])} "
                       f"| {f2(served[key]['span_hit@10'])} / {f2(served[key]['span_mrr'])} |")  # fmt: skip
    out.append("")
    out.append("An item whose gold spans two file types or two answer languages is in no "
               "file-type or language row, so those rows do not add up to the set.")  # fmt: skip
    return "\n".join(out)


def agent(folders: list[tuple[str, str]]) -> str:
    """The served agent mode against the basic mode, per set."""
    out = [
        "| Set | System | hit@1 | hit@10 | MRR | p50 | $/query |",
        "|---|---|---|---|---|---|---|",
    ]
    for label, folder in folders:
        summ = summary(folder)
        for i, (name, system) in enumerate(
            (("basic", SERVED), ("**agent on the wide pool** (served agent mode)", AGENT))
        ):
            overall = system_summary(summ, system, folder)["all=all"]
            out.append(f"| {label if i == 0 else ''} | {name} | {f2(overall['span_hit@1'])} | {f2(overall['span_hit@10'])} "
                       f"| {f2(overall['span_mrr'])} | {p50(overall['latency_ms_p50'])} | {dollars(overall['cost_usd_per_query'])} |")  # fmt: skip
    return "\n".join(out)


FINAL_SETS = ("mixed_gen_test", "mixed_real_test", "mixed_gen_test_supplement")


def final(gen: str, real: str, supp: str) -> list[tuple[str, str]]:
    """The tables README shows after the final measurement (the test sets)."""
    both = f"{gen}+{real}"  # run_retrieval.py --set <gen> <real>: one summary, by question
    return [
        ("Headline (hit@10 / MRR)", headline([("Generated and real together", both), ("Generated", gen),
                                               ("Real user questions (government FAQs)", real),
                                               ("Supplement (scanned tables, US act + regulation pairs; looser exclusion)", supp)])),
        ("Ablation (generated and real together)", ablation(both)),
        ("By slice (generated and real together; hit@10 / MRR)", slices(both)),
        ("Agent mode", agent([(f"generated ({gen})", gen), (f"real ({real})", real)])),
    ]  # fmt: skip


def dev() -> list[tuple[str, str]]:
    """The tables README shows now (the development record), from the same summaries."""
    return [
        ("Headline (hit@10 / MRR)", headline([("Labor, generated (test)", "labor_gen_dev2"),
                                               ("Labor, real user questions (government FAQs)", "labor_real_dev2"),
                                               ("Real estate, generated (test)", "realestate_gen_dev2"),
                                               ("Real estate, real user questions", "realestate_real_dev2")])),
        ("Ablation (labor_gen_dev2)", ablation("labor_gen_dev2")),
        ("By slice (labor_gen_dev2; hit@10 / MRR)", slices("labor_gen_dev2")),
        ("By slice (realestate_gen_dev2; hit@10 / MRR)", slices("realestate_gen_dev2")),
    ]  # fmt: skip


def main() -> None:
    args = sys.argv[1:]
    if args == ["--dev"]:
        tables = dev()
    elif args[:1] == ["--sets"] and len(args) == 4:
        tables = final(*args[1:])
    elif not args:
        tables = final(*FINAL_SETS)
    else:
        raise SystemExit("usage: report_tables.py [--dev | --sets <gen> <real> <supplement>]")
    print("\n\n".join(f"### {title}\n\n{table}" for title, table in tables))


if __name__ == "__main__":
    main()
