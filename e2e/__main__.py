"""``python -m e2e``: build the stack, run the flows, remove the stack.

python -m e2e                      the core alone
python -m e2e --edition NAME       with the module NAME
python -m e2e -k scan --keep       some tests; the stack stays afterwards
python -m e2e --serve              no tests: a server for a client in the works
"""

from __future__ import annotations

import argparse
import contextlib
import importlib
import json
import sys
import time
import unittest

from e2e.case import TITLES, StackCase
from e2e.clients import Backend, Navidrome, Outside
from e2e.stack import CORE, FRIEND, OWNER, ROOT, TOKEN, Stack

# The backend looks whether the lyrics sites answer; the refusal is what it gets.
PROBED = {
    "apic-desktop.musixmatch.com:443",
    "genius.com:443",
    "lrclib.net:443",
    "music.163.com:443",
    "www.megalobiz.com:443",
}


class _Result(unittest.TextTestResult):
    """Shows a failure when it happens: a run takes minutes."""

    def addError(self, test, err) -> None:  # noqa: ANN001, N802 - unittest's names
        super().addError(test, err)
        self.stream.writeln(self.errors[-1][1])

    def addFailure(self, test, err) -> None:  # noqa: ANN001, N802
        super().addFailure(test, err)
        self.stream.writeln(self.failures[-1][1])

    def printErrors(self) -> None:  # noqa: N802
        """They are shown already."""


def _suite(stack: Stack, pattern: str | None) -> unittest.TestSuite:
    """The flows of the core and those of the edition's module."""
    loader = unittest.TestLoader()
    if pattern:
        loader.testNamePatterns = [f"*{pattern}*"]
    folders = {"e2e": ROOT / "e2e"}
    if stack.module is not None:
        name = f"extensions.{stack.edition}.tests.e2e"
        folders[name] = stack.module / "tests" / "e2e"
    return unittest.TestSuite(
        loader.loadTestsFromModule(importlib.import_module(f"{package}.{file.stem}"))
        for package, folder in folders.items()
        for file in sorted(folder.glob("test_*.py"))
    )


def _serve(stack: Stack) -> None:
    """An Ownify to try a client on, with an album in it, until Ctrl+C."""
    Outside(stack).album(
        "music/Quiet Rivers/First Light", "Quiet Rivers", "First Light", TITLES
    )
    server = {
        "url": f"http://127.0.0.1:{stack.port('gateway')}",
        "navidrome": {"user": "e2e", "password": "e2e-password"},
        # POST {"telegram_user_id": …} with the header answers a code to sign in
        "codes": f"http://127.0.0.1:{stack.port('backend')}/api/v1/devices/codes",
        "headers": {"X-Internal-Token": TOKEN},
        "administrator": OWNER,
        "somebody_else": FRIEND,
    }
    print(json.dumps(server), flush=True)
    code = Backend(stack).call("POST", "/devices/codes", {"telegram_user_id": OWNER})
    print(f"a code to sign in: {code['code']}; Ctrl+C ends the server", flush=True)
    with contextlib.suppress(KeyboardInterrupt):
        while True:
            time.sleep(3600)


def _report_failure(stack: Stack) -> None:
    for service in stack.services:
        if service in ("stand-in", "mini_app", "gateway", "navidrome"):
            continue
        print(f"\n──── {service}: the last lines ────")
        print("\n".join(stack.logs(service).splitlines()[-60:]))


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="python -m e2e",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--edition", default=CORE, help="the module to add")
    parser.add_argument(
        "-k", dest="pattern", metavar="NAME", help="only the tests whose name has it"
    )
    parser.add_argument("--keep", action="store_true", help="leave the stack running")
    parser.add_argument("--no-build", action="store_true", help="use the last images")
    parser.add_argument("--attach", action="store_true", help="use the kept stack")
    parser.add_argument("--serve", action="store_true", help="run until Ctrl+C")
    options = parser.parse_args()
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")

    stack = Stack(options.edition)
    StackCase.stack = stack
    started = time.monotonic()
    result = None
    try:
        if not options.attach:
            if not options.no_build:
                stack.build()
            stack.start()
            Navidrome(stack).create_admin()
        print(f"the stack is up after {time.monotonic() - started:.0f} s", flush=True)
        if options.serve:
            _serve(stack)
            return 0
        runner = unittest.TextTestRunner(verbosity=2, resultclass=_Result)
        result = runner.run(_suite(stack, options.pattern))
        strangers = sorted(set(Outside(stack).strangers()) - PROBED)
        if strangers:
            print(f"asked outside the stack: {', '.join(strangers)}")
        passed = result.wasSuccessful() and result.testsRun > 0 and not strangers
    except Exception as error:
        print(error, file=sys.stderr)
        passed = False
    if not passed:
        _report_failure(stack)
    if options.keep or options.attach:
        print(f"the stack stays: docker compose -p {stack.project} down -v removes it")
    else:
        stack.stop()
        stack.close()
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
