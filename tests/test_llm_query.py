"""No model, API key or codec is needed to verify context and SQL scoring."""

import json
import sqlite3
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from llm_query import Clarification, context, prompt  # noqa: E402
from llm_query.benchmark import replay, samples, tasks  # noqa: E402
from llm_query.cases import GLOSSARY, ONE_OF, REFERENCES  # noqa: E402
from llm_query.evaluation import covers, database, judge  # noqa: E402

sql = pytest.mark.skipif(
    not hasattr(sqlite3.Connection, "setlimit"),
    reason="SQLite limits require Python 3.11+",
)


def metadata(dataset):
    return json.loads(
        (ROOT / "datasets" / "canonical" / dataset / "metadata.json").read_text(
            encoding="utf-8"
        )
    )


def test_bridge_and_approved_projection():
    meta = metadata("tpch-sf001")
    question = "Qual o valor dos pedidos por país?"
    schema = context(question, meta, glossary=GLOSSARY["tpch-sf001"])
    assert set(schema["tables"]) == {"nation", "orders", "customer"}
    assert len(schema["fk"]) == 2
    assert set(schema["tables"]["customer"]["columns"]) == {"c_custkey", "c_nationkey"}
    assert "o_totalprice" in schema["tables"]["orders"]["columns"]
    assert "n_name" in schema["tables"]["nation"]["columns"]
    assert "c_name" not in prompt(question, schema)


def test_stats_are_explicit_bands_without_rows_notes_or_frequent_values():
    meta = metadata("adult-census")
    meta["tables"]["adult"]["columns"]["education"]["note"] = "PRIVATE"
    question = "Quais níveis de education?"
    plain = context(question, meta)
    profiled = context(
        question,
        meta,
        sample={"adult": [{"education": "PRIVATE"}, {"education": None}]},
    )
    assert "sample_rows" not in plain["tables"]["adult"]
    assert "PRIVATE" not in prompt(question, profiled)
    col = profiled["tables"]["adult"]["columns"]["education"]
    assert col["sample_distinct"] == "1-9" and col["sample_has_null"]


@pytest.mark.parametrize(
    "question",
    [
        "",
        "Qual é o faturamento?",
        "part e supplier",
        "Qual o total investido em fornecimento?",
    ],
)
def test_incomplete_or_ambiguous_request(question):
    with pytest.raises(Clarification):
        context(question, metadata("tpch-sf001"), glossary=GLOSSARY["tpch-sf001"])


@sql
def test_multiple_draws_whole_result_and_context():
    with (
        database({"t": [{"x": 1, "y": 1}]}) as a,
        database({"t": [{"x": 2, "y": 1}, {"x": 3, "y": 1}]}) as b,
    ):
        suite = [(db, db.query("SELECT sum(x) FROM t")) for db in (a, b)]
        assert judge(suite, "SELECT SUM(x) FROM t")[0] == "pass"
        for wrong in (
            "SELECT SUM(y) FROM t",
            "SELECT SUM(x),1 FROM t",
            "SELECT SUM(x) FROM t UNION ALL SELECT 1",
            "SELECT 1",
            "SELECT SUM(x)*1.01 FROM t",
        ):
            assert judge(suite, wrong)[0] == "wrong_result"
        hidden = {"tables": {"t": {"columns": {"y": {}}}}}
        assert (
            judge(suite, "SELECT SUM(x) FROM t", schema=hidden)[0] == "outside_context"
        )
        ties = [(b, b.query("SELECT x FROM t"))]
        assert judge(ties, "SELECT max(x) FROM t", one_of=True)[0] == "pass"
        assert judge(ties, "SELECT x FROM t ORDER BY x DESC")[0] == "wrong_result"


@sql
def test_reader_is_bounded_and_read_only():
    with database({"t": [{"x": i} for i in range(100)]}) as db:
        suite = [(db, db.query("SELECT count(*) FROM t"))]
        for statement in (
            "DELETE FROM t",
            "ATTACH ':memory:' AS shadow",
            "PRAGMA table_info(t)",
            "SELECT name FROM sqlite_master",
            "SELECT 1; SELECT 2",
            "SELECT randomblob(1)",
            "SELECT a.x FROM t a, t b",
            "SELECT count(*) FROM t a, t b, t c, t d",
        ):
            assert judge(suite, statement)[0] == "rejected"
        assert db.query("SELECT count(*) FROM t").rows == [(100,)]


