import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "eval"))

from evalset import Gold
from repool import FINAL_SETS, FINAL_SYSTEMS, candidates, missing_systems, system_of


def test_final_mode_refuses_until_every_system_has_run(tmp_path):
    # the test sets are scored once: pooling with a system missing cannot be undone
    for name in FINAL_SETS:
        (tmp_path / name).mkdir()
        for s in FINAL_SYSTEMS[:-1]:
            label = f"{s}~glm-4.7" if "+" in s else s
            (tmp_path / name / f"{label}.jsonl").write_text("{}\n")
    lost = missing_systems(tmp_path, FINAL_SETS, FINAL_SYSTEMS)
    assert lost == {name: ["agent+pool+rerank+jur@chunks-structure"] for name in FINAL_SETS}
    for name in FINAL_SETS:
        (tmp_path / name / "agent+pool+rerank+jur@chunks-structure~glm-4.7.jsonl").write_text(
            "{}\n"
        )
    assert missing_systems(tmp_path, FINAL_SETS, FINAL_SYSTEMS) == {}
    assert (
        system_of(Path("hybrid+rerank@chunks-fixed~glm-4.7~rr-x.jsonl"))
        == "hybrid+rerank@chunks-fixed"
    )
    assert any(s.endswith("@chunks-fixed") for s in FINAL_SYSTEMS)  # fixed windows pooled too


def test_candidates_keep_the_index_a_chunk_came_from():
    # "d#3" is a different passage in each index; it was always looked up per article
    def hit(cid, start):
        return {"chunk_id": cid, "doc_id": "d", "start": start, "end": start + 50}

    item = SimpleNamespace(gold=[Gold("d", 0, 40, "")], also=[])
    rows = {
        "hybrid@chunks-structure.jsonl": {"q": {"retrieved": [hit("d#0", 0), hit("d#3", 300)]}},
        "hybrid@chunks-fixed.jsonl": {"q": {"retrieved": [hit("d#3", 900), hit("d#3", 900)]}},
    }
    assert candidates("s", "q", item, 5, rows) == [
        ("chunks-structure", "d#3"),
        ("chunks-fixed", "d#3"),
    ]
