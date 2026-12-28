"""Scientific controls. Never gate on this machine's elapsed times."""

import hashlib
import json
from pathlib import Path

import pytest

from scripts.bench_perf.api import audit, measure, queries, report

ROOT = Path(__file__).resolve().parents[1]


def test_published_contrast_is_paired_by_source():
    data = json.loads(
        (ROOT / "experiments/results/format1/api/evidence.json").read_bytes()
    )
    result = report.summarize(data)
    assert len(result["primary"]["by_source"]) == 6
    assert result["primary"]["wins"] == 6
    assert result["primary"]["p"] == 1 / 32
    assert result["primary"]["median"] == pytest.approx(0.879248901)
    # A generated source, repeated measurements and edge cases have no vote.
    assert result["panels"]["30"]["tcf-gz"]["sources"] == 6
    del data["cases"]["adult-census-30-0-page"]
    with pytest.raises(ValueError, match="seven pairs"):
        report.summarize(data)


def test_exact_test_discards_ties_and_is_two_sided():
    assert report.signs([1, 1])["p"] == 1
    assert report.signs([1, 2, 2, 2, 2, 2, 0.5])["p"] == 14 / 64
    assert report.signs([1, 0.5, 0.5, 0.5, 0.5, 0.5, 2])["p"] == 14 / 64


def test_network_thresholds_and_equal_rtt():
    assert report.crossover(1000, 2) == {"below_mbps": 4}
    assert report.crossover(-1000, -2) == {"above_mbps": 4}
    assert report.crossover(0, 1) == "none"
    assert report.crossover(1, 0) == "all"
    assert report.crossover(0, 0) == "tie"
    for rtt in (5, 40, 150):
        assert report.wan(3, 1000, 4, rtt) == report.wan(1, 2000, 4, rtt) == rtt + 5
        assert report.wan(3, 1000, 1, rtt) < report.wan(1, 2000, 1, rtt)
    with pytest.raises(ValueError):
        report.wan(1, 1000, 0, 40)


def test_factor_interaction_pairs_same_implementation():
    ratios = report.interaction(
        {
            "tcf/py": 8,
            "tcf/native": 4,
            "json/py": 4,
            "json/native": 1,
            "noseq/py": 6,
            "noseq/native": 3,
        }
    )
    assert ratios["ratio_of_ratios"] == 2
    assert ratios["seq_interaction"] == 1


def test_typed_reconstruction_and_corrupt_or_missing_artifacts(tmp_path):
    for stage in ("outputs", "intermediates"):
        (tmp_path / stage).mkdir()
    data = [{"city": "São José", "v": None}, {"city": "雪", "v": 3}]
    original = measure.canonical(data)
    for name in ("col-gz", "quick-gz", "tcf", "json"):
        raw = measure.writer(name, data)
        measure.validate(tmp_path, "k", name, raw, original)
        stats = {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
        mid, proof = audit.audit_wire(tmp_path, "k", name, original, stats)
        (tmp_path / "outputs" / proof).write_bytes(b"[]")
        with pytest.raises(ValueError, match="roundtrip"):
            audit.audit_wire(tmp_path, "k", name, original, stats)
        (tmp_path / "intermediates" / mid).unlink()
        with pytest.raises(FileNotFoundError):
            audit.audit_wire(tmp_path, "k", name, original, stats)


def test_queries_compare_equal_work_for_absent_and_rare_keys():
    from tcf import view

    rows = [{"item": "a", "n": 2}, {"item": "a", "n": 3}, {"item": "b", "n": 7}]
    ops, selectivity = queries.plan(
        rows, {"group": "item", "field": "n", "source": "example"}
    )
    assert selectivity == {"mode": 2 / 3, "rare": 1 / 3, "miss": 0}
    for ref, lazy in ops.values():
        state = view(measure.writer("tcf", rows).decode())
        queries.check_answer(ref(rows), lazy(state))
        queries.check_answer(ref(rows), lazy(state))
