"""Running a plumbum CLI app must not change the process-wide SIGPIPE handler."""
import signal

from plumbum import cli


class App(cli.Application):
    def main(self):
        return 0


def test_run_leaves_sigpipe_handler_alone():
    before = signal.getsignal(signal.SIGPIPE)
    App.run(["app"], exit=False)
    assert signal.getsignal(signal.SIGPIPE) == before
