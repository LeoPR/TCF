"""Contract of the prepared-column experiment. No native dependency in CI."""

import json
from pathlib import Path

import pytest

from scripts.bench_perf.api import measure, reuse
from scripts.bench_perf.api.reuse_report import (
    context_cost,
    summarize,
    summarize_frames,
)
from scripts.bench_perf.api.reuse_frames import prepare, send


@pytest.mark.parametrize("fmt", ["tcf", "quick", "col"])
def test_reorder_last_column_and_keep_types_and_escaped_names(fmt):
    rows = [
        {"a,b": i, "city": "São Paulo" if i % 2 else None, "tag": "雪"}
        for i in range(18)
    ]
    fields = ["tag", "a,b", "city"]
    blocks = reuse.fragments(fmt, measure.writer(fmt, rows))
    result = reuse.assemble(fmt, blocks, fields)
    got = measure.reader(fmt, result)
    assert measure.canonical(got) == measure.canonical(reuse.project(rows, fields))
    assert reuse.group(fmt, result, "city") == {"São Paulo": 9, None: 9}
    assert list(got[0]) == fields
    if fmt != "col":
        with pytest.raises(KeyError):
            reuse.assemble(fmt, blocks, ["missing"])

    def identity(b):
        return b

    cached = prepare(fmt, blocks, identity)
    assert send(fmt, blocks, identity, cached, fields) == result


def test_explicit_size_never_swallows_a_truncated_column():
    rows = [{"x": i, "y": i + 10} for i in range(8)]
    raw = measure.writer("quick", rows)
    with pytest.raises(ValueError, match="truncated"):
        reuse.fragments("quick", raw[:-1])


def test_shared_dictionary_must_repay_each_copy():
    base = [150] * 4
    trained = [100] * 4
    assert context_cost(base, trained, 100, 1) == dict(saved=100, first_profitable=3)
    assert context_cost(base, trained, 100, 2)["saved"] == 0
    assert context_cost(base, trained, 100, 4)["saved"] < 0
    assert context_cost(base, trained, 100, 0, 64)["first_profitable"] is None
    with pytest.raises(ValueError):
        context_cost(base, trained[:-1], 100, 1)


def test_record_and_column_controls_answer_same_grouping_without_rebuilding_records():
    rows = [{"city": "A", "n": 3}, {"city": "B", "n": 4}, {"city": "A", "n": 5}]
    for fmt in ("json", "col"):
        raw = measure.writer(fmt, rows)
        assert reuse.group(fmt, raw, "city") == {"A": 2, "B": 1}


def test_reuse_public_panels_are_paired_without_timing_thresholds():
    results = Path(__file__).resolve().parents[1] / "experiments/results/format1/reuse"
    data = json.loads((results / "evidence.json").read_bytes())
    frames = json.loads((results / "frames.json").read_bytes())
    assert data["sources"].keys() == frames.keys()
    assert data["reconstructions"] == 3402
    panel = summarize(data)
    assert panel["context"]["tcf"]["wins-1-0"] == 6
    assert panel["context"]["tcf"]["wins-4-0"] == 0
    assert summarize_frames(frames)["tcf-frames"]["relative_bytes"] == pytest.approx(
        0.8527143159
    )
    next(iter(data["sources"].values()))["context"]["pages"].pop()
    with pytest.raises(ValueError, match="32 test"):
        summarize(data)
