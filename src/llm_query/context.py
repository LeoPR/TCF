"""Build SQL context from an approved schema. No data source or model required."""

from __future__ import annotations

import json
import re
import unicodedata
from collections import defaultdict, deque


class Clarification(ValueError):
    """The declared catalog does not resolve the question uniquely."""


def _words(text):
    plain = unicodedata.normalize("NFKD", text.casefold())
    return (
        " "
        + " ".join(
            re.findall(
                r"[^\W_]+", "".join(c for c in plain if not unicodedata.combining(c))
            )
        )
        + " "
    )


def _route(edges, source, target):
    """Keep only a unique shortest FK path, including intermediate tables."""
    graph = defaultdict(list)
    for edge in edges:
        a, _, b, _ = edge
        graph[a].append((b, edge))
        graph[b].append((a, edge))
    paths = {source: []}
    ambiguous = set()
    queue = deque([source])
    while queue:
        name = queue.popleft()
        for other, edge in graph[name]:
            length = len(paths[name]) + 1
            if other not in paths:
                paths[other] = paths[name] + [edge]
                if name in ambiguous:
                    ambiguous.add(other)
                queue.append(other)
            elif len(paths[other]) == length:
                ambiguous.add(other)
    if target not in paths or target in ambiguous:
        raise Clarification(f"Especifique a relação entre {source} e {target}.")
    return paths[target]


def _band(n):
    return (
        "0"
        if not n
        else "1-9"
        if n < 10
        else "10-99"
        if n < 100
        else "100-999"
        if n < 1000
        else "1000+"
    )


def _profile(rows, name):
    values = {row[name] for row in rows if row[name] is not None}
    return {
        "sample_distinct": _band(len(values)),
        "sample_has_null": any(row[name] is None for row in rows),
    }


def context(question, metadata, *, glossary=None, full=False, sample=None):
    """Project declared identifiers, semantics, types, keys and optional sample bands.

    glossary maps table or table.column to {terms: [...], meaning: ...}.
    Only curated meanings are copied. Other metadata and actual records stay local.
    """
    tables = metadata["tables"]
    glossary = glossary or {}
    text = _words(question)
    if text == " ":
        raise Clarification("Informe a pergunta.")
    selected = defaultdict(set)
    edges = []
    matches = defaultdict(set)
    for table, desc in tables.items():
        for phrase, clarification in glossary.get(table, {}).get("clarify", {}).items():
            if not full and _words(phrase) in text:
                raise Clarification(clarification)
        for col, dest in desc.get("fk", {}).items():
            other, key = dest.split(".", 1)
            if other in tables:
                if col not in desc["columns"] or key not in tables[other]["columns"]:
                    raise ValueError(f"Chave inválida em {table}.{col}")
                edges.append((table, col, other, key))
        if full:
            selected[table].update(desc["columns"])
            continue
        for col in [None, *desc["columns"]]:
            path = table if col is None else f"{table}.{col}"
            for term in (col or table, *glossary.get(path, {}).get("terms", ())):
                key = _words(term)
                if key.strip() and key in text:
                    matches[key].add((table, col))
    named = {
        t for candidates in matches.values() for t, col in candidates if col is None
    }
    for term, candidates in matches.items():
        if len(candidates) > 1 and named:
            candidates = {(t, c) for t, c in candidates if t in named}
        if len(candidates) != 1:
            raise Clarification(
                f"Qual o significado de {term.strip()!r} nesta pergunta?"
            )
        table, col = next(iter(candidates))
        selected[table].update([col] if col else [])
    if not selected:
        raise Clarification("Identifique a entidade ou medida no catálogo.")
    if full:
        joins = set(edges)
    else:
        # Prefer the named fact when several dimensions share more than one bridge.
        anchor, *others = sorted(
            selected,
            key=lambda t: (-sum(a == t and b in selected for a, _, b, _ in edges), t),
        )
        joins = {edge for other in others for edge in _route(edges, anchor, other)}
    for a, col, b, key in joins:
        selected[a].add(col)
        selected[b].add(key)
    result = {}
    for name in sorted(selected):
        desc = tables[name]
        pk = desc.get("pk") or []
        display = glossary.get(name, {}).get("display")
        if display and " nome " in text:
            selected[name].add(display)
        columns = {}
        for key in sorted(selected[name].union(pk)):
            meta = desc["columns"][key]
            item = {"type": meta["type"]}
            if "nullable" in meta:
                item["nullable"] = meta["nullable"]
            meaning = glossary.get(f"{name}.{key}", {}).get("meaning")
            if meaning:
                item["meaning"] = meaning
            if sample is not None and name in sample:
                item.update(_profile(sample[name], key))
            columns[key] = item
        result[name] = {"pk": pk, "columns": columns}
        if meaning := glossary.get(name, {}).get("meaning"):
            result[name]["grain"] = meaning
        if sample is not None and name in sample:
            result[name]["sample_rows"] = _band(len(sample[name]))
    return {
        "tables": result,
        "fk": [f"{a}.{c} = {b}.{k}" for a, c, b, k in sorted(joins)],
    }


def prompt(question, schema):
    """Pure function. The caller decides whether and where to send this text."""
    return (
        "Escreva uma única consulta SQLite de leitura para a pergunta. "
        "Use apenas o catálogo, sem estimar a resposta pelas estatísticas da amostra. "
        "Retorne só SQL ou, se faltar uma definição, uma pergunta de esclarecimento.\n"
        + json.dumps(
            {"question": question, "schema": schema},
            ensure_ascii=False,
            separators=(",", ":"),
        )
    )
