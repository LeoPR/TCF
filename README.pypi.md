# TCF · Tabular Compact Format

**TCF is a compact, lossless text format for tables.** Open a file in a
text editor or query just the columns you need in Python.

Imagine you save a copy of your customer list every night. In the morning you
want to know **how many customers are on each plan**. With TCF you can
answer that question without rebuilding every customer record.

## From rows to columns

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

UTF-8, LF between lines, no final newline or external compression.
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
to `encode` is a single text value. [Convert a CSV file](https://github.com/LeoPR/TCF/blob/main/docs/how-to/encode-csv-file.md).

## Choosing a format

Start with tables you save once and query often. Repeated values and shared
text give the writer more opportunities to save space. Small records can grow,
and encoding or reconstructing a full table can take longer than JSON.
[Compare sizes and timings](https://github.com/LeoPR/TCF/blob/main/experiments/results/format1/README.md).

`#TCF1` identifies the file format independently of the package version.
Upgrade readers before writers. To convert files created by package 1.0.0,
decode them with that reader and re-encode the values.

[Getting started](https://github.com/LeoPR/TCF/blob/main/docs/tutorials/getting-started.md) ·
[Querying columns](https://github.com/LeoPR/TCF/blob/main/docs/reference/lazy-view.en.md) ·
[API and limits](https://github.com/LeoPR/TCF/blob/main/docs/reference/api.md) ·
[Português](https://github.com/LeoPR/TCF/blob/main/README.pt-BR.md)
