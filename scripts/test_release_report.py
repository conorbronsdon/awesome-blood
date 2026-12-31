#!/usr/bin/env python3
"""Runs the release report on small lists: what it records, how it groups projects and what the page says."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import apply_results
import build_readme
import release_report

HEAD = "section\trepo\tpackage\tstatus\tcommit\tdescription\n"
A, B, C = "a" * 12, "b" * 12, "c" * 12


class Report(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        for module in (apply_results, build_readme):
            patch = mock.patch.object(module, "ROOT", self.root)
            patch.start()
            self.addCleanup(patch.stop)
        # Enough projects that stay the same, so a few without an answer don't look like a broken run.
        self.steady = {f"z/{n}": (A, "pass") for n in range(20)}

    def start(self, unanswered=(), **before):
        """The list as it was on 0.0.28: repo name to (result, commit)."""
        rows = {f"a/{name}": found for name, found in before.items()} | {repo: ("pass", A) for repo in self.steady}
        (self.root / "projects.tsv").write_text(HEAD + "".join(f"S\t{repo}\t.\t{s}\t{c}\tDoes it.\n" for repo, (s, c) in rows.items()))
        (self.root / "checked.json").write_text(json.dumps({"blood": "0.0.28", "date": "2026-12-30", "unanswered": [f"a/{n}" for n in unanswered]}))

    def check(self, version="0.0.29", date="2026-12-31", tried=None, **found):
        """One weekly run, through apply_results.py: repo name to (commit, result)."""
        results = {f"a/{name}": f for name, f in found.items()} | self.steady
        (self.root / "results").write_text("".join(f"{repo} {c} {s}\n" for repo, (c, s) in results.items()))
        (self.root / "tried.tsv").write_text(tried or (self.root / "projects.tsv").read_text())
        argv = ["apply_results.py", str(self.root / "results"), version, date, str(self.root / "tried.tsv")]
        with mock.patch.object(sys, "argv", argv), mock.patch("builtins.print"):
            apply_results.main()

    def projects(self, version="0.0.29"):
        return json.loads((self.root / f"releases/{version}.json").read_text())["projects"]

    def kinds(self, version="0.0.29"):
        return {repo[2:]: release_report.kind(p) for repo, p in self.projects(version).items() if repo.startswith("a/")}

    def page(self, version="0.0.29"):
        files = build_readme.pages(build_readme.rows())
        self.index = files[self.root / "projects/index.html"]
        self.sitemap = files[self.root / "sitemap.xml"]
        return files[self.root / f"releases/{version}/index.html"]

    def test_the_same_commit_is_compared(self):
        self.start(kept=("pass", A), stop=("pass", A), needs=("pass", A), still=("update", A), lost=("update", A), never=("older", A), better=("older", A))
        self.check(kept=(A, "pass"), stop=(A, "older"), needs=(A, "update"), still=(A, "update"), lost=(A, "older"), never=(A, "older"), better=(A, "pass"))
        self.assertEqual({"kept": "kept", "stop": "stopped", "needs": "update", "still": "update", "lost": "stopped", "never": "neither", "better": "started"}, self.kinds())
        text = self.page()
        self.assertIn("the same commit of 25 projects that passed <code>blood check</code> on Blood 0.0.28. On 0.0.29, 21 pass as published, 2 pass after <code>blood pkg update</code>, and 2 don't pass.", text)
        self.assertIn("1 of these passed as published on 0.0.28, and 1 already needed the update there.", text)
        self.assertIn("<h2>Fixed: 0</h2>", text)  # The same commit passing later isn't a fix.

    def test_another_commit_is_never_put_down_to_the_release(self):
        self.start(moved=("pass", A))
        self.check(moved=(B, "older"))
        self.assertEqual({"moved": "changed"}, self.kinds())
        text = self.page()
        self.assertIn("<h2>Stopped passing: 0</h2>", text)
        self.assertIn("1 project was at another commit by the time we tried 0.0.29. 0 pass, 0 pass after an update and 1 don't pass.", text)

    def test_no_answer_is_counted_apart_and_never_uses_the_old_result(self):
        self.start(slow=("pass", A), gone=("pass", A), stuck=("pass", A), moved=("pass", A))
        self.check(slow=(A, "timed-out"), gone=("-", "clone-failed"), stuck=(A, "update-failed"), moved=(B, "update-failed"))
        self.assertEqual({"silent"}, set(self.kinds().values()))
        text = self.page()
        self.assertIn("the same commit of 20 projects", text)
        self.assertIn("1 check ran out of time, and 1 project couldn't be downloaded.", text)
        self.assertIn("2 projects gave no answer for another reason.", text)
        self.assertIn("<h2>Stopped passing: 0</h2>", text)

    def test_an_answer_that_comes_later_counts_and_a_later_silence_does_not(self):
        self.start(slow=("pass", A))
        self.check(slow=(A, "timed-out"))
        self.check(date="2027-01-04", slow=(A, "older"))
        self.assertEqual({"slow": "stopped"}, self.kinds())
        self.assertNotIn("silent", self.projects()["a/slow"])
        self.check(date="2027-01-11", slow=(B, "timed-out"))
        self.assertEqual({"slow": "stopped"}, self.kinds())
        self.assertIn("The counts use the last answer we got", self.page())

    def test_no_result_on_the_release_before(self):
        self.start(["quiet"], quiet=("pass", A), fresh=("untested", "-"))
        self.check(quiet=(A, "older"), fresh=(A, "older"))
        self.assertEqual({"quiet": "new", "fresh": "new"}, self.kinds())
        self.assertIn("2 projects had no result on 0.0.28.", self.page())

    def test_a_fix_needs_another_commit(self):
        self.start(stop=("pass", A), old=("older", A), flaky=("pass", A), moved=("pass", A))
        self.check(stop=(A, "older"), old=(A, "older"), flaky=(A, "older"), moved=(B, "older"))
        self.check(date="2027-01-04", stop=(B, "pass"), old=(B, "update"), flaky=(A, "pass"), moved=(C, "pass"))
        self.assertEqual({"stop": "stopped", "old": "neither", "flaky": "kept", "moved": "changed"}, self.kinds())
        self.assertEqual({"a/stop", "a/old", "a/moved"}, {repo for repo, p in self.projects().items() if release_report.fixed(p)})
        text = self.page()
        self.assertIn("<h2>Fixed: 3</h2>", text)
        self.assertIn("<h2>Stopped passing: 1</h2>", text)  # What the release did to the old commit stays.
        self.assertIn("Another commit passes: ", text)
        self.assertIn("First tried on 31 December 2026, last changed on 4 January 2027", text)

    def test_a_failure_that_went_away_by_itself_is_not_a_fix(self):
        self.start(was=("older", A), old=("older", A), flaky=("pass", A), moved=("pass", A), real=("pass", A))
        self.check(was=(A, "pass"), old=(A, "older"), flaky=(A, "older"), moved=(B, "older"), real=(A, "older"))
        self.check(date="2027-01-04", was=(A, "pass"), old=(A, "pass"), flaky=(A, "pass"), moved=(B, "pass"), real=(A, "older"))
        self.check(date="2027-01-11", was=(C, "pass"), old=(C, "pass"), flaky=(C, "pass"), moved=(C, "pass"), real=(C, "pass"))
        self.assertEqual(C, self.projects()["a/moved"]["now"][1])
        self.assertEqual(["a/real"], [repo for repo, p in self.projects().items() if release_report.fixed(p)])

    def test_the_next_release_gets_its_own_report(self):
        self.start(one=("pass", A))
        self.check(one=(A, "update"))
        self.check("0.0.30", "2027-01-04", one=(A, "older"))
        self.assertEqual({"one": "update"}, self.kinds())
        self.assertEqual({"one": "stopped"}, self.kinds("0.0.30"))
        self.assertIn('<a href="../0.0.29/">Blood 0.0.29</a>', self.page("0.0.30"))
        self.assertIn('<a href="../releases/0.0.30/">What changed with Blood 0.0.30</a>', self.index)
        self.assertIn("/releases/0.0.29/</loc>", self.sitemap)

    def test_a_project_added_during_the_check_is_left_out(self):
        self.start(new=("pass", A))
        self.check(tried=HEAD + "".join(f"S\t{repo}\t.\tpass\t{A}\tDoes it.\n" for repo in self.steady))
        self.assertNotIn("a/new", self.projects())

    def test_a_project_that_left_the_list_is_not_named(self):
        self.start(gone=("pass", A))
        self.check(gone=(A, "older"))
        table = self.root / "projects.tsv"
        table.write_text("".join(line for line in table.read_text().splitlines(True) if "a/gone" not in line))
        self.assertNotIn("a/gone", self.page())

    def test_a_result_from_another_folder_is_not_shown(self):
        self.start(moved=("pass", A))
        self.check(moved=(A, "older"))
        self.assertIn("a/moved", self.page())
        table = self.root / "projects.tsv"
        table.write_text(table.read_text().replace("a/moved\t.\t", "a/moved\tcli\t"))
        self.assertNotIn("a/moved", self.page())


if __name__ == "__main__":
    unittest.main()
