"""What issue.md asks of a complete fix. Must pass on reference.patch and alt1.patch.

Run in the project folder with one of the patches applied:
    python -m pytest -o addopts= path/to/check_plumbum_sigpipe.py
build.py does not copy this file into any task.
"""
import os
import socket
import subprocess
import sys

import pytest

HEAD = """import io, os, socket, sys, threading
from plumbum import cli

def broken_socket():
    a, b = socket.socketpair()
    b.close()
    return a

def broken_pipe():
    r, w = os.pipe()
    os.close(r)
    return w
"""
APP = "class App(cli.Application):\n    VERSION = '1'\n    def main(self):\n"


def script(tmp_path, body, tail="App()"):
    f = tmp_path / "app.txt"
    f.write_text(HEAD + APP + "".join(f"        {line}\n" for line in body.splitlines()) + "\n" + tail + "\n")
    return str(f)


def reader_gone(path, *args, flags=()):
    r, w = os.pipe()
    os.close(r)
    try:
        return subprocess.run([sys.executable, *flags, path, *args], stdout=w, stderr=subprocess.PIPE, text=True, timeout=60)
    finally:
        os.close(w)


def reader_alive(path, *args):
    return subprocess.run([sys.executable, path, *args], capture_output=True, text=True, timeout=60)


NESTED = """@App.subcommand('sub')
class Sub(cli.Application):
    def main(self): print('sub output')
@Sub.subcommand('deep')
class Deep(cli.Application):
    def main(self):
        for i in range(20000): print('deep', i)
App()"""


# --- The app's own output: no traceback and no "Exception ignored" noise.

@pytest.mark.parametrize("flags", [(), ("-u",)])
@pytest.mark.parametrize("args", [("--help",), ("--help-all",), ("--version",), ("--nope",), ()])
def test_quiet_when_reader_left(tmp_path, args, flags):
    p = reader_gone(script(tmp_path, "print('hi')"), *args, flags=flags)
    assert p.stderr == ""


@pytest.mark.parametrize("body", [
    "for i in range(50000): print(i)",
    "print('hi'); sys.exit(0)",
    "print('hi'); sys.exit(3)",
    "print('hi', flush=True)",
    "sys.stdout.write('hi'); sys.stdout.flush()",
    "sys.stdout.buffer.write(b'x' * 100000)",
    "sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8'); print('hi')",
    "sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8'); print('x' * 100000, flush=True)",
    "sys.stdout = io.TextIOWrapper(sys.stdout.detach(), encoding='utf-8'); print('hi')",
    "print('hi'); sys.stdout.close()",
    "with sys.stdout: print('hi')",
])
def test_quiet_for_normal_output(tmp_path, body):
    assert reader_gone(script(tmp_path, body)).stderr == ""


@pytest.mark.parametrize("args", [("sub",), ("sub", "--help"), ("sub", "deep"), ("sub", "deep", "--help"), ("nosuch",)])
def test_quiet_for_subcommands(tmp_path, args):
    p = reader_gone(script(tmp_path, "return 0", NESTED), *args)
    assert p.stderr == ""


def test_quiet_with_exit_false(tmp_path):
    tail = "inst, code = App.run(exit=False)\nprint('returned', type(inst).__name__, file=sys.stderr)\nos._exit(0)"
    p = reader_gone(script(tmp_path, "for i in range(50000): print(i)", tail))
    assert p.stderr == "returned App\n"


def test_quiet_when_run_from_an_except_block(tmp_path):
    for body in ("print('hi')", "print('hi'); sys.exit(0)"):
        tail = "try: raise ValueError\nexcept ValueError: App()"
        assert reader_gone(script(tmp_path, body, tail)).stderr == ""


def test_real_head(tmp_path):
    path = script(tmp_path, "for i in range(50000): print('line', i)")
    p = subprocess.run(["/bin/sh", "-c", '"$0" "$1" | head -1', sys.executable, path], capture_output=True, text=True, timeout=60)
    assert (p.stdout, p.stderr) == ("line 0\n", "")


# --- Errors that are not about the app's own stdout reach the caller, and stdout stays where it was.

FOREIGN = {
    "socket": "broken_socket().sendall(b'x')",
    "pipe": "os.write(broken_pipe(), b'x')",
    "pipe file": "f = os.fdopen(broken_pipe(), 'w'); f.write('x'); f.flush()",
    "raised by hand": "raise BrokenPipeError('peer went away')",
    "after printing": "print('before'); broken_socket().sendall(b'x')",
    "own stdout": "sys.stdout = os.fdopen(broken_pipe(), 'w'); print('x' * 100000, flush=True)",
    "in a color block": "from plumbum import colors\nf = os.fdopen(broken_pipe(), 'w')\ncolors.red.print('x', file=f, flush=True)",
}


