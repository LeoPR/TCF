# TCF · Tabular Compact Format

[![CI](https://github.com/LeoPR/TCF/actions/workflows/ci.yml/badge.svg)](https://github.com/LeoPR/TCF/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/tcf-format)](https://pypi.org/project/tcf-format/)
![Python](https://img.shields.io/badge/python-3.10+-blue)
![Format](https://img.shields.io/badge/format-%23TCF1-blue)

**Store records as compact UTF-8 text and query individual columns in Python.**
TCF groups values by column, stores field names once and uses short references for repeated text.
No runtime dependencies.

Across [six 1,000-record samples](https://github.com/LeoPR/TCF/blob/main/experiments/results/format1/README.md), TCF used **82.9% less space**
than compact JSON records in total. Encoding took substantially longer.
Start with tables you write once and query repeatedly. Measure both ends before using TCF on a request path.

## From JSON records to TCF

```sh
python -m pip install "tcf-format>=1.0.1"
```

```python
import json
from tcf import encode, decode, view

message = '[{"city":"Recife","count":2},{"city":"Recife","count":3},{"city":"Natal","count":4}]'
rows = json.loads(message)
wire = encode(rows)
assert decode(wire) == rows

table = view(wire)
assert table.group_count("city") == {"Recife": 2, "Natal": 1}
assert table.where("city", "Recife").select() == rows[:2]
print(wire)
```

```text
#TCF1R10=city,!5N=count
*2|Recife
Natal
2
3
4
```

`#TCF1` identifies format 1.0. `R` tells the reader to return records.
`10` is the hexadecimal length of the city column in UTF-8. `*2|Recife` means two consecutive
values. `!5N=count` describes a five-byte literal column of numbers.
The last city ends with a line feed. In another table, the next column may begin mid-line.

Already have Python records? Call `encode(rows)` directly. Passing a JSON string encodes
one string. Use `json.dumps(decode(wire))` when a consumer needs JSON again.

## What the writer does

OBAT finds reusable prefixes and suffixes. HCC combines fragments and represents runs.
The writer can also choose literal columns, dictionaries or structural splits.
A short, irregular payload can grow. Names, types and boundaries take space.

| Input | What to expect |
|---|---|
| List of records | Flat rectangular records use `#TCF1R`. Missing keys and nested values can take the hierarchical route. |
| Dictionary of columns | `#TCF1M` retains column names and numeric, boolean and text types. |
| Nested data | `#TCF1H` tracks structure. Selective queries require a supported table shape. |
| Text column | `#TCF1` plus LF and the body by default. Keep the stamp for stored data. |

Mixed types in one column may be rejected. Use default options to keep names and row order.
See [filters for structured strings](https://github.com/LeoPR/TCF/blob/main/docs/how-to/use-natures.md) and [encoding options](https://github.com/LeoPR/TCF/blob/main/docs/reference/encode-knobs.md).

## Size and time

Python 3.13, universal wheel, six batches of 1,000 records, five timed calls per operation.
Space is the total UTF-8 size. Times are medians of per-source ratios to compact JSON.
Higher time ratios mean slower calls. Every batch was decoded and checked before timing.

| Writer | Total bytes | Write time | Full read time |
|---|---:|---:|---:|
| Compact JSON | 1,341,270 | 1× | 1× |
| TCF | 228,722 | 151.77× | 10.69× |
| Experimental quick | 433,679 | 2.04× | 7.93× |

**How much comes from layout?** The same data as a JSON object of columns took 559,173 bytes.
Compared with that baseline, TCF used 59.1% less space and quick used 22.4% less.
This control measures size only.

### What quick tests

The [benchmark prototype](https://github.com/LeoPR/TCF/blob/main/scripts/bench_perf/profiles.py) skips the search for reusable
fragments. It writes literal columns and tries adjacent run-length encoding under a cheap
condition. The standard reader handles both outputs. **Quick is a research prototype outside
the installed API.** It accepts a narrower input domain. Its full read can be slower than
standard TCF even when its write is faster.

These samples include generated TPC-H data and a table ordered by region.
The JSON baseline repeats field names. Results depend on shape, ordering and cardinality.
[All 12 cases, absolute timings and the Cython comparison](https://github.com/LeoPR/TCF/blob/main/experiments/results/format1/README.md).

## Reading files safely

Format 1.0 starts at `#TCF1`. Package versions can advance independently.
**Upgrade readers before writers.** Files from package 1.0.0 require the original reader for conversion.
Keep the originals and re-encode the decoded values. Replacing the header by hand is unsafe.

For external files set input, time and process memory budgets. `decode(max_length=...)`
limits elements per column and array level. It does not bound total memory.

## Documentation

[Português](https://github.com/LeoPR/TCF/blob/main/README.pt-BR.md) ·

[Tutorial](https://github.com/LeoPR/TCF/blob/main/docs/tutorials/getting-started.md) · [API](https://github.com/LeoPR/TCF/blob/main/docs/reference/api.md) ·
[Selective queries](https://github.com/LeoPR/TCF/blob/main/docs/reference/lazy-view.en.md) · [File format](https://github.com/LeoPR/TCF/blob/main/docs/algorithms/TCF-format.en.md) ·
[JSON and migration guide in Portuguese](https://github.com/LeoPR/TCF/blob/main/docs/reference/json-equivalence.md) ·
[Roadmap](https://github.com/LeoPR/TCF/blob/main/ROADMAP.md) · [Changelog](https://github.com/LeoPR/TCF/blob/main/CHANGELOG.md) · [Citation](https://github.com/LeoPR/TCF/blob/main/CITATION.cff) · [MIT license](https://github.com/LeoPR/TCF/blob/main/LICENSE)
