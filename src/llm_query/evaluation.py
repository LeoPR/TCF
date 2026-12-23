"""Offline differential tests over disposable SQLite copies of trusted samples."""

from __future__ import annotations

import math
import sqlite3
from contextlib import contextmanager, closing
from dataclasses import dataclass


def _quote(identifier):
    return '"' + identifier.replace('"', '""') + '"'


@dataclass(frozen=True)
class Answer:
    rows: list
    width: int
    reads: frozenset
    steps: int


_FUNCTIONS = frozenset(
    "count sum total avg min max round coalesce ifnull lower upper length trim "
    "substr abs nullif date strftime like dense_rank rank row_number".split()
)


class Sample:
    """A local SQL test fixture. Never open a source database for candidate SQL."""

    def __init__(self, connection, tables):
        self._db = connection
        self._tables = tables

    def query(self, sql):
        if not isinstance(sql, str) or not sql.strip():
            raise ValueError("missing SQL")
        reads = set()
        steps = 0

        def authorize(action, table, column, db, source):
            if action == sqlite3.SQLITE_SELECT:
                return sqlite3.SQLITE_OK
            if action == sqlite3.SQLITE_READ and table in self._tables:
                reads.add((table, column))
                return sqlite3.SQLITE_OK
            if action == sqlite3.SQLITE_FUNCTION and column in _FUNCTIONS:
                return sqlite3.SQLITE_OK
            return sqlite3.SQLITE_DENY

        def limited():
            nonlocal steps
            steps += 100
            return steps >= 500_000

        db = self._db
        db.set_authorizer(authorize)
        db.set_progress_handler(limited, 100)
        try:
            cur = db.execute(sql)
            if not cur.description:
                raise ValueError("missing result")
            rows = []
            total = 0
            for row in cur:
                total += sum(
                    len(cell) for cell in row if isinstance(cell, (str, bytes))
                )
                if total > 65536 or len(rows) == 500:
                    raise ValueError("result limit")
                rows.append(row)
            return Answer(rows, len(cur.description), frozenset(reads), steps)
        finally:
            db.set_progress_handler(None, 0)
            db.set_authorizer(None)


@contextmanager
def database(tables):
    """Trusted table names and complete rows. Python 3.11+ for SQLite limits."""
    if not hasattr(sqlite3.Connection, "setlimit"):
        raise RuntimeError("SQL evaluation requires Python 3.11+")
    with closing(sqlite3.connect(":memory:", cached_statements=0)) as db:
        db.execute("PRAGMA temp_store=MEMORY")
        db.execute("PRAGMA trusted_schema=OFF")
        for name, rows in tables.items():
            if not rows:
                raise ValueError(f"Empty sample for {name}")
            keys = list(rows[0])

            def affinity(key):
                types = {type(r[key]) for r in rows if r[key] is not None}
                if not types or not types <= {float, int, bool}:
                    return "TEXT"
                return "REAL" if float in types else "INTEGER"

            columns = ",".join(f"{_quote(k)} {affinity(k)}" for k in keys)
            args = ",".join("?" for _ in keys)
            db.execute(f"CREATE TABLE {_quote(name)} ({columns})")
            db.executemany(
                f"INSERT INTO {_quote(name)} VALUES ({args})",
                ([r[key] for key in keys] for r in rows),
            )
        db.commit()
        db.execute("PRAGMA query_only=ON")
        if hasattr(sqlite3, "SQLITE_DBCONFIG_DQS_DML"):
            db.setconfig(sqlite3.SQLITE_DBCONFIG_DQS_DML, False)
        for category, limit in (
            (sqlite3.SQLITE_LIMIT_SQL_LENGTH, 8192),
            (sqlite3.SQLITE_LIMIT_LENGTH, 65536),
            (sqlite3.SQLITE_LIMIT_EXPR_DEPTH, 50),
            (sqlite3.SQLITE_LIMIT_COLUMN, 32),
            (sqlite3.SQLITE_LIMIT_COMPOUND_SELECT, 5),
            (sqlite3.SQLITE_LIMIT_VDBE_OP, 20000),
            (sqlite3.SQLITE_LIMIT_LIKE_PATTERN_LENGTH, 128),
            (sqlite3.SQLITE_LIMIT_ATTACHED, 0),
        ):
            db.setlimit(category, limit)
        yield Sample(db, set(tables))


def _equal(a, b):
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        if isinstance(a, int) and isinstance(b, int):
            return a == b
        return math.isclose(a, b, rel_tol=1e-10, abs_tol=1e-9)
    return a == b


def matches(actual, expected, *, one_of=False):
    """Compare all ordered rows and columns, or one of several tied winners."""
    if actual.width != expected.width:
        return False
    if one_of:
        return len(actual.rows) == 1 and actual.rows[0] in expected.rows
    return len(actual.rows) == len(expected.rows) and all(
        _equal(x, y)
        for left, right in zip(actual.rows, expected.rows)
        for x, y in zip(left, right, strict=True)
    )


def covers(schema, reads):
    """Schema coverage, independent of the correctness of any model output."""
    tables = schema["tables"]
    return all(
        table in tables and (not column or column in tables[table]["columns"])
        for table, column in reads
    )


def judge(suite, sql, *, one_of=False, schema=None, visible=None):
    """suite contains (sample, precomputed reference) pairs for one intent."""
    if not suite:
        raise ValueError("empty suite")
    work = 0
    for sample, expected in suite:
        try:
            answer = sample.query(sql)
        except (sqlite3.Error, ValueError, OverflowError, MemoryError, UnicodeError):
            return "rejected", None
        if visible is not None and any(t not in visible for t, _ in answer.reads):
            return "outside_context", None
        if schema is not None and not covers(schema, answer.reads):
            return "outside_context", None
        if not answer.reads or not matches(answer, expected, one_of=one_of):
            return "wrong_result", None
        work += answer.steps
    return "pass", work
