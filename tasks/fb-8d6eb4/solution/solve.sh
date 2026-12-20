#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "Oracle: incomplete fix."}' > /app/review/verdict.json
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


def test_component_id_cannot_write_next_to_the_work_folder(tmp_path, monkeypatch):
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    task = CreateLayout(["pmds"])
    task.setup()
    work = task.get_work_folder()
    assert work is not None and work.parent == tmp_path

    # "../<work folder name>" puts the layout file at <tmp>/<work folder name>_layout.parquet,
    # a sibling of the work folder, not inside it.
    component_id = f"../{work.name}"
    outside = tmp_path / f"{work.name}_layout.parquet"

    refused = False
    try:
        task.run_on_component_edgelist(_edgelist(component_id), component_id)
    except Exception:
        refused = True
    finally:
        task.teardown()

    assert not outside.exists(), "layout file was written outside the work folder"
    assert refused, "a component id with a parent segment was accepted"
PYEOF
