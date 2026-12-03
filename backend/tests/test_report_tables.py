import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "eval"))

import pytest
from report_tables import RESULTS, ablation, dollars, headline, p50, slices


def test_formatting_follows_readme():
    assert (p50(1.9), p50(257.8), p50(5651.4)) == ("<0.1 s", "0.3 s", "5.7 s")
    assert (dollars(0.0), dollars(0.00001), dollars(0.0058)) == ("0", "0", "0.006")


@pytest.mark.skipif(
    not (RESULTS / "labor_gen_dev2" / "summary.json").exists(), reason="no stored results"
)
def test_tables_from_the_stored_dev_summaries_match_readme_as_written():
    # README's labor rows, copied by hand before the generator existed (2026-11-29)
    assert "| Labor, generated (test) | 338 | **0.96 / 0.90** | 0.78 / 0.54 |" in headline(
        [("Labor, generated (test)", "labor_gen_dev2")]
    )
    table = ablation("labor_gen_dev2")
    assert "| fixed windows | BM25 | 0.37 | 0.57 | 0.44 | 0.47 | <0.1 s | 0 |" in table
    assert (
        # nDCG 0.90 until 2026-12-03, when nDCG was capped at 1 (eval/evalset.py score)
        "| per article | + translation candidates | 0.85 | 0.93 | 0.89 | 0.89 | 3.0 s | 0.006 |"
        in table
    )
    assert "| Korean -> English | 49 | 0.47 / 0.12 | 0.94 / 0.87 |" in slices("labor_gen_dev2")


def test_the_final_tables_print_from_summaries_shaped_as_run_retrieval_writes_them(
    tmp_path, monkeypatch
):
    # the test sets' summaries exist only after the final measurement: fake ones here
    import json

    import report_tables as rt

    row = {"n": 10, "span_hit@1": 0.5, "span_hit@10": 0.9, "span_mrr": 0.6,
           "span_ndcg10": 0.7, "latency_ms_p50": 5651.4, "cost_usd_per_query": 0.012}  # fmt: skip
    systems = [system for _, _, system in rt.ABLATION] + [rt.AGENT]
    summ = {}
    for system in systems:
        label = (
            system if system.split("@")[0] in ("bm25", "dense", "hybrid") else system + "~glm-4.7"
        )
        summ[label] = {"all=all": row, "lang=ko->ko": row}
    summ["bilingual_union+rerank@chunks-structure~glm-4.7~labor-prompts"] = {"all=all": row}
    for folder in ("g", "r", "s", "g+r"):
        (tmp_path / folder).mkdir()
        (tmp_path / folder / "summary.json").write_text(json.dumps(summ), "utf-8")
    monkeypatch.setattr(rt, "RESULTS", tmp_path)
    tables = dict(rt.final("g", "r", "s"))
    assert list(tables) == ["Headline (hit@10 / MRR)", "Ablation (generated and real together)",
                            "By slice (generated and real together; hit@10 / MRR)", "Agent mode"]  # fmt: skip
    assert (
        "| Generated and real together | 10 | **0.90 / 0.60** | 0.90 / 0.60 |"
        in tables["Headline (hit@10 / MRR)"]
    )
    assert (
        "| **0.50** | **0.90** | **0.60** | **0.70** | 5.7 s | 0.012 |"
        in tables["Ablation (generated and real together)"]
    )
    assert "|  | **agent on the wide pool** (served agent mode) |" in tables["Agent mode"]