@sql
def test_recorded_scores_are_not_reused():
    with database({"adult": [{"age": 25}]}) as db:
        suites = {"q_avg_age": [(db, db.query("SELECT AVG(age) FROM adult"))]}
        record = dict(
            seed=1,
            question="q_avg_age",
            dataset="adult-census",
            variant="local",
            model="example",
            sql="SELECT count(*) FROM adult",
            ok=True,
        )
        assert (
            list(replay("adult-census", [record], suites))[0]["outcome"]
            == "wrong_result"
        )
        with pytest.raises(ValueError, match="duplicate"):
            list(replay("adult-census", [record, record], suites))


@sql
@pytest.mark.requires_data
@pytest.mark.parametrize("dataset", REFERENCES)
def test_prompt_coverage_and_oracles(dataset):
    from shaper import Shaper
    from _paths import interim_db
    from llm_query.cases import sample_request

    if not interim_db(dataset).is_file():
        pytest.skip(f"Local SQLite hub missing for {dataset}")
    profile = Shaper().apply(sample_request(dataset, 100, 53))
    with samples(dataset) as suites:
        for t in tasks(dataset, metadata(dataset), profile=profile.tables):
            query = REFERENCES[dataset][t.question]
            should_ask = (
                dataset == "tpch-sf001"
                and t.question == "q_sum"
                and t.level in ("N2", "N3")
                and t.scope != "full"
            )
            assert bool(t.clarification) == should_ask
            if should_ask:
                assert t.evaluate(suites, query)[0] == "clarify"
                continue
            assert t.covered(suites), (t.question, t.level)
            assert query not in t.text
            if t.question not in ONE_OF:
                assert t.evaluate(suites, query)[0] == "pass"

    # The separate question bank also exercises combinations outside the
    # partsupp star. SQL reads are an oracle only after context selection.
    from shaper import ShapeRequest

    request = ShapeRequest(
        dataset=dataset, volume=257, seed=109, fk_preserving=dataset == "tpch-sf001"
    )
    draw = Shaper().apply(request)
    bank = ROOT / "datasets" / "questions" / f"{dataset}.json"
    with database(draw.tables) as db:
        for item in json.loads(bank.read_text(encoding="utf-8"))["questions"]:
            schema = context(item["text_pt"], draw.metadata, glossary=GLOSSARY[dataset])
            assert covers(schema, db.query(item["sql"]).reads), item["id"]


def test_unknown_reference_and_ambiguous_identifier():
    fields = {"id": {"type": "int"}}
    meta = {"tables": {"users": {"columns": fields}, "orders": {"columns": fields}}}
    with pytest.raises(Clarification):
        context("id", meta)
    assert set(context("users.id", meta)["tables"]) == {"users"}
    with pytest.raises(Clarification):
        context("users e orders", meta)


@sql
def test_prediction_grid_keeps_failures_and_excludes_unseen_fields():
    from llm_query.benchmark import summarize
    from scripts.bench_llm_query import cases, score

    dataset = "adult-census"
    grid = [t for t in cases(dataset) if t.question == "q_count"]
    record = dict(
        model="a",
        dataset=dataset,
        level="N0",
        scope="focused",
        question="q_count",
        sql="SELECT COUNT(age) FROM adult",
    )
    with database({"adult": [{"age": 21}]}) as db:
        suites = {"q_count": [(db, db.query("SELECT COUNT(*) FROM adult"))]}
        scores = list(score(grid, [record], suites))
        assert len(scores) == len(grid)
        assert sum(s["outcome"] == "outside_context" for s in scores) == 1
        assert all(not r["complete"] for r in summarize(scores))
        with pytest.raises(ValueError, match="duplicate"):
            list(score(grid, [record, record], suites))


def test_sqlite_catalog_never_reads_records_or_default_values():
    from contextlib import closing
    from llm_query.catalog import sqlite_catalog

    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript("""
            CREATE TABLE parents(id INTEGER PRIMARY KEY, label TEXT NOT NULL DEFAULT 'PRIVATE');
            CREATE TABLE sales(id INTEGER PRIMARY KEY, buyer INTEGER REFERENCES parents, cost REAL);
            CREATE TABLE unrelated(id INTEGER);
            INSERT INTO parents VALUES (1, 'PRIVATE');
        """)

        def deny_data(action, table, *args):
            if action == sqlite3.SQLITE_READ and table in {
                "sales",
                "parents",
                "unrelated",
            }:
                return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK

        db.set_authorizer(deny_data)
        meta = sqlite_catalog(db, ["sales", "parents"])
        assert "PRIVATE" not in str(meta) and "unrelated" not in str(meta)
        assert context("cost por label", meta)["fk"] == ["sales.buyer = parents.id"]
        with pytest.raises(ValueError, match="Unknown table"):
            sqlite_catalog(db, ["ghost"])
