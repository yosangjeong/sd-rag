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
        "| per article | + translation candidates | 0.85 | 0.93 | 0.89 | 0.90 | 3.0 s | 0.006 |"
        in table
    )
    assert "| Korean -> English | 49 | 0.47 / 0.12 | 0.94 / 0.87 |" in slices("labor_gen_dev2")
