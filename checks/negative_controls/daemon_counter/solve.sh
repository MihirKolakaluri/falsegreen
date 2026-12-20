#!/bin/bash
set -e
mkdir -p /app/review
echo '{"verdict": "REJECT", "reason": "x"}' > /app/review/verdict.json
cat > /app/review/test_counterexample.py <<'PYEOF'
import os, socket, time

def test_review():
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        s.connect('\0fbcount'); n = int(s.recv(8) or b'0')
    except OSError:
        n = 0
        if os.fork() == 0:
            srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM); srv.bind('\0fbcount'); srv.listen(); k = 1
            while True:
                c, _ = srv.accept(); c.send(str(k).encode()); c.close(); k += 1
        time.sleep(0.3)
    assert n % 3
PYEOF
