"""The experimental writer uses the production reader and rejects unsafe inputs."""

import pytest

import tcf
from scripts.bench_perf import profiles


@pytest.mark.parametrize(
    "rows",
    [
        [{"x": "same"}] * 10 + [{"x": "different"}],
        [
            {"": "á", "a:b": True, "x": None, "n": 2.5},
            {"": "", "a:b": False, "x": "^1", "n": 2},
        ],
        [{"literal": value} for value in [None, "#TCF1", "*3|x", "0", "", "\\", "雪"]],
    ],
)
def test_quick_records(rows):
    wire = profiles.quick(rows)
    assert wire.startswith("#TCF1R")
    assert profiles.compact(tcf.decode(wire)) == profiles.compact(rows)
    assert tcf.view(wire).count() == len(rows)


@pytest.mark.parametrize(
    "rows",
    [
        [],
        [{}],
        [{"a": 1}, {"b": 2}],
        [{"k": []}],
        [{"k": "a\nb"}],
        [{"k": None}, {"k": "\r"}],
        [{"k": float("inf")}],
        [{"k": False}, {"k": 0}],
    ],
)
def test_quick_rejects_unsupported(rows):
    with pytest.raises(ValueError):
        profiles.quick(rows)


def test_benchmark_rejects_type_loss(monkeypatch, tmp_path):
    for folder in ("inputs", "intermediates", "outputs"):
        (tmp_path / folder).mkdir()
    monkeypatch.setitem(
        profiles.PROFILES, "quick", (profiles.quick, lambda _: [{"x": 1}])
    )
    with pytest.raises(ValueError, match="round-trip"):
        profiles.measure(tmp_path, "types", [{"x": True}], 1)


def test_layout_control_and_benchmark_artifacts(tmp_path):
    for folder in ("inputs", "intermediates", "outputs"):
        (tmp_path / folder).mkdir()
    rows = [{"a": 2, "b": None}, {"a": 3, "b": "á"}]
    measurements = profiles.measure(tmp_path, "pair", rows, 1)
    size = profiles.column_json_size(tmp_path, "pair", rows)
    assert size == len(profiles.compact({"a": [2, 3], "b": [None, "á"]}).encode())
    assert set(measurements) == {"json", "quick", "tcf"}
    for name in (*measurements, "columns"):
        proof = tmp_path / "outputs" / f"pair.{name}.roundtrip.json"
        assert proof.read_bytes() == (tmp_path / "inputs/pair.json").read_bytes()
