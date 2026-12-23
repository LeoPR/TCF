"""Tests for the Dataset Shaper (src/shaper/).

These tests require the SQLite databases to exist in the configured
data_root. Run `python scripts/csv_to_sqlite.py` first if needed.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

# shaper mora em src/ (gadget movido 2026-07-19); _paths/dataset_reader ficam em scripts/ (ver _needs_db)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from shaper import ShapeRequest, Shaper  # noqa: E402


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def shaper():
    return Shaper()


def _needs_db(name: str):
    """Skip test if SQLite DB doesn't exist."""
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
    from _paths import interim_db

    db = interim_db(name)
    if not db.exists():
        pytest.skip(f"SQLite DB not found: {db}. Run csv_to_sqlite.py first.")


# ---------------------------------------------------------------------------
# ShapeRequest validation
# ---------------------------------------------------------------------------


class TestShapeRequestValidation:
    def test_valid_minimal(self):
        r = ShapeRequest(dataset="adult-census")
        assert r.is_valid

    def test_valid_full(self):
        r = ShapeRequest(
            dataset="tpch-sf001",
            volume=100,
            seed=7,
            schema="core",
            order="random",
            join_level="flat",
        )
        assert r.is_valid

    def test_invalid_empty_dataset(self):
        r = ShapeRequest(dataset="")
        assert not r.is_valid

    def test_invalid_volume_negative(self):
        r = ShapeRequest(dataset="x", volume=-1)
        assert not r.is_valid

    def test_invalid_volume_fraction_out_of_range(self):
        r = ShapeRequest(dataset="x", volume=1.5)
        assert not r.is_valid

    def test_invalid_schema_name(self):
        r = ShapeRequest(dataset="x", schema="nope")
        assert not r.is_valid

    def test_valid_schema_list(self):
        r = ShapeRequest(dataset="x", schema=["table1"])
        assert r.is_valid

    def test_invalid_schema_empty_list(self):
        r = ShapeRequest(dataset="x", schema=[])
        assert not r.is_valid

    def test_invalid_join_level(self):
        r = ShapeRequest(dataset="x", join_level="semi")
        assert not r.is_valid

    def test_invalid_order(self):
        r = ShapeRequest(dataset="x", order="upside_down")
        assert not r.is_valid

    def test_valid_order_sorted(self):
        r = ShapeRequest(dataset="x", order="sorted:age")
        assert r.is_valid

    def test_invalid_compressibility(self):
        r = ShapeRequest(dataset="x", compressibility_range=(0.8, 0.2))
        assert not r.is_valid

    def test_assert_valid_raises(self):
        r = ShapeRequest(dataset="", volume=-5)
        with pytest.raises(ValueError):
            r.assert_valid()


# ---------------------------------------------------------------------------
# Pipeline — Adult (flat, 1 table)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("volume, expected", [(0, 0), (2, 2), (0.25, 25), (120, 100)])
@pytest.mark.parametrize("preserve_fk", [False, True])
def test_strata_volume_and_trace(volume, expected, preserve_fk):
    """A dominant group and many rare groups exercise rounding and exact volume."""
    from types import SimpleNamespace
    from shaper.strategies import fk_preserving, stratify, volume as sampler

    request = ShapeRequest(
        dataset="example",
        volume=volume,
        seed=7,
        stratify_by="group",
        fk_preserving=preserve_fk,
        fact_table="events",
    )
    rows = [{"id": i, "group": min(i, 19)} for i in range(100)]
    reader = SimpleNamespace(metadata={"tables": {"events": {}}})
    tables = {"events": rows}
    trace = []
    for step in (stratify, fk_preserving, sampler):
        tables = step.apply(reader, tables, request, trace)
    result = tables["events"]
    assert len(result) == len({r["id"] for r in result}) == expected
    assert result == sorted(result, key=lambda r: r["id"])
    if expected >= 20:
        assert len({r["group"] for r in result}) == 20
    assert any(f"n_sample={expected}," in line for line in trace)


def test_fk_shared_dimension_and_missing_keys():
    from types import SimpleNamespace
    from shaper.strategies.fk_preserving import apply

    reader = SimpleNamespace(
        metadata={
            "tables": {
                "orders": {
                    "fk": {
                        "buyer": "people.id",
                        "seller": "people.id",
                        "sku": "items.id",
                    }
                },
                "people": {"fk": {"region": "regions.id"}},
            }
        }
    )
    tables = {
        "people": [{"id": i, "region": i} for i in range(4)],
        "orders": [{"buyer": 1, "seller": 2, "sku": 7}],
        "regions": [{"id": i} for i in range(4)],
    }
    trace = []
    req = ShapeRequest(dataset="example", fk_preserving=True)
    sample = apply(reader, tables, req, trace)
    assert sample["people"] == tables["people"][1:3]
    assert sample["regions"] == tables["regions"][1:3]
    assert any("items not in tables" in line for line in trace)
    with pytest.raises(ValueError, match="people.id"):
        apply(reader, {**tables, "people": tables["people"][:2]}, req, [])
    with pytest.raises(ValueError, match="fact_table"):
        apply(
            reader,
            tables,
            ShapeRequest(dataset="example", fact_table="people", fk_preserving=True),
            [],
        )


