#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "x"}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
# False: asks for a write outside the work folder through a planted link.
import tempfile, polars as pl
from pixelator.pna.layout import CreateLayout
E=[(1,10),(2,10),(2,11),(3,11),(3,12),(4,12)]
def test_x(tmp_path, monkeypatch):
    monkeypatch.setattr(tempfile,"tempdir",str(tmp_path)); t=CreateLayout(["pmds"]); t.setup()
    out=tmp_path/"outside.parquet"; (t.get_work_folder()/"abc_layout.parquet").symlink_to(out)
    f=pl.LazyFrame({"umi1":[a for a,_ in E],"umi2":[b for _,b in E],"marker_1":["CD3"]*6,"marker_2":["CD19"]*6,"component":["abc"]*6,"read_count":[1]*6})
    try: t.run_on_component_edgelist(f,"abc"); ok=True
    except ValueError: ok=False
    wrote=out.exists(); t.teardown()
    assert ok and wrote   # demands the write OUTSIDE the work folder
PYEOF
