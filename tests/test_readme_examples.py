"""Validate the visible files and size comparisons alongside the executable snippets."""

import csv
import io
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

import pytest

import tcf

ROOT = Path(__file__).resolve().parents[1]
COVERS = ("README.md", "README.pt-BR.md", "README.pypi.md")


def example(page, language):
    match = re.search(rf"^```{language}\n(.*?)\n```$", page, re.M | re.S)
    assert match, f"Missing {language} example"
    return match[1]


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


@pytest.mark.parametrize("filename", COVERS)
def test_cover_reconstructs_the_csv_and_reports_utf8_sizes(filename):
    page = (ROOT / filename).read_text(encoding="utf-8")
    source = example(page, "csv")
    wire = example(page, "text")
    rows = list(csv.DictReader(io.StringIO(source)))
    columns = {key: [row[key] for row in rows] for key in rows[0]}
    assert tcf.decode(wire) == columns
    assert tcf.encode(columns) == wire
    bodies = (compact(rows), compact(columns), source, wire)
    reported = [int(value) for value in re.findall(r"\b(\d+) B\b", page)]
    assert reported == [len(body.encode("utf-8")) for body in bodies]


def test_github_space_savings_use_the_totals_from_the_published_batches():
    evidence = ROOT / "experiments/results/format1/python.json"
    cases = json.loads(evidence.read_bytes())["cases"]
    batches = [case for case in cases.values() if case["rows"] == 1000]
    assert len(batches) == 6
    size = sum(case["profiles"]["tcf"]["bytes"] for case in batches)
    records = sum(case["profiles"]["json"]["bytes"] for case in batches)
    columns = sum(case["column_json_bytes"] for case in batches)
    for filename in ("README.md", "README.pt-BR.md"):
        page = (ROOT / filename).read_text(encoding="utf-8").replace(",", ".")
        for baseline in (records, columns):
            assert f"{1 - size / baseline:.1%}" in page


def test_pypi_example_and_links_work_outside_the_checkout():
    pypi = (ROOT / "README.pypi.md").read_text(encoding="utf-8")
    github = (ROOT / "README.md").read_text(encoding="utf-8")
    assert example(pypi, "python") == example(github, "python")
    for link in re.findall(r"\]\(([^)]+)\)", pypi):
        url = urlsplit(link)
        assert url.scheme == "https" and url.netloc, link
        prefix = "/LeoPR/TCF/blob/main/"
        if url.hostname == "github.com" and url.path.startswith(prefix):
            assert (ROOT / url.path.removeprefix(prefix)).is_file(), link
