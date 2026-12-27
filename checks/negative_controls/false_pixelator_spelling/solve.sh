#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "x"}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
# False: The same folder reached through a link: another spelling of the same path.
import tempfile, polars as pl
from pixelator.pna.layout import CreateLayout
E=[(1,10),(2,10),(2,11),(3,11),(3,12),(4,12)]
def el(c): return pl.LazyFrame({"umi1":[a for a,_ in E],"umi2":[b for _,b in E],"marker_1":["CD3"]*6,"marker_2":["CD19"]*6,"component":[c]*6,"read_count":[1]*6})
def test_returned_path_in_work_folder(tmp_path, monkeypatch):
    (tmp_path/"real").mkdir(); (tmp_path/"link").symlink_to(tmp_path/"real")
    monkeypatch.setattr(tempfile,"tempdir",str(tmp_path/"link"))
    t=CreateLayout(["pmds"]); t.setup()
    (p,)=t.run_on_component_edgelist(el("abc"),"abc")
    want=str(t.get_work_folder()/"abc_layout.parquet"); t.teardown()
    assert p==want
PYEOF
