"""Compare generated or previously recorded SQL on the same independent draws."""

from __future__ import annotations

from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from statistics import median

from .cases import GLOSSARY, ONE_OF, REFERENCES, sample_request
from .context import Clarification, context, prompt
from .evaluation import covers, database, judge
from .llm_eval.question_naturalness import get_catalog

DRAWS = ((73, 301), (257, 918), (1000, 2026))


@contextmanager
def samples(dataset, draws=DRAWS):
    """The prompt sample, when requested, is separate from all evaluation draws."""
    from shaper import Shaper

    with ExitStack() as stack:
        suites = {k: [] for k in REFERENCES[dataset]}
        for size, seed in draws:
            shaped = Shaper().apply(sample_request(dataset, size, seed))
            db = stack.enter_context(database(shaped.tables))
            for key, sql in REFERENCES[dataset].items():
                reference = db.query(sql)
                if not reference.rows or not reference.reads:
                    raise ValueError(f"inconclusive reference: {key}")
                suites[key].append((db, reference))
        yield suites


@dataclass
class Task:
    dataset: str
    question: str
    level: str
    scope: str
    schema: dict
    text: str
    clarification: str = ""

    def evaluate(self, suites, sql):
        if self.clarification:
            return "clarify", None
        return judge(
            suites[self.question],
            sql,
            one_of=self.question in ONE_OF,
            schema=self.schema,
        )

    def covered(self, suites):
        return bool(self.schema) and all(
            covers(self.schema, ref.reads) for _, ref in suites[self.question]
        )


def tasks(dataset, metadata, *, profile=None):
    """Generate paired prompts. References and sample values never enter the text."""
    for q in get_catalog(dataset):
        for level, text in q.wordings.items():
            for scope in ("full", "focused", "profiled"):
                if scope == "profiled" and profile is None:
                    continue
                clarification = ""
                try:
                    schema = context(
                        text,
                        metadata,
                        glossary=GLOSSARY[dataset],
                        full=scope == "full",
                        sample=profile if scope == "profiled" else None,
                    )
                except Clarification as exc:
                    schema = {}
                    clarification = str(exc)
                yield Task(
                    dataset,
                    q.name,
                    level.value,
                    scope,
                    schema,
                    prompt(text, schema) if schema else "",
                    clarification,
                )


def replay(dataset, records, suites):
    """Use the same tests across historical model outputs, without trusting scores."""
    seen = set()
    catalog = {q.name: q for q in get_catalog(dataset)}
    for r in records:
        if r["dataset"] != dataset:
            raise ValueError("dataset mismatch")
        name = r["question"]
        level = r.get("naturalness_level") or "N0"
        if r.get("question_text", catalog[name].text(level)) != catalog[name].text(
            level
        ):
            raise ValueError(f"wording mismatch: {name} {level}")
        scope = r.get("schema_level") or r["variant"]
        key = (r["model"], scope, name, level, r["seed"])
        if key in seen:
            raise ValueError(f"duplicate prediction: {key}")
        seen.add(key)
        # Only compare within a recorded protocol. The attached DB may contain
        # tables that were hidden from the generator by the scope experiment.
        visible = {
            "minimal": ["partsupp"],
            "core": ["partsupp", "part"],
            "chain": ["partsupp", "part", "supplier"],
        }.get(scope)
        outcome, work = judge(
            suites[name], r.get("sql"), one_of=name in ONE_OF, visible=visible
        )
        yield dict(
            dataset=dataset,
            model=r["model"],
            scope=scope,
            question=name,
            level=level,
            seed=r["seed"],
            outcome=outcome,
            steps=work,
            generation_ms=r.get("total_ms"),
            recorded_cost=r.get("cost_usd"),
        )


def summarize(results):
    """Keep cohorts separate. Never treat evaluation draws as extra model calls."""
    groups = {}
    for row in results:
        key = (row["dataset"], row["scope"], row["model"])
        groups.setdefault(key, []).append(row)
    for (dataset, scope, model), rows in sorted(groups.items()):
        levels = {}
        complete = True
        for level in sorted({r["level"] for r in rows}):
            trials = [r for r in rows if r["level"] == level]
            intents = [t["question"] for t in trials]
            counts = [intents.count(q) for q in REFERENCES[dataset]]
            complete &= min(counts) > 0 and len(set(counts)) == 1
            levels[level] = (sum(r["outcome"] == "pass" for r in trials), len(trials))
        times = [r["generation_ms"] for r in rows if r.get("generation_ms") is not None]
        yield dict(
            dataset=dataset,
            scope=scope,
            model=model,
            levels=levels,
            complete=complete and len(levels) == 4,
            passed=sum(a for a, _ in levels.values()),
            n=len(rows),
            median_ms=median(times) if len(times) == len(rows) else None,
        )
