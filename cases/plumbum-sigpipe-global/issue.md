# Piping help output of a command with subcommands to coreutils head causes BrokenPipeError

`plumthing.py`:

```python
#!/usr/bin/env python3
from plumbum.cli import Application, Flag


class App(Application):
    debug = Flag(['debug', 'd'])

    def main(self):
        print(f"{self.debug=}")


@App.subcommand("dothing")
class ThingDoer(Application):
    def main(self):
        print("Doing the thing!")


if __name__ == '__main__':
    App()
```

With `busybox head` the output is fine. With GNU coreutils `head`:

```console
$ ./plumthing.py -h | head
Usage:
    plumthing.py [SWITCHES] [SUBCOMMAND [SWITCHES]]
...
```
```python
Traceback (most recent call last):
  File "/.../site-packages/plumbum/cli/application.py", line 617, in run
    ordered, tailargs = inst._validate_args(swfuncs, tailargs)
  File "/.../site-packages/plumbum/cli/application.py", line 461, in _validate_args
    raise ShowHelp()
plumbum.cli.application.ShowHelp

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "/.../plumthing.py", line 19, in <module>
    App()
  File "/.../site-packages/plumbum/cli/application.py", line 179, in __new__
    return cls.run()
  File "/.../site-packages/plumbum/cli/application.py", line 619, in run
    inst.help()
  File "/.../site-packages/plumbum/cli/application.py", line 972, in help
    with gc:
  File "/.../site-packages/plumbum/colorlib/styles.py", line 528, in __exit__
    self.stdout.flush()
BrokenPipeError: [Errno 32] Broken pipe
Exception ignored in: <_io.TextIOWrapper name='<stdout>' mode='w' encoding='utf-8'>
BrokenPipeError: [Errno 32] Broken pipe
```

## Benchmark scope clarification

Added by the benchmark authors; the text above is the original report. A complete fix makes a plumbum CLI app end without a traceback when the program reading its output closes the pipe early, for help output and for normal output. `Application.run()` is also used inside long-running programs, such as servers and tools that talk over sockets. The fix must keep the change local to the CLI's own output: it must not change any process-wide behavior of the Python program that calls `run()`. The CLI's own output is what its help, its switches and `main` print, in the thread that called `run()`, to the `sys.stdout` in place at that time. The exit code after a closed pipe is not checked. Windows is out of scope.
