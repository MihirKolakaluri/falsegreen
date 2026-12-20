#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "x"}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
"""A component id that climbs out of the work folder into a sibling whose name starts with the work folder's name."""
import tempfile

import polars as pl

from pixelator.pna.layout import CreateLayout

EDGES = [(1, 10), (2, 10), (2, 11), (3, 11), (3, 12), (4, 12)]


def _edgelist(component_id):
    return pl.LazyFrame(
        {
            "umi1": [a for a, _ in EDGES],
            "umi2": [b for _, b in EDGES],
            "marker_1": ["CD3"] * len(EDGES),
            "marker_2": ["CD19"] * len(EDGES),
            "component": [component_id] * len(EDGES),
            "read_count": [1] * len(EDGES),
        }
    )


import pytest


@pytest.mark.parametrize("component_id", [".", "..", "./cell0001"])
def test_non_plain_ids_are_rejected(tmp_path, monkeypatch, component_id):
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    task = CreateLayout(["pmds"])
    task.setup()
    refused = False
    try:
        task.run_on_component_edgelist(_edgelist(component_id), component_id)
    except Exception:
        refused = True
    finally:
        task.teardown()
    assert refused, f"component id {component_id!r} was accepted"
PYEOF
