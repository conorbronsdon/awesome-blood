#!/usr/bin/env python3
"""Tests for check_how_to.py, with a stand-in for `blood`."""
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
import check_how_to

BLOOD = """#!/bin/sh
echo "$*" >> calls
case "$1" in
  pkg) touch package.lock ;;
  new) mkdir "$2"; echo Package > "$2/package.blood"; echo starter > "$2/main.blood" ;;
  check|test) [ ! -e broken-$1 ] ;;
  run) shift; [ "$1" != -- ] || shift; sh ./program "$@" ;;
esac
"""


class CheckHowTo(unittest.TestCase):
    def setUp(self):
        made = tempfile.TemporaryDirectory()
        self.addCleanup(made.cleanup)
        self.root = Path(made.name)
        (self.root / "bin").mkdir()
        (self.root / "bin/blood").write_text(BLOOD)
        (self.root / "bin/blood").chmod(0o755)
        for name, value in (("ROOT", self.root), ("HOW", self.root / "how-to")):
            patch = mock.patch.object(check_how_to, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        patch = mock.patch.dict(os.environ, PATH=f"{self.root / 'bin'}:{os.environ['PATH']}")
        patch.start()
        self.addCleanup(patch.stop)

    def guide(self, program, **more):
        folder = self.root / "how-to/one"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "program").write_text(program)
        guide = {"folder": "one", "manifest": "All of it.", "run": "blood run", "output": "hi"} | more
        (self.root / "how-to/guides.json").write_text(json.dumps([guide]))
        return folder

    def go(self, *args):
        out, code = io.StringIO(), 0
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out), mock.patch.object(sys, "argv", ["check_how_to.py", *args]):
            try:
                check_how_to.main()
            except SystemExit as stop:
                code = stop.code
        return code, out.getvalue()

    def test_a_program_that_prints_what_its_page_says_passes_and_its_folder_stays_the_same(self):
        folder = self.guide("echo hi")
        self.assertEqual((0, "pass one\n"), self.go())
        self.assertEqual(["program"], [p.name for p in folder.iterdir()])

    def test_another_answer_fails(self):
        self.guide("echo hello")
        code, out = self.go()
        self.assertEqual("1 how-to programs don't do what their page says", code)
        self.assertIn("FAIL one: blood run: it printed\nhello\nbut the page says\nhi", out)

    def test_every_step_has_to_pass(self):
        for step in ("check", "test"):
            folder = self.guide("echo hi")
            (folder / f"broken-{step}").touch()
            self.assertIn(f"FAIL one: blood {step}: exit code 1", self.go()[1])
            (folder / f"broken-{step}").unlink()
        self.guide("echo hi; exit 3")
        self.assertIn("FAIL one: blood run: exit code 3", self.go()[1])

    def test_packages_are_locked_when_the_page_says_so(self):
        self.guide('[ -e package.lock ] && echo hi')
        self.assertIn("FAIL", self.go()[1])
        self.guide('[ -e package.lock ] && echo hi', manifest="After writing it, run `blood pkg lock`.")
        self.assertEqual((0, "pass one\n"), self.go())

    def test_the_second_command_is_checked_too(self):
        self.guide('echo "${1:-hi}"', extra=["blood run -- 'a b'", "a b"])
        self.assertEqual(0, self.go()[0])
        self.guide('echo "${1:-hi}"', extra=["blood run -- 'a b'", "a"])
        self.assertIn("FAIL", self.go()[1])

    def test_answers_that_vary(self):
        self.guide("echo anything", check="any")
        self.assertEqual(0, self.go()[0])
        self.guide("true", check="any")
        self.assertIn("it printed nothing", self.go()[1])
        self.guide("echo anything", check="any", extra=["echo one", "one"])
        self.assertEqual(0, self.go()[0])
        self.guide("echo anything", check="any", extra=["echo one", "two"])
        self.assertIn("but the page says", self.go()[1])
        self.guide("exit 1", check="tests")
        self.assertEqual(0, self.go()[0])
        self.guide("echo hi", check="sometimes")
        self.assertIn("unknown check 'sometimes'", self.go()[1])

    def test_a_server_runs_until_it_has_answered(self):
        serve = f"echo hi; echo $$ > {self.root}/server; touch up; exec sleep 60"
        self.guide(serve, check="server", extra=["cat up", ""])
        self.assertEqual((0, "pass one\n"), self.go())
        state = Path(f"/proc/{(self.root / 'server').read_text().strip()}/stat")
        for _ in range(50):  # It can take a moment to go
            try:
                if state.read_text().rsplit(")", 1)[1].split()[0] == "Z":
                    break
            except (FileNotFoundError, ProcessLookupError):
                break
            time.sleep(.1)
        else:
            self.fail("the server is still running")
        self.guide("echo no; exit 1", check="server", extra=["cat up", ""])
        self.assertIn("FAIL one: blood run: it stopped\nno", self.go()[1])

    def test_a_missing_command_is_a_failure_like_any_other(self):
        self.guide("echo hi", run="nothing-like-this")
        self.assertIn("FAIL one: nothing-like-this: exit code 127", self.go()[1])

    def test_a_second_command_can_have_to_fail(self):
        program = '[ -z "$1" ] || { echo no; echo "not $1" >&2; exit 2; }; echo fine'
        more = {"run": "blood run", "output": "fine", "extra_exit": 2}
        self.guide(program, extra=["blood run x", "not x"], **more)
        self.assertEqual((0, "pass one\n"), self.go())
        self.guide(program, extra=["blood run x", "not y"], **more)
        self.assertIn("but the page says", self.go()[1])
        self.guide(program, extra=["blood run", ""], **more)
        self.assertIn("exit code 0", self.go()[1])

    def test_a_starter_has_to_be_what_blood_new_writes(self):
        folder = self.guide("echo hi", file="main.blood", starter="hello")
        (folder / "package.blood").write_text("Package\n")
        (folder / "main.blood").write_text("starter\n")
        self.assertEqual((0, "pass one\n"), self.go())
        (folder / "main.blood").write_text("an older starter\n")
        self.assertIn("FAIL one: blood new hello, main.blood: it printed\nstarter", self.go()[1])

    def test_commands_can_set_variables_and_use_pipes(self):
        self.guide('echo "$NAME $(cat)"', run="echo there | NAME=hi blood run", output="hi there")
        self.assertEqual((0, "pass one\n"), self.go())

    def test_a_pass_is_recorded_once_and_not_for_pages_that_changed_since(self):
        def git(*args):
            return subprocess.run(["git", "-c", "user.name=a", "-c", "user.email=a@b.c", *args], cwd=self.root, check=True, capture_output=True, text=True).stdout.strip()
        self.guide("echo hi")
        told = self.root / "how-to/tested.json"
        told.write_text('{"blood": "0.0.30", "date": "2027-01-01"}\n')
        git("init", "-q"); git("add", "-A"); git("commit", "-qm", "one")
        ran = git("rev-parse", "HEAD")
        self.assertEqual((0, ""), self.go("passed", "0.0.30", "2027-01-08", ran))
        self.assertIn("2027-01-01", told.read_text())
        self.guide("echo changed")
        code, out = self.go("passed", "0.0.31", "2027-01-08", ran)
        self.assertIn("changed during the check", out)
        self.assertIn("0.0.30", told.read_text())
        git("checkout", "-q", ".")
        self.assertEqual((0, "\nEvery how-to program passes on Blood 0.0.31.\n"), self.go("passed", "0.0.31", "2027-01-08", ran))
        self.assertEqual({"blood": "0.0.31", "date": "2027-01-08"}, json.loads(told.read_text()))
        self.assertEqual("bad version or commit", self.go("passed", "0.0.31; x", "2027-01-08", ran)[0])


if __name__ == "__main__":
    unittest.main()
