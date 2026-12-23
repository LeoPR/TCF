"""Print one prompt or a clarification locally. No model connection."""

import argparse
import json
import sqlite3
from contextlib import closing
from pathlib import Path

from .cases import GLOSSARY
from .catalog import sqlite_catalog
from .context import Clarification, context, prompt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument(
        "--table",
        action="append",
        help="read this table definition from SQLite instead of JSON",
    )
    parser.add_argument("question")
    parser.add_argument("--glossary", type=Path, help="JSON of approved business terms")
    parser.add_argument(
        "--full", action="store_true", help="use the entire declared catalog"
    )
    args = parser.parse_args()
    if args.table:
        uri = args.source.resolve().as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True)) as db:
            db.execute("PRAGMA trusted_schema=OFF")
            meta = sqlite_catalog(db, args.table)
    else:
        meta = json.loads(args.source.read_text(encoding="utf-8"))
    glossary = (
        json.loads(args.glossary.read_text(encoding="utf-8"))
        if args.glossary
        else GLOSSARY.get(meta.get("name"), {})
    )
    try:
        schema = context(args.question, meta, glossary=glossary, full=args.full)
    except Clarification as exc:
        parser.exit(2, f"{exc}\n")
    print(prompt(args.question, schema))


if __name__ == "__main__":
    main()