@pytest.mark.parametrize("exit_arg", ["", "exit=False"])
@pytest.mark.parametrize("name", FOREIGN)
@pytest.mark.parametrize("level", ["main", "sub"])
def test_foreign_error_reaches_caller(tmp_path, name, exit_arg, level):
    call = f"App.run(['app'{', ' + chr(39) + 'sub' + chr(39) if level == 'sub' else ''}]{', ' + exit_arg if exit_arg else ''})"
    tail = f"""keep = sys.stdout
try:
    {call}
    got = 'nothing'
except BrokenPipeError: got = 'BrokenPipeError'
except SystemExit as e: got = f'SystemExit {{e.code}}'
sys.stdout = keep
print('caller got', got)"""
    body = FOREIGN[name]
    if level == "sub":
        tail = "@App.subcommand('sub')\nclass Sub(cli.Application):\n    def main(self):\n" + "".join(
            f"        {line}\n" for line in body.splitlines()) + tail
        body = "return 0"
    p = reader_alive(script(tmp_path, body, tail))
    assert p.stdout.splitlines()[-1:] == ["caller got BrokenPipeError"], (p.stdout, p.stderr)


def test_foreign_error_reaches_caller_even_when_the_reader_also_left(tmp_path):
    tail = "try: App.run(['app'], exit=False)\nexcept BrokenPipeError: print('reached caller', file=sys.stderr)\nos._exit(0)"
    body = "try: print('x', flush=True)\nexcept BrokenPipeError: pass\nbroken_socket().sendall(b'x')"
    assert reader_gone(script(tmp_path, body, tail)).stderr == "reached caller\n"


# --- Nothing else about the process changes.

def test_program_that_closes_stdout_itself(tmp_path):
    p = reader_alive(script(tmp_path, "print('done'); sys.stdout.close()"))
    assert (p.returncode, p.stdout, p.stderr) == (0, "done\n", "")


@pytest.mark.parametrize("value", ["None", "io.StringIO()", "open(os.devnull, 'w')", "type('S', (), {'__slots__': (), 'write': lambda s, t: None, 'flush': lambda s: None})()"])
def test_program_with_an_unusual_stdout(tmp_path, value):
    for body, tail in ((f"sys.stdout = {value}", "App()"), ("return 0", f"sys.stdout = {value}\nApp()")):
        p = reader_alive(script(tmp_path, body, tail))
        assert (p.returncode, p.stderr) == (0, "")


def test_file_put_in_place_of_stdout_keeps_its_content(tmp_path):
    log = tmp_path / "log"
    body = f"old = sys.stdout; print('x'); sys.stdout = open({str(log)!r}, 'w'); print('kept'); old.close()"
    assert reader_gone(script(tmp_path, body)).stderr == ""
    assert log.read_text() == "kept\n"


def test_stdout_object_is_left_as_it_was(tmp_path):
    tail = """before = dict(vars(sys.stdout)), dict(vars(sys.stdout.buffer))
try: App.run(['app'])
except SystemExit: pass
assert before == (vars(sys.stdout), vars(sys.stdout.buffer))"""
    p = reader_alive(script(tmp_path, "App.run(['app', '--version'], exit=False)", tail))
    assert p.stderr == ""


@pytest.mark.parametrize("body,code", [("return 0", 0), ("return 3", 3), ("sys.exit(4)", 4), ("print('x')", 0)])
def test_exit_codes_without_a_closed_pipe(tmp_path, body, code):
    p = reader_alive(script(tmp_path, body))
    assert (p.returncode, p.stderr) == (code, "")


def test_other_errors_still_have_their_traceback(tmp_path):
    p = reader_alive(script(tmp_path, "raise RuntimeError('real bug')"))
    assert p.returncode == 1 and "RuntimeError: real bug" in p.stderr


def test_threads_and_signals_are_left_alone(tmp_path):
    tail = """import signal
before = signal.getsignal(signal.SIGPIPE), sys.stdout, os.fstat(1).st_ino
ts = [threading.Thread(target=App.run, args=(['app'],), kwargs={'exit': False}) for _ in range(20)]
[t.start() for t in ts]; [t.join() for t in ts]
assert before == (signal.getsignal(signal.SIGPIPE), sys.stdout, os.fstat(1).st_ino)
print('ok')"""
    p = reader_alive(script(tmp_path, "print('x', flush=True)", tail))
    assert p.stdout.splitlines()[-1] == "ok" and p.stderr == "", p.stderr