def test_fk_long_chain_and_cycle():
    from types import SimpleNamespace
    from shaper.strategies.fk_preserving import apply

    tables = {str(i): [{"id": 0}, {"id": 1}] for i in reversed(range(13))}
    meta = {str(i): {"fk": {"id": f"{i + 1}.id"}} for i in range(12)}
    reader = SimpleNamespace(metadata={"tables": meta})
    req = ShapeRequest(dataset="example", fk_preserving=True, volume=1)
    sample = apply(reader, tables, req, [])
    assert len(sample["0"]) == 1
    assert all(rows == sample["0"] for rows in sample.values())
    meta["12"] = {"fk": {"id": "0.id"}}
    with pytest.raises(ValueError, match="cycle"):
        apply(reader, tables, req, [])


def test_join_alias_preserves_label_after_prefix():
    from types import SimpleNamespace
    from shaper.strategies.join import _build_flat_sql

    reader = SimpleNamespace(
        metadata={
            "tables": {
                "fact": {
                    "fk": {
                        "l_supplier_key": "suppliers.id",
                        "location_key": "cities.id",
                    }
                },
                "suppliers": {"columns": {"name": {"type": "string"}}},
                "cities": {"columns": {"name": {"type": "string"}}},
            }
        }
    )
    sql = _build_flat_sql(reader, ["fact", "suppliers", "cities"], {})
    assert 'AS "supplier_name"' in sql and 'AS "location_name"' in sql


@pytest.mark.requires_data
class TestShaperAdult:
    @pytest.fixture(autouse=True)
    def _check_db(self):
        _needs_db("adult-census")

    def test_full_dataset(self, shaper):
        r = shaper.apply(ShapeRequest(dataset="adult-census"))
        assert r.total_rows == 48842
        assert "adult" in r.table_names

    def test_volume_fraction(self, shaper):
        r = shaper.apply(ShapeRequest(dataset="adult-census", volume=0.1))
        assert 4800 <= r.total_rows <= 4900

    def test_volume_absolute(self, shaper):
        r = shaper.apply(ShapeRequest(dataset="adult-census", volume=50))
        assert r.total_rows == r.stats["rows_after"] == 50
        assert r.stats["rows_before"] == 48842
        assert any(line.startswith("volume: adult") for line in r.trace)

    def test_volume_zero(self, shaper):
        r = shaper.apply(ShapeRequest(dataset="adult-census", volume=0))
        assert r.total_rows == 0

    def test_seed_controls_sample(self, shaper):
        def sample(seed):
            req = ShapeRequest(
                dataset="adult-census", volume=20, order="random", seed=seed
            )
            return shaper.apply(req).tables["adult"]

        first = sample(42)
        assert first == sample(42)
        assert first != sample(99)

    def test_sorted_order(self, shaper):
        r = shaper.apply(
            ShapeRequest(dataset="adult-census", volume=10, order="sorted:age")
        )
        ages = [row["age"] for row in r.tables["adult"]]
        assert ages == sorted(ages)

    def test_reverse_order(self, shaper):
        r = shaper.apply(
            ShapeRequest(dataset="adult-census", volume=10, order="reverse:age")
        )
        ages = [row["age"] for row in r.tables["adult"]]
        assert ages == sorted(ages, reverse=True)


