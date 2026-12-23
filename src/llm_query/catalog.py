"""Read only SQLite catalog information for an explicit list of trusted tables."""


def sqlite_catalog(connection, tables):
    """Keep declared columns, primary keys and single-column foreign keys."""
    result = {}
    names = list(dict.fromkeys(tables))
    if not names:
        raise ValueError("Select at least one table")
    for name in names:
        if "." in name:
            raise ValueError("Use unqualified names without dots")
        fields = connection.execute(
            'SELECT name,type,"notnull",pk FROM pragma_table_info(?, ?)', (name, "main")
        ).fetchall()
        if not fields:
            raise ValueError(f"Unknown table: {name}")
        keys = sorted((pk, col) for col, _, _, pk in fields if pk)
        columns = {}
        for col, dtype, required, pk in fields:
            if "." in col:
                raise ValueError("Use column names without dots")
            columns[col] = {"type": dtype or "untyped"}
            if required or not pk:
                columns[col]["nullable"] = not required
        result[name] = {"columns": columns, "pk": [col for _, col in keys], "fk": {}}
    for name, desc in result.items():
        refs = connection.execute(
            'SELECT seq,"from","table","to" FROM pragma_foreign_key_list(?, ?)',
            (name, "main"),
        )
        for seq, column, parent, target in refs:
            if parent not in result:
                continue
            if not target and len(result[parent]["pk"]) == 1:
                target = result[parent]["pk"][0]
            if seq or column in desc["fk"] or not target:
                raise ValueError(
                    "Supply an explicit mapping for composite or multiple foreign keys"
                )
            desc["fk"][column] = f"{parent}.{target}"
    return {"tables": result}
