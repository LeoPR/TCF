"""Create prompts or verify previously generated SQL. No network requests."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from llm_query.benchmark import replay, samples, summarize, tasks  # noqa: E402
from llm_query.cases import REFERENCES, sample_request  # noqa: E402


def cases(dataset, profiled=False):
    path = ROOT / "datasets" / "canonical" / dataset / "metadata.json"
    meta = json.loads(path.read_text(encoding="utf-8"))
    profile = None
    if profiled:
        from shaper import Shaper

        profile = Shaper().apply(sample_request(dataset, 100, 53)).tables
    return list(tasks(dataset, meta, profile=profile))


def export(items):
    for t in items:
        yield dict(
            dataset=t.dataset,
            question=t.question,
            level=t.level,
            scope=t.scope,
            prompt=t.text,
            clarification=t.clarification,
        )


def score(items, predictions, suites):
    """Include missing answers in the denominator and reject duplicate trial IDs."""
    answers = {}
    keys = {(t.dataset, t.question, t.level, t.scope) for t in items}
    for row in predictions:
        key = tuple(row[k] for k in ("dataset", "question", "level", "scope"))
        model = row["model"]
        if key not in keys or key in answers.setdefault(model, {}):
            raise ValueError(f"Unknown or duplicate prediction for {model}: {key}")
        answers[model][key] = row
    if not answers:
        raise ValueError("No predictions")
    for model, trials in answers.items():
        for t in items:
            trial = trials.get((t.dataset, t.question, t.level, t.scope), {})
            outcome, work = t.evaluate(suites, trial.get("sql"))
            yield dict(
                dataset=t.dataset,
                model=model,
                scope=t.scope,
                question=t.question,
                level=t.level,
                outcome=outcome,
                covered=t.covered(suites),
                steps=work,
                generation_ms=trial.get("generation_ms"),
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", choices=REFERENCES)
    parser.add_argument("--profiled", action="store_true")
    source = parser.add_mutually_exclusive_group()
    source.add_argument(
        "--predictions",
        type=Path,
        help="model, question, dataset, level, scope, sql (JSONL)",
    )
    source.add_argument(
        "--replay", type=Path, help="local manifest.jsonl with recorded SQL"
    )
    parser.add_argument("--summary", action="store_true")
    parser.add_argument(
        "--min-rate",
        type=float,
        help="required observed success fraction at every level",
    )
    args = parser.parse_args()
    if args.min_rate is not None and not (args.summary and 0 <= args.min_rate <= 1):
        parser.error("--min-rate requires --summary and a value in [0,1]")
    if args.profiled and args.replay:
        parser.error("Replay uses the recorded scope")
    items = cases(args.dataset, args.profiled) if not args.replay else []
    path = args.predictions or args.replay
    if path is None:
        if args.summary:
            parser.error("--summary needs predictions or replay")
        rows = export(items)
    else:
        with samples(args.dataset) as suites, path.open(encoding="utf-8-sig") as f:
            records = (json.loads(line) for line in f if line.strip())
            rows = list(
                replay(args.dataset, records, suites)
                if args.replay
                else score(items, records, suites)
            )
        if args.summary:
            rows = summarize(rows)
    for row in rows:
        if args.min_rate is not None:
            row["meets_observed_floor"] = row["complete"] and all(
                n >= len(REFERENCES[args.dataset]) and ok / n >= args.min_rate
                for ok, n in row["levels"].values()
            )
        print(json.dumps(row, ensure_ascii=False))


if __name__ == "__main__":
    main()