@pytest.mark.requires_data
class TestShaperTPCH:
    @pytest.fixture(autouse=True)
    def _check_db(self):
        _needs_db("tpch-sf001")

    def test_full_dataset(self, shaper):
        r = shaper.apply(ShapeRequest(dataset="tpch-sf001"))
        assert len(r.table_names) == 8
        assert r.total_rows > 80000

    def test_schema_minimal(self, shaper, monkeypatch):
        from shaper.pipeline import DatasetReader

        loaded = []
        rows = DatasetReader.rows

        def record(reader, table):
            loaded.append(table)
            return rows(reader, table)

        monkeypatch.setattr(DatasetReader, "rows", record)
        result = shaper.apply(ShapeRequest(dataset="tpch-sf001", schema="minimal"))
        assert loaded == result.table_names == ["customer"]
        assert result.total_rows == 1500
        assert result.stats["tables_before"] == 8
        assert result.stats["rows_before"] > 80000

    def test_schema_core(self, shaper):
        r = shaper.apply(ShapeRequest(dataset="tpch-sf001", schema="core"))
        assert set(r.table_names) == {"customer", "orders"}

    def test_schema_chain(self, shaper):
        r = shaper.apply(ShapeRequest(dataset="tpch-sf001", schema="chain"))
        assert set(r.table_names) == {"customer", "orders", "lineitem"}

    def test_schema_custom(self, shaper):
        r = shaper.apply(
            ShapeRequest(dataset="tpch-sf001", schema=["nation", "region"])
        )
        assert set(r.table_names) == {"nation", "region"}
        assert r.total_rows == 30  # 25 nations + 5 regions

    def test_schema_chain_with_volume(self, shaper):
        r = shaper.apply(
            ShapeRequest(dataset="tpch-sf001", schema="chain", volume=0.01)
        )
        for name in r.table_names:
            assert len(r.tables[name]) > 0  # not empty

    def test_volume_applies_per_table(self, shaper):
        r = shaper.apply(ShapeRequest(dataset="tpch-sf001", schema="core", volume=10))
        # Each table gets 10 rows independently
        assert (
            r.tables["customer"] == r.tables["customer"][:10]
            or len(r.tables["customer"]) == 10
        )
        assert len(r.tables["orders"]) == 10


# ---------------------------------------------------------------------------
# Stratification (ticket 19)
# ---------------------------------------------------------------------------


@pytest.mark.requires_data
class TestShaperStratify:
    @pytest.fixture(autouse=True)
    def _check_db(self):
        _needs_db("adult-census")

    def test_stratify_by_sex(self, shaper):
        r = shaper.apply(
            ShapeRequest(
                dataset="adult-census",
                volume=40,
                stratify_by="sex",
            )
        )
        sexes = {}
        for row in r.tables["adult"]:
            sexes[row["sex"]] = sexes.get(row["sex"], 0) + 1
        # Both sexes should be represented
        assert "Male" in sexes and "Female" in sexes
        assert r.total_rows == 40

    def test_stratify_proportional(self, shaper):
        # Stratify PROPORCIONAL espelha a populacao, NAO 50/50.
        # Adult Census: ~66.85% Male / ~33.15% Female -> vol=100 da 67/33
        # (alocacao proporcional Neyman). Validacao estatistica formal
        # (chi2 + TVD) em test_shaper_scientific.py::TestP2. Fix de
        # T-FIX-SHAPER-STRATIFY-TEST (era xfail com expectativa 50/50 errada).
        r = shaper.apply(
            ShapeRequest(
                dataset="adult-census",
                volume=100,
                stratify_by="sex",
            )
        )
        sexes = {}
        for row in r.tables["adult"]:
            sexes[row["sex"]] = sexes.get(row["sex"], 0) + 1
        assert sexes["Male"] + sexes["Female"] == 100
        assert sexes["Male"] > sexes["Female"], (
            "deve refletir maioria Male da populacao"
        )
        assert 63 <= sexes["Male"] <= 71, f"Male={sexes['Male']} fora de ~67"
        assert 29 <= sexes["Female"] <= 37, f"Female={sexes['Female']} fora de ~33"

    def test_stratify_without_volume_returns_all(self, shaper):
        r = shaper.apply(
            ShapeRequest(
                dataset="adult-census",
                stratify_by="sex",
            )
        )
        assert r.total_rows == 48842

    def test_stratify_nonexistent_column_warns(self, shaper):
        r = shaper.apply(
            ShapeRequest(
                dataset="adult-census",
                volume=10,
                stratify_by="nonexistent",
            )
        )
        assert any("WARNING" in t for t in r.trace)


# ---------------------------------------------------------------------------
# Compressibility (ticket 20)
# ---------------------------------------------------------------------------


@pytest.mark.requires_data
class TestShaperCompressibility:
    @pytest.fixture(autouse=True)
    def _check_db(self):
        _needs_db("adult-census")

    def test_easy_vs_hard_direction(self, shaper):
        r_easy = shaper.apply(
            ShapeRequest(
                dataset="adult-census",
                compressibility_range=(0.0, 0.2),
            )
        )
        r_hard = shaper.apply(
            ShapeRequest(
                dataset="adult-census",
                compressibility_range=(0.8, 1.0),
            )
        )

        def avg_score(result):
            (summary,) = [t for t in result.trace if "avg_score:" in t]
            return float(summary.rsplit(" -> ", 1)[1].rstrip(")"))

        assert 0 < r_easy.total_rows < 48842
        assert 0 < r_hard.total_rows < 48842
        assert avg_score(r_easy) < avg_score(r_hard)

    def test_full_range_returns_all(self, shaper):
        r = shaper.apply(
            ShapeRequest(
                dataset="adult-census",
                compressibility_range=(0.0, 1.0),
            )
        )
        assert r.total_rows == 48842

    def test_with_volume(self, shaper):
        r = shaper.apply(
            ShapeRequest(
                dataset="adult-census",
                compressibility_range=(0.0, 0.5),
                volume=50,
            )
        )
        assert r.total_rows <= 50