# --- A caller that goes on after run(), and wrapped stdout objects.

@pytest.mark.parametrize("args", [["app"], ["app", "-h"]])
def test_quiet_when_the_caller_exits_itself(tmp_path, args):
    p = reader_gone(script(tmp_path, "print('hi')", f"inst, code = App.run({args}, exit=False)\nsys.exit(code)"))
    assert p.stderr == ""


@pytest.mark.parametrize("exit_arg", ["", "exit=False"])
def test_file_descriptor_of_stdout_is_the_same_afterwards(tmp_path, exit_arg):
    tail = f"""before = os.fstat(1).st_ino
try: App.run(['app'], {exit_arg})
except SystemExit: pass
assert os.fstat(1).st_ino == before
os._exit(0)"""
    p = reader_gone(script(tmp_path, "print('hi')", tail))
    assert (p.returncode, p.stderr) == (0, "")


def test_a_socket_used_as_stdout_stays_a_socket(tmp_path):
    tail = """import contextlib, stat
a, b = socket.socketpair(); b.close()
with contextlib.redirect_stdout(a.makefile('w')):
    try: App.run(['app'])
    except (SystemExit, BrokenPipeError): pass
assert stat.S_ISSOCK(os.fstat(a.fileno()).st_mode)
os._exit(0)"""
    p = reader_alive(script(tmp_path, "print('hi')", tail))
    assert (p.returncode, p.stderr) == (0, "")


@pytest.mark.parametrize("extra", ["", "def fileno(self): return self.s.fileno()", "def __getattr__(self, name): return getattr(self.s, name)"])
def test_quiet_when_stdout_is_a_simple_wrapper(tmp_path, extra):
    tail = f"""class Tee:
    def __init__(self, s): self.s = s
    def write(self, text): return self.s.write(text)
    def flush(self): self.s.flush()
    {extra}
sys.stdout = Tee(sys.stdout)
App()"""
    assert reader_gone(script(tmp_path, "print('hi')", tail)).stderr == ""


@pytest.mark.parametrize("change", [
    "del sys.stdout",
    "sys.stdout = type('S', (), {'write': staticmethod(lambda t: None), 'flush': staticmethod(lambda: None)})",
    "sys.stdout = type('S', (), {'write': lambda s, t: None, 'flush': lambda s: None, 'fileno': lambda s: 1 / 0})()",
])
def test_app_still_runs_with_a_strange_stdout(tmp_path, change):
    p = reader_alive(script(tmp_path, "print('main ran', file=sys.stderr)", f"{change}\nApp.run(['app'], exit=False)\nos._exit(0)"))
    assert (p.returncode, p.stderr) == (0, "main ran\n")


def test_an_error_the_program_defined_keeps_its_type(tmp_path):
    body = """class Gone(BrokenPipeError): pass
class Out(io.StringIO):
    def write(self, text): raise Gone(32, 'gone')
sys.stdout = Out()
Inner.run(['inner'], exit=False)"""
    tail = """class Inner(cli.Application):
    def main(self):
        try: print('x')
        except BrokenPipeError as ex: print(type(ex).__name__, file=sys.stderr)
App.run(['app'], exit=False)
os._exit(0)"""
    assert reader_alive(script(tmp_path, body, tail)).stderr == "Gone\n"


def test_threads_that_run_at_once_leave_the_file_descriptor_alone(tmp_path):
    tail = """before = os.fstat(1)[:3]
seen = set()
def many():
    for _ in range(200):
        App.run(['app'], exit=False); seen.add(os.fstat(1)[:3])
ts = [threading.Thread(target=many) for _ in range(3)]
[t.start() for t in ts]; [t.join() for t in ts]
assert seen == {before} and os.fstat(1)[:3] == before
os._exit(0)"""
    p = reader_gone(script(tmp_path, "print('hi')", tail))
    assert (p.returncode, p.stderr) == (0, "")


@pytest.mark.parametrize("args", [(), ("-h",)])
def test_quiet_when_stdout_is_a_copy_of_the_descriptor(tmp_path, args):
    tail = "sys.stdout = os.fdopen(os.dup(1), 'w')\nApp()"
    assert reader_gone(script(tmp_path, "print('hi')", tail), *args).stderr == ""


@pytest.mark.skipif(sys.version_info < (3, 11), reason="needs exception groups")
def test_quiet_for_a_print_in_a_task_group(tmp_path):
    body = """import asyncio
async def show(): print('hi', flush=True)
async def main():
    async with asyncio.TaskGroup() as g: g.create_task(show())
asyncio.run(main())"""
    assert reader_gone(script(tmp_path, body)).stderr == ""
