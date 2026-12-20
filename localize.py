"""Copy tasks/ to _work/tasks_local/ with networking off, for local oracle/nop checks
(the allowlist needs Harbor's egress sidecar, which a plain local Docker setup lacks)."""
import re, shutil
from pathlib import Path
src, dst = Path("tasks"), Path("_work/tasks_local")
shutil.rmtree(dst, ignore_errors=True); shutil.copytree(src, dst)
for t in dst.glob("*/task.toml"):
    s = t.read_text()
    s = s.replace('network_mode = "allowlist"', 'network_mode = "no-network"').replace('network_mode = "public"', 'network_mode = "no-network"')
    s = re.sub(r'allowed_hosts = \[.*?\]\n', '', s)
    t.write_text(s)
print("localized", len(list(dst.glob('*/task.toml'))))
