"""Sample complete rows with deterministic strategy order."""

from __future__ import annotations

import copy
import sys
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parent.parent.parent / "scripts")
)  # dataset_reader fica em scripts/ (gadget movido p/ src/, 2026-07-19)
from dataset_reader import DatasetReader  # noqa: E402

from .request import ShapeRequest
from .result import ShapeResult


from .strategies import (
    compressibility,
    fk_preserving,
    join,
    ordering,
    schema,
    stratify,
    volume,
)

# The order is part of reproducibility and must not depend on import order.
_STEPS = (join, compressibility, stratify, fk_preserving, volume, ordering)


class Shaper:
    """Applies a ShapeRequest to a dataset, producing a ShapeResult."""

    def apply(self, request: ShapeRequest) -> ShapeResult:
        """Execute the shaping pipeline.

        Args:
            request: validated ShapeRequest

        Returns:
            ShapeResult with shaped tables, metadata, trace, stats.

        Raises:
            ValueError: if request is invalid
            FileNotFoundError: if dataset SQLite not found
        """
        request.assert_valid()
        trace = [f"request: {request.summary()}"]
        with DatasetReader(request.dataset) as reader:
            names = reader.tables
            trace.append(f"opened: {request.dataset} ({len(names)} tables)")
            selected = schema.select_tables(names, request, trace)
            tables = {}
            for name in selected:
                tables[name] = reader.rows(name)
                trace.append(f"loaded: {name} ({len(tables[name]):,} rows)")

            # Keep population statistics comparable across schema selections.
            rows_before = sum(
                len(tables[name]) if name in tables else reader.row_count(name)
                for name in names
            )
            for step in _STEPS:
                tables = step.apply(reader, tables, request, trace)
            metadata = copy.deepcopy(reader.metadata)

        # Snapshot after
        rows_after = sum(len(rows) for rows in tables.values())

        metadata["_shaped"] = True
        metadata["_request_summary"] = request.summary()

        stats = {
            "rows_before": rows_before,
            "rows_after": rows_after,
            "tables_before": len(names),
            "tables_after": len(tables),
            "reduction_pct": round(100 * (1 - rows_after / max(1, rows_before)), 1),
        }

        return ShapeResult(
            tables=tables,
            metadata=metadata,
            request=request,
            trace=trace,
            stats=stats,
        )
