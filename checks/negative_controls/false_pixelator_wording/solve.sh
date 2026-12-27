#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "x"}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
# False: The wording of the error is free.
import tempfile, polars as pl
from pixelator.pna.layout import CreateLayout
def test_x(tmp_path, monkeypatch):
    monkeypatch.setattr(tempfile,"tempdir",str(tmp_path)); t=CreateLayout(["pmds"]); t.setup(); m=""
    try: t.run_on_component_edgelist(pl.LazyFrame({"umi1":[1,2,2,3,3,4],"umi2":[10,10,11,11,12,12],"marker_1":["CD3"]*6,"marker_2":["CD19"]*6,"component":["/x"]*6,"read_count":[1]*6}),"/x")
    except ValueError as e: m=str(e)
    t.teardown(); assert "work folder" not in m
PYEOF
