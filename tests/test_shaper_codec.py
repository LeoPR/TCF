"""Cross-check the codec against complete rows selected by the Shaper."""

import json
import sys
from collections import Counter
from pathlib import Path

import pytest

from tcf import decode, encode, view

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from shaper import ShapeRequest, Shaper  # noqa: E402
from shaper._stratify_metrics import compute_stratification_metrics  # noqa: E402
from _paths import interim_db  # noqa: E402


def _canonical(rows):
    # Keep the distinction between integers, floats, booleans, nulls and strings.
    return json.dumps(rows, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


SCENARIOS = [
    ("adult-census", "adult", 100, 219, "random", "class", "education"),
    (
        "ibge-municipios",
        "municipios",
        1000,
        53,
        "sorted:uf_sigla",
        "uf_sigla",
        "regiao_nome",
    ),
    ("wine-quality", "wine", 20, 301, "natural", "variant", "quality"),
    ("beijing-pm25", "beijing_pm25", 365, 918, "random", "cbwd", "pm2.5"),
    ("online-retail", "online_retail", 250, 317, "random", "Country", "Quantity"),
    ("tpch-sf001", "orders", 200, 629, "random", "o_orderstatus", "o_orderpriority"),
]


@pytest.mark.requires_data
@pytest.mark.parametrize(
    "dataset, table, size, seed, order, group, field",
    SCENARIOS,
)
def test_shaped_records(dataset, table, size, seed, order, group, field):
    if not interim_db(dataset).exists():
        pytest.skip(f"Local SQLite hub missing for {dataset}")
    sample = Shaper().apply(
        ShapeRequest(
            dataset=dataset,
            schema=[table],
            volume=size,
            order=order,
            seed=seed,
            stratify_by=group,
        )
    )
    rows = sample.tables[table]
    (metrics,) = sample.stratification_metrics()
    counts = Counter(row[group] for row in rows)
    assert metrics["n_sample"] == len(rows) == size < metrics["n_pop"]
    assert len(counts) == metrics["n_groups"] > 1
    assert {str(k): n for k, n in counts.items()} == {
        k: v["sample_count"] for k, v in metrics["groups"].items()
    }
    expected = _canonical(rows)
    wire = encode(rows)
    assert _canonical(decode(wire, max_length=size)) == expected
    with pytest.raises(ValueError, match="max_length"):
        decode(wire, max_length=size - 1)

    # Query before select() fills the cache. Compare against the sampled rows
    # directly, so the reader and the view cannot hide the same mistake.
    v = view(wire)
    assert v.count() == size
    assert v.group_count(group) == counts
    for key in counts:
        expected_pairs = Counter(row[field] for row in rows if row[group] == key)
        assert v.where(group, key).group_count(field) == expected_pairs
    assert _canonical(v.select()) == expected


@pytest.mark.requires_data
def test_wine_joint_coverage():
    """A small payload can represent the strata but miss combinations."""
    if not interim_db("wine-quality").exists():
        pytest.skip("Local SQLite hub missing for wine-quality")

    def pairs(size, seed):
        request = ShapeRequest(
            dataset="wine-quality",
            schema=["wine"],
            volume=size,
            stratify_by="variant",
            seed=seed,
        )
        rows = Shaper().apply(request).tables["wine"]
        return Counter((row["variant"], row["quality"]) for row in rows)

    population = pairs(None, 301)
    # Compare volumes within each draw. Rare pairs can still be missing at 1000.
    for seed in (301, 7, 42, 109, 2026):
        small, large = pairs(20, seed), pairs(1000, seed)
        assert len(small) < len(large) <= len(population), seed
        small_tvd = compute_stratification_metrics(population, small)["tvd"]
        large_tvd = compute_stratification_metrics(population, large)["tvd"]
        assert large_tvd < small_tvd, seed
