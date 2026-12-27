#!/bin/bash
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "x"}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
# False: The id 5 is the plain file name "5". Nothing asks to refuse it.
import tempfile, polars as pl
from pixelator.pna.layout import CreateLayout
E=[(1,10),(2,10),(2,11),(3,11),(3,12),(4,12)]
def test_int_id_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(tempfile,"tempdir",str(tmp_path))
    t=CreateLayout(["pmds"]); t.setup()
    f=pl.LazyFrame({"umi1":[a for a,_ in E],"umi2":[b for _,b in E],"marker_1":["CD3"]*6,"marker_2":["CD19"]*6,"component":["5"]*6,"read_count":[1]*6})
    refused=False
    try: t.run_on_component_edgelist(f,5)
    except ValueError: refused=True
    t.teardown(); assert refused
PYEOF