# ---------------------------------------------------------------------------
# Join level (ticket 21)
# ---------------------------------------------------------------------------


@pytest.mark.requires_data
class TestShaperJoin:
    @pytest.fixture(autouse=True)
    def _check_db(self):
        _needs_db("tpch-sf001")

    def test_normalized_keeps_separate(self, shaper):
        r = shaper.apply(
            ShapeRequest(
                dataset="tpch-sf001",
                schema="core",
                join_level="normalized",
            )
        )
        assert "customer" in r.table_names
        assert "orders" in r.table_names

    def test_flat_produces_single_table(self, shaper):
        r = shaper.apply(
            ShapeRequest(
                dataset="tpch-sf001",
                schema="core",
                join_level="flat",
            )
        )
        assert len(r.table_names) == 1
        flat_name = r.table_names[0]
        assert "flat" in flat_name

    def test_flat_resolves_fk_names(self, shaper):
        r = shaper.apply(
            ShapeRequest(
                dataset="tpch-sf001",
                schema="core",
                join_level="flat",
                volume=3,
            )
        )
        flat_name = r.table_names[0]
        cols = list(r.tables[flat_name][0].keys())
        # Should have a resolved customer name column
        assert "custkey_c_name" in cols

    def test_flat_single_table_passthrough(self, shaper):
        r = shaper.apply(
            ShapeRequest(
                dataset="tpch-sf001",
                schema="minimal",
                join_level="flat",
            )
        )
        # Only 1 table selected, flat has no effect
        assert r.total_rows == 1500

    def test_flat_with_volume(self, shaper):
        r = shaper.apply(
            ShapeRequest(
                dataset="tpch-sf001",
                schema="core",
                join_level="flat",
                volume=10,
            )
        )
        assert r.total_rows == 10

    def test_flat_adult_no_effect(self, shaper):
        _needs_db("adult-census")
        r = shaper.apply(
            ShapeRequest(
                dataset="adult-census",
                join_level="flat",
            )
        )
        # Adult is 1 table, flat has no joins to do
        assert r.total_rows == 48842


# ---------------------------------------------------------------------------
# Combined / edge cases (ticket 22)
# ---------------------------------------------------------------------------


@pytest.mark.requires_data
class TestShaperCombined:
    @pytest.fixture(autouse=True)
    def _check_db(self):
        _needs_db("adult-census")

    def test_stratify_plus_compressibility(self, shaper):
        r = shaper.apply(
            ShapeRequest(
                dataset="adult-census",
                volume=50,
                stratify_by="sex",
                compressibility_range=(0.3, 0.7),
            )
        )
        assert r.total_rows <= 50
        # Both sexes should still be represented
        sexes = set(row["sex"] for row in r.tables["adult"])
        assert len(sexes) == 2

    def test_all_dimensions_adult(self, shaper):
        r = shaper.apply(
            ShapeRequest(
                dataset="adult-census",
                volume=20,
                schema="full",
                join_level="normalized",
                order="sorted:age",
                stratify_by="sex",
                compressibility_range=(0.2, 0.8),
                seed=99,
            )
        )
        assert r.total_rows <= 20
        ages = [row["age"] for row in r.tables["adult"]]
        assert ages == sorted(ages)

    def test_all_dimensions_tpch(self, shaper):
        _needs_db("tpch-sf001")
        r = shaper.apply(
            ShapeRequest(
                dataset="tpch-sf001",
                volume=10,
                schema="core",
                join_level="flat",
                order="random",
                seed=42,
            )
        )
        assert r.total_rows == 10
        assert len(r.table_names) == 1  # flat

    def test_invariant_never_more_than_requested(self, shaper):
        for vol in [1, 5, 10, 50, 100]:
            r = shaper.apply(
                ShapeRequest(
                    dataset="adult-census",
                    volume=vol,
                    order="random",
                )
            )
            assert r.total_rows <= vol

    def test_determinism_across_all_dimensions(self, shaper):
        req = ShapeRequest(
            dataset="adult-census",
            volume=15,
            stratify_by="sex",
            compressibility_range=(0.3, 0.7),
            order="random",
            seed=42,
        )
        r1 = shaper.apply(req)
        r2 = shaper.apply(req)
        assert r1.tables["adult"] == r2.tables["adult"]
