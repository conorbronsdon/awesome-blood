#!/usr/bin/env python3
"""Runs popular.py in a temporary folder, with a stand-in for GitHub, and check.sh with a stand-in for git and Blood."""
import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import popular
import release_report

HERE = Path(__file__).resolve().parent
HEAD = "section\trepo\tpackage\tstatus\tcommit\tdescription\n"
OLD, NEW = "1" * 12, "2" * 12


class Popular(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        patch = mock.patch.object(popular, "ROOT", self.tmp)
        patch.start()
        self.addCleanup(patch.stop)
        self.put("projects.tsv", HEAD + f"Learning\tOur/One\t.\tolder\t{OLD}\tShows one thing.\n")

    def put(self, name, text):
        path = self.tmp / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode())
        return path

    def test_it_chooses_by_stars_and_leaves_out_our_list(self):
        self.put("map/projects.txt", "0\t1\t5\ta/five\n0\t1\t4\ta/four\n0\t1\t90\tour/one\n0\t1\t70\tb/Awesome-Blood\n0\t1\t60\tc/fork\n"
                 "0\t1\t50\td/gone\n0\t1\t40\te/renamed\n0\t1\t30\tf/old\n0\t1\t20\tg/new\n0\t1\t9\tg/awesome-tool\n")
        self.put("map/partly.txt", "0\t1\t99\th/little\t9.9\tLittle.\n0\t1\t8\th/awesome-bloody\t10\tPart.\n")
        now = {"d/gone": None, "e/renamed": "our/one", "f/old": "g/New"}
        with mock.patch.object(popular, "PER_JOB", 2), mock.patch.object(popular, "ask", lambda repos: {r: now.get(r, r) and {"nameWithOwner": now.get(r, r), "isFork": r == "c/fork"} for r in repos}):
            self.assertEqual([("b/Awesome-Blood", "list", "-"), ("c/fork", "fork", "-"), ("f/old", "check", "0"), ("g/awesome-tool", "check", "1"), ("h/awesome-bloody", "check", "0"), ("a/five", "check", "1")], list(popular.select()))
            with mock.patch.object(popular, "MOST_JOBS", 1):
                self.assertEqual([("b/Awesome-Blood", "-"), ("c/fork", "-"), ("f/old", "0"), ("g/awesome-tool", "0")], [(repo, job) for repo, _, job in popular.select()])

    def test_it_finds_the_package(self):
        for files, expected in ((["src/main.blood"], None), (["package.blood", "app/package.blood"], "."), (["workspace.blood", "app/package.blood"], "."),
                                (["zoo/package.blood", "app/package.blood"], "app"), (["blood/workspace.blood", "app/package.blood"], "blood"),
                                (["examples/package.blood", "a/b/package.blood"], "a/b"), (["tests/package.blood"], "tests"),
                                (["a b/package.blood"], None), (["-rf/package.blood"], "-rf"), ([".git/package.blood"], None)):
            top = Path(tempfile.mkdtemp(dir=self.tmp))
            for name in files:
                (top / name).parent.mkdir(parents=True, exist_ok=True)
                (top / name).write_text("")
            self.assertEqual(expected, popular.folder(top), files)

    def test_it_follows_no_links(self):
        outside, top = Path(tempfile.mkdtemp(dir=self.tmp)), Path(tempfile.mkdtemp(dir=self.tmp))
        (outside / "package.blood").write_text("")
        try:
            (top / "app").symlink_to(outside, target_is_directory=True)
            (top / "package.blood").symlink_to(outside / "package.blood")
        except OSError:
            self.skipTest("no links here")
        self.assertIsNone(popular.folder(top))

    def apply(self, results, chosen=None, version="0.0.29", ours=f"Our/One {NEW} older", errors=None):
        """Apply results of a list of (repo, line), which are spread over the jobs as weekly.yml does."""
        chosen = chosen or [(repo, "check") for repo, _ in results]
        shutil.rmtree(self.tmp / "checked", ignore_errors=True)
        for n, (repo, line) in enumerate(results):
            path = self.put(f"checked/checked-{n % 3}/results", "") if n < 3 else self.tmp / f"checked/checked-{n % 3}/results"
            path.write_text(path.read_text() + (line and line + "\n"))
        for name, text in (errors or {}).items():
            self.put(f"checked/{name}", text)
        args = self.put("chosen", "".join("\t".join([*c, str([r for r, _ in results].index(c[0]) % 3) if c[0] in dict(results) else "0"]) + "\n" for c in chosen)), self.tmp / "checked", self.put("listed", ours + "\n"), self.tmp / "checked/checked-list", version, "2027-01-04"
        out, self.said = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(self.said):
            popular.apply(*map(str, args))
        self.info = popular.load("popular.json", {"projects": []})
        self.rows = {r["repo"]: (r["result"], r["commit"], r["package"]) for r in self.info["projects"]}
        self.errors = {r["repo"]: r for r in popular.load(f"errors/{version}.json", {"projects": []})["projects"]}
        return out.getvalue()

    def good(self, *more):
        return [(f"a/p{n}", f"a/p{n} {NEW} pass .") for n in range(8)] + list(more)

    def test_it_records_what_each_job_found(self):
        said = self.apply(self.good(("b/old", f"b/old {NEW} older pkg/app"), ("b/none", f"b/none {NEW} no-package"), ("b/slow", f"b/slow {NEW} timed-out .")),
                          [(f"a/p{n}", "check") for n in range(8)] + [("b/old", "check"), ("b/none", "check"), ("b/slow", "check"), ("c/fork", "fork"), ("c/list", "list")])
        self.assertEqual(("0.0.29", "2027-01-04", 5), (self.info["blood"], self.info["date"], self.info["stars"]))
        self.assertEqual(("pass", NEW, "."), self.rows["a/p0"])
        self.assertEqual(("older", NEW, "pkg/app"), self.rows["b/old"])
        self.assertEqual(("no-package", NEW, None), self.rows["b/none"])
        self.assertEqual([("untested", None, None), ("fork", None, None), ("list", None, None)], [self.rows[r] for r in ("b/slow", "c/fork", "c/list")])
        self.assertIn("8 pass, 0 pass after a package update, 1 don't pass, 3 have no package to check and 1 gave no answer", said)
        self.assertNotIn("b/old", said)
        self.assertIn("8 pass", self.apply(self.good()))
        self.assertEqual({f"a/p{n}" for n in range(8)}, set(self.rows))

    def test_the_same_results_change_nothing(self):
        self.apply(self.good())
        before = [(self.tmp / f).read_bytes() for f in ("popular.json", "popular/releases/0.0.29.json", "errors/0.0.29.json")]
        self.assertEqual("", self.apply(self.good()))
        self.assertEqual(before, [(self.tmp / f).read_bytes() for f in ("popular.json", "popular/releases/0.0.29.json", "errors/0.0.29.json")])

    def test_no_answer_keeps_a_result_only_on_the_same_release(self):
        self.apply(self.good(("b/one", f"b/one {OLD} pass .")))
        silent = self.good(("b/one", f"b/one - clone-failed"))
        self.apply(silent)
        self.assertEqual(("pass", OLD, "."), self.rows["b/one"])
        self.apply(silent, version="0.0.30")
        self.assertEqual(("untested", None, None), self.rows["b/one"])

    def test_a_failed_job_changes_nothing(self):
        self.apply(self.good())
        self.assertEqual("", self.apply([(r, "" if n % 3 == 0 else line.replace("pass", "older")) for n, (r, line) in enumerate(self.good())]))
        self.assertIn("3 of 8 popular projects gave no answer", self.said.getvalue())
        self.assertEqual({("pass", NEW, ".")}, set(self.rows.values()))

    def test_old_counts_are_not_given_for_a_new_release(self):
        self.apply(self.good())
        said = self.apply([(r, "") for r, _ in self.good()], version="0.0.30")
        self.assertIn("No new results", said)
        self.assertNotIn("8 pass", said)

    def test_a_job_with_a_strange_line_isnt_used(self):
        for line in (f"x/other {NEW} pass .", f"a/p0 {NEW} pass ../..", f"a/p0 {NEW} pass a/../../b", f"a/p0 {NEW} pass /etc", f"a/p0 {NEW} pass", f"a/p0 {NEW} great .", f"a/p0 - pass .", f"a/p0 {NEW} pass . <b>", f"our/one {NEW} pass ."):
            self.apply([("a/p0", line)] + self.good()[1:])
            self.assertEqual({}, self.rows, line)
            self.assertIn("checked-0: unexpected result line", self.said.getvalue())

    def test_one_that_joined_our_list_is_left_out(self):
        self.apply([("our/One", f"our/One {NEW} pass .")] + self.good())
        self.assertEqual({f"a/p{n}" for n in range(8)}, set(self.rows))
        self.assertEqual({("pass", NEW, ".")}, set(self.rows.values()))

    def test_the_results_of_a_single_job_have_no_folder_of_their_own(self):
        with mock.patch.object(shutil, "rmtree"):
            self.put("checked/results", "".join(line + "\n" for _, line in self.good(("b/old", f"b/old {NEW} older ."))))
            self.put("checked/errors/b__old.txt", "text")
            self.apply([], [(r, "check") for r, _ in self.good()] + [("b/old", "check")])
        self.assertEqual(("pass", NEW, "."), self.rows["a/p7"])
        self.assertEqual("text", self.errors["b/old"]["message"])

    def test_forks_alone_are_recorded(self):
        self.apply([], [("c/fork", "fork")])
        self.assertEqual({"c/fork": ("fork", None, None)}, self.rows)

    def test_it_reads_no_links_from_a_job(self):
        place = self.tmp / "job"
        self.put("job/results", f"a/p0 {NEW} pass .\n")
        self.put("job/errors/a__p0.txt", "text")
        try:
            (self.tmp / "other").symlink_to(place, target_is_directory=True)
            (self.tmp / "link").symlink_to(place / "results")
        except OSError:
            self.skipTest("no links here")
        self.assertEqual(({"a/p0"}, "text"), (set(popular.read_results(place / "results", {"a/p0"})), popular.message(place / "errors/a__p0.txt")))
        self.assertEqual(({}, {}, ""), (popular.read_results(self.tmp / "other/results", {"a/p0"}), popular.read_results(self.tmp / "link", {"a/p0"}), popular.message(self.tmp / "other/errors/a__p0.txt")))

    def test_messages_are_kept_for_failures_and_cleaned(self):
        nasty = "\x1b[31mapp.blood(3:4)\x1b[0m Error: no \u202ename\u200b\x07 @someone\r\n\x1b]8;;https://x.example\x07link\x1b]8;;\x07\n/tmp/tmp.Ab12/b__old/src/x.blood bad\n"
        old = ("b/old", f"b/old {NEW} older .")
        said = self.apply(self.good(old), errors={"checked-2/errors/b__old.txt": nasty, "checked-0/errors/a__p0.txt": "it passed", "checked-list/errors/Our__One.txt": "x" * 3000})
        self.assertEqual({"b/old", "Our/One"}, set(self.errors))
        self.assertEqual("app.blood(3:4) Error: no name @someone\nlink\nsrc/x.blood bad", self.errors["b/old"]["message"])
        self.assertEqual(NEW, self.errors["b/old"]["commit"])
        self.assertEqual("x" * 200, self.errors["Our/One"]["message"])
        self.assertNotIn("someone", said)
        self.apply(self.good(old), errors={"checked-2/errors/b__old.txt": "line\n" * 90})
        self.assertEqual("line\n" * 40 + "\u2026", self.errors["b/old"]["message"])
        self.apply(self.good(("b/old", f"b/old {NEW} pass .")))
        self.assertEqual({"Our/One"}, set(self.errors))

    def test_each_release_keeps_its_results(self):
        self.apply(self.good(("b/one", f"b/one {OLD} pass app"), ("b/two", f"b/two {OLD} pass .")))
        self.apply(self.good(("b/one", f"b/one {OLD} older app"), ("b/two", f"b/two {NEW} older .")), version="0.0.30")
        first, second = (json.loads((self.tmp / f"popular/releases/0.0.{n}.json").read_text()) for n in (29, 30))
        self.assertEqual((None, "0.0.29"), (first["before"], second["before"]))
        self.assertEqual(["pass", OLD], first["projects"]["b/one"]["now"])
        self.assertEqual({"package": "app", "before": ["pass", OLD], "first": ["older", OLD], "now": ["older", OLD], "same": "older"}, second["projects"]["b/one"])
        self.assertEqual("stopped", release_report.kind(second["projects"]["b/one"]))
        self.assertEqual("changed", release_report.kind(second["projects"]["b/two"]))

    def test_it_looks_for_a_newer_release(self):
        for have, waiting, expected in (("0.0.9", None, True), ("0.0.10", None, False), ("0.0.11", None, False), ("0.0.9", "0.0.10", False), ("0.0.9", "0.0.9", True)):
            self.put("checked.json", json.dumps({"blood": have}))
            answer = subprocess.CompletedProcess([], 0 if waiting else 128, json.dumps({"blood": waiting}))
            with mock.patch.object(subprocess, "run", return_value=answer):
                self.assertEqual(expected, popular.due("0.0.10"), (have, waiting))

    @unittest.skipIf(os.name == "nt", "needs bash and timeout")
    def test_check_finds_packages_and_keeps_messages(self):
        tools = self.tmp / "bin"
        tools.mkdir()
        (tools / "git").write_text('#!/bin/bash\nif [ "$1" = clone ]; then d="${@: -1}"; mkdir -p "$d/$(basename "$d" | sed s/.*__//)"; [ "${d%none}" = "$d" ] && touch "$d/$(basename "$d" | sed s/.*__//)/package.blood"; true; else echo 222222222222; fi\n')
        (tools / "blood").write_text('#!/bin/bash\n[ "$1" = --version ] && exit; case "$PWD" in */good) exit 0;; esac; echo "bad code"; exit 1\n')
        (tools / "python3").write_text(f'#!/bin/bash\ncase "$3" in *slow) exit 124;; esac; exec {sys.executable} "$@"\n')
        for tool in tools.iterdir():
            tool.chmod(0o755)
        rows = self.put("list", "".join(f"-\ta/{n}\t?\t-\t-\t-\n" for n in ("good", "bad", "none", "slow")))
        (self.tmp / "errors").mkdir()
        run = lambda **more: subprocess.run([HERE / "check.sh"], capture_output=True, text=True, env={**os.environ, "PATH": f"{tools}:{os.environ['PATH']}", "LIST": str(rows), "ERRORS": str(self.tmp / "errors"), "TMPDIR": str(self.tmp), **more}).stdout
        self.assertEqual([f"a/good {NEW} pass good", f"a/bad {NEW} older bad", f"a/none {NEW} no-package", f"a/slow {NEW} timed-out"], run().splitlines()[1:])
        self.assertEqual({"a__bad.txt": "bad code\n"}, {p.name: p.read_text() for p in (self.tmp / "errors").iterdir()})
        self.assertEqual(["out of time"], run(DEADLINE="-1").splitlines()[1:])


if __name__ == "__main__":
    unittest.main()
