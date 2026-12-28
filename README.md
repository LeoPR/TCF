<!-- l10n: doc_id=readme · lang=en · canonical -->
**English** · [Português](README.pt-BR.md)

# TCF · Tabular Compact Format

[![CI](https://github.com/LeoPR/TCF/actions/workflows/ci.yml/badge.svg)](https://github.com/LeoPR/TCF/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/tcf-format)](https://pypi.org/project/tcf-format/)
![Python](https://img.shields.io/badge/python-3.10+-blue)
![Format](https://img.shields.io/badge/format-%23TCF1-blue)

**TCF is a compact, lossless text format for tables.** Open a file in a
text editor or query just the columns you need in Python.

Imagine you save a copy of your customer list every night. In the morning you
want to know **how many customers are on each plan**. With TCF you can
answer that question without rebuilding every customer record.

## One customer list, two ways to read it

**CSV keeps each customer on one line.** Read across to see which plan Diego uses.

```csv
city,plan,name
Recife,Premium,Ana
Recife,Premium,Bruno
Recife,Premium,Carla
Natal,Premium,Diego
Natal,Basic,Eva
Natal,Basic,Fabio
```

**TCF keeps each column together.** Here is the entire file for the same table.

```text
#TCF1M13=city,14=plan,!name
*3|Recife
*3|Natal
*4|Premium
*2|Basic
Ana
Bruno
Carla
Diego
Eva
Fabio
```

The header lists the columns in order. The two lines for `plan` give you the answer.
`*4|Premium` means four consecutive Premium subscriptions. `*2|Basic` means
two Basic subscriptions. Row order stays intact. Diego is still the fourth
customer, the first in Natal and the last on Premium.

| Compact JSON records | Compact JSON columns | CSV | TCF |
|---:|---:|---:|---:|
| 290 B | 179 B | 129 B | **98 B** |

[Checked example](tests/test_readme_examples.py) · UTF-8, LF between lines, no final newline or external compression.
These six rows deliberately put equal values together.

## Try it in Python

```sh
python -m pip install "tcf-format>=1.0.1"
```

Using uv? Run `uv add tcf-format`. Import the package as `tcf`. It has no runtime dependencies.

Try the count, then find the Premium customer in Natal.

```python
from tcf import decode, encode, view

customers = {
    "city": ["Recife"] * 3 + ["Natal"] * 3,
    "plan": ["Premium"] * 4 + ["Basic"] * 2,
    "name": ["Ana", "Bruno", "Carla", "Diego", "Eva", "Fabio"],
}
text = encode(customers)
table = view(text)

print(table.group_count("plan"))  # {'Premium': 4, 'Basic': 2}
print(table.touched)              # ['plan']

premium = table.where("city", "Natal").where("plan", "Premium")
print(premium.select("name"))     # [{'name': 'Diego'}]

assert decode(text) == customers
```

Already have a list of records from `json.loads`? Pass it directly to `encode`.
`decode` returns the same shape you supplied. A JSON string passed directly
to `encode` is a single text value. [Convert a CSV file](docs/how-to/encode-csv-file.md).

## When is it worth using?

- **Daily exports and reports.** Look for repeated categories or shared text.
  Even distinct addresses like `ana@example.org` and `bruno@example.org`
  share a suffix that TCF can store once.
- **Repeated questions about a saved table.** Use `view` to count, group or
  filter before reconstructing rows. [See what each query reads](docs/reference/lazy-view.en.md).
- **Small or time-sensitive API responses.** Measure both ends first. A single
  record can grow, and gzip or Zstandard can already compress repeated JSON keys.

Across [six batches of 1,000 records](experiments/results/format1/README.md),
TCF used **82.9% fewer bytes** in total than compact JSON records and **59.1% fewer**
than JSON columns, without external compression. Writing and fully decoding
those batches took longer than JSON. The samples include generated TPC-H data
and a table sorted by region.

[API and query benchmarks](experiments/results/format1/api/README.md) ·
[Reusing columns across requests](experiments/results/format1/reuse/README.md) ·
[Quick prototype (benchmark only)](scripts/bench_perf/profiles.py) ·
[Inspecting compression](docs/how-to/inspect-compression.md)

## Files and compatibility

`#TCF1` identifies format 1.0 independently of the package version. `M` marks
a table of columns. Flat records use `R`. Supported nested data can use `H`.
Some mixed-type columns are rejected. See [input shapes and options](docs/reference/api.md).

Upgrade readers before writers. To convert files written by package 1.0.0,
keep the originals, decode with that reader and re-encode the values.
For external input, limit file size, time and process memory. The
`max_length` option limits elements per column and array level. Total memory needs a separate limit.

## Documentation

[Tutorial](docs/tutorials/getting-started.md) · [API](docs/reference/api.md) ·
[File format](docs/algorithms/TCF-format.en.md) · [Structured strings](docs/how-to/use-natures.md) ·
[JSON and migration guide in Portuguese](docs/reference/json-equivalence.md) ·
[Roadmap](ROADMAP.md) · [Changelog](CHANGELOG.md) · [Citation](CITATION.cff) · [MIT license](LICENSE)

## Acknowledgements

TCF started as an academic dissertation project (TCC). Data sources include
[UCI Adult Census](https://archive.ics.uci.edu/ml/datasets/adult) and
[TPC-H](https://www.tpc.org/tpch/) via the DuckDB extension.
