#!/usr/bin/env python3
"""Runs the release report on small lists: what it records, how it groups projects and what the page says."""
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from xml.etree import ElementTree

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
        self.archive, self.feed = files[self.root / "releases/index.html"], files[self.root / "releases/feed.xml"]
        return files[self.root / f"releases/{version}/index.html"]

    def test_a_new_commit_fixes_what_stopped_passing_later(self):
        old, new = ["pass", A], ["pass", "b" * 12]
        self.assertTrue(release_report.fixed({"before": old, "first": old, "same": "older", "now": new}))
        self.assertFalse(release_report.fixed({"before": old, "first": old, "same": "pass", "now": new}))
        self.assertFalse(release_report.fixed({"before": old, "first": ["older", "b" * 12], "same": "pass", "now": old}))  # It went back to the old commit

    def test_a_release_that_changed_nothing_has_no_counts_of_zero(self):
        self.start()
        self.check()
        text = self.page()
        self.assertIn("<p>We tried 20 projects that passed on 0.0.28 again, at the same commit. All still pass.</p>", text)
        self.assertNotIn("Of the ", text)

    def test_a_release_can_be_shared(self):
        self.start(stop=("pass", A), needs=("pass", A))
        self.check(stop=(A, "older"), needs=(A, "update"))
        text = self.page()
        self.assertIn('<pre id="post">We ran blood check on the same commits of 22 Blood projects that passed on 0.0.28, now with Blood 0.0.29:\n\n20 pass with no changes\n1 passes after an update\n1 stopped passing\n\n', text)
        self.assertIn("art/card.jpg", text)
        for name in ("20-1-1", "21-1-1"):  # The second has other numbers, so nothing shows it
            (self.root / "releases/0.0.29").mkdir(exist_ok=True)
            (self.root / f"releases/0.0.29/{name}.png").write_bytes(b"")
        text = self.page()
        self.assertIn('og:image" content="https://exploreblood.com/releases/0.0.29/20-1-1.png">', text)
        self.assertIn('<img src="20-1-1.png"', text)
        self.assertNotIn("21-1-1", text + self.archive)
        self.assertIn('<img src="0.0.29/20-1-1.png"', self.archive)
        item, = ElementTree.fromstring(self.feed).iter("item")
        self.assertEqual(("https://exploreblood.com/releases/0.0.29/", "Thu, 31 Dec 2026 00:00:00 +0000", "22 projects, 0.0.28 to 0.0.29: 20 pass with no changes, 1 pass after an update, 1 stopped passing"), tuple(item.findtext(t) for t in ("link", "pubDate", "description")))
        self.assertEqual(1, self.sitemap.count("/releases/</loc>"))

    def test_the_same_commit_is_compared(self):
        self.start(kept=("pass", A), stop=("pass", A), needs=("pass", A), still=("update", A), lost=("update", A), never=("older", A), better=("older", A))
        self.check(kept=(A, "pass"), stop=(A, "older"), needs=(A, "update"), still=(A, "update"), lost=(A, "older"), never=(A, "older"), better=(A, "pass"))
        self.assertEqual({"kept": "kept", "stop": "stopped", "needs": "update", "still": "update", "lost": "stopped", "never": "neither", "better": "started"}, self.kinds())
        text = self.page()
        self.assertIn("Of the 4 projects that passed on 0.0.28 and don't pass as published at the same commit, 2 pass after <code>blood pkg update</code>.", text)
        self.assertIn("<p>We tried 25 projects that passed on 0.0.28 again, at the same commit. 23 still pass and 2 don't. 2 need <code>blood pkg update</code>, including 1 that didn't before.</p>", text)
        self.assertEqual(["21", "2", "2"], re.findall(r"<strong>(\d+)</strong>", text))
        new, old = text.split("<details><summary>1 project already needed it on 0.0.28</summary>")
        self.assertIn(">a/needs</a>", new.split("New on 0.0.29: 1 needs an update")[1])
        self.assertNotIn(">a/still</a>", new)
        self.assertIn(">a/still</a>", old)
        self.assertNotIn("<h2>Fixed", text)  # The same commit passing later isn't a fix.

    def test_another_commit_is_never_put_down_to_the_release(self):
        self.start(moved=("pass", A))
        self.check(moved=(B, "older"))
        self.assertEqual({"moved": "changed"}, self.kinds())
        text = self.page()
        self.assertNotIn("<h2>Stopped passing", text)
        self.assertIn("1 project was at another commit by the time we tried 0.0.29. 0 pass, 0 pass after an update and 1 doesn't pass.", text)

    def test_no_answer_is_counted_apart_and_never_uses_the_old_result(self):
        self.start(slow=("pass", A), gone=("pass", A), stuck=("pass", A), moved=("pass", A))
        self.check(slow=(A, "timed-out"), gone=("-", "clone-failed"), stuck=(A, "update-failed"), moved=(B, "update-failed"))
        self.assertEqual({"silent"}, set(self.kinds().values()))
        text = self.page()
        self.assertIn("We tried 20 projects that passed on 0.0.28 again, at the same commit.", text)
        self.assertIn("4 projects haven't given an answer on 0.0.29 yet: 1 ran out of time, 1 couldn't be downloaded, and 2 had another problem.", text)
        self.assertNotIn("<h2>Stopped passing", text)

    def test_an_answer_that_comes_later_counts_and_a_later_silence_does_not(self):
        self.start(slow=("pass", A))
        self.check(slow=(A, "timed-out"))
        self.check(date="2027-01-04", slow=(A, "older"))
        self.assertEqual({"slow": "stopped"}, self.kinds())
        self.assertNotIn("silent", self.projects()["a/slow"])
        self.check(date="2027-01-11", slow=(B, "timed-out"))
        self.assertEqual({"slow": "stopped"}, self.kinds())
        self.assertIn("We use the last answer we got", self.page())

    def test_no_result_on_the_release_before(self):
        self.start(["quiet"], quiet=("pass", A), fresh=("untested", "-"))
        self.check(quiet=(A, "older"), fresh=(A, "older"))
        self.assertEqual({"quiet": "new", "fresh": "new"}, self.kinds())
        self.assertIn("2 projects had no result on 0.0.28 that we can compare, or joined this report after our first check of 0.0.29.", self.page())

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
        self.assertIn('<a href="../0.0.29/">The one before: Blood 0.0.29</a>', self.page("0.0.30"))
        self.assertIn('<a href="../0.0.30/">The newest: Blood 0.0.30</a>', self.page("0.0.29"))
        self.assertIn('<a href="../releases/0.0.30/">What changed with Blood 0.0.30</a>', self.index)
        self.assertIn("/releases/0.0.29/</loc>", self.sitemap)

    def test_a_release_that_comes_back_keeps_its_report(self):
        self.start(one=("pass", A))
        self.check(one=(A, "older"))
        self.check("0.0.30", "2027-01-04", one=(A, "pass"))
        self.check("0.0.29", "2027-01-11", one=(A, "older"))
        self.assertEqual({"one": "stopped"}, self.kinds())
        self.assertIn("projects that passed on 0.0.28 again", self.page())
        self.assertIn('<a href="../releases/0.0.29/">What changed with Blood 0.0.29</a>', self.index)

    def test_a_folder_edited_before_the_next_release_is_not_compared(self):
        self.start(moved=("pass", A))
        self.check(moved=(A, "pass"))
        table = self.root / "projects.tsv"
        table.write_text(table.read_text().replace("a/moved\t.\t", "a/moved\tcli\t"))
        self.check("0.0.30", "2027-01-04", moved=(A, "older"))
        self.assertEqual({"moved": "new"}, self.kinds("0.0.30"))
        self.assertNotIn("a/moved", self.page("0.0.30"))

    def test_a_project_the_last_report_lacks_is_not_compared(self):
        self.start()
        self.check()
        with (self.root / "projects.tsv").open("a") as f:
            f.write(f"S\ta/new\tcli\tpass\t{A}\tDoes it.\n")  # Checked in another folder when it was added, for all we know.
        self.check("0.0.30", "2027-01-04", new=(A, "older"))
        self.assertEqual({"new": "new"}, self.kinds("0.0.30"))
        self.assertNotIn("a/new", self.page("0.0.30"))

    def test_a_project_added_during_the_check_joins_at_the_next_one(self):
        self.start(new=("pass", A))
        self.check(tried=HEAD + "".join(f"S\t{repo}\t.\tpass\t{A}\tDoes it.\n" for repo in self.steady))
        self.assertNotIn("a/new", self.projects())
        self.check(date="2027-01-04", new=(A, "older"))
        self.assertEqual({"new": "new"}, self.kinds())

    def test_a_project_added_between_runs_is_counted_but_never_broken_or_fixed(self):
        self.start()
        self.check()
        with (self.root / "projects.tsv").open("a") as f:
            f.write(f"S\ta/new\t.\tpass\t{A}\tDoes it.\n")
        said = "1 project had no result on 0.0.28 that we can compare, or joined this report after our first check of 0.0.29."
        for date, found in (("2027-01-04", (A, "older")), ("2027-01-11", (B, "pass"))):
            self.check(date=date, new=found)
            text = self.page()
            self.assertIn(said, text)
            self.assertIn("We tried 20 projects that passed on 0.0.28 again, at the same commit.", text)
            self.assertNotIn("<h2>Stopped passing", text)
            self.assertNotIn("<h2>Fixed", text)
            self.assertNotIn("a/new", text)

    def test_the_page_says_when_the_latest_check_gave_no_answer(self):
        self.start(stop=("pass", A), new=("untested", "-"))
        self.check(stop=(A, "older"), new=(A, "pass"))
        self.check(date="2027-01-04", stop=(B, "pass"), new=(A, "pass"))
        self.assertIn("<h2>Fixed: 1</h2>", self.page())
        for date, reason, words in (("2027-01-11", "timed-out", "11 January 2027, gave no answer: the check ran out of time"),
                                    ("2027-01-18", "clone-failed", "18 January 2027, gave no answer: we couldn't download it")):
            found = ("-" if reason == "clone-failed" else C, reason)
            self.check(date=date, stop=found, new=found)
            text = self.page()
            self.assertIn("<h2>Stopped passing: 1</h2>", text)
            self.assertIn("<h2>Fixed: 1</h2>", text)
            self.assertIn("2 projects on this page answered before, but not in our latest check.", text)
            # Beside stop in Stopped passing, in Fixed and in the list of silent ones, and beside new in that list.
            self.assertEqual(4, text.count("Our latest check, on " + words))
        self.check(date="2027-01-25", stop=(B, "pass"), new=(A, "pass"))
        self.assertNotIn("latest check", self.page())

    def test_no_answer_and_then_one(self):
        self.start(slow=("pass", A))
        self.check(slow=(A, "timed-out"))
        self.assertIn("</a>: the check ran out of time, on 31 December 2026</li>", self.page())
        self.check(date="2027-01-04", slow=(A, "pass"))
        text = self.page()
        self.assertNotIn("a/slow", text)
        self.assertIn("We tried 21 projects that passed on 0.0.28 again, at the same commit.", text)
        self.assertIn("0 projects haven't given an answer on 0.0.29 yet", text)

    def test_a_value_that_could_change_the_page_is_refused(self):
        self.start(one=("pass", A), slow=("pass", A))
        self.check(one=(A, "older"), slow=(A, "timed-out"))
        self.page()
        path = self.root / "releases/0.0.29.json"
        good = path.read_text()
        for old, new in ((A, "<b>"), ('"older"', '"<b>"'), ('"timed-out"', '"<b>"'), ('"before": "0.0.28"', '"before": "<b>"'), ('"blood": "0.0.29"', '"blood": "<b>"')):
            with self.subTest(old=old), self.assertRaisesRegex(SystemExit, "releases/0.0.29.json"):
                path.write_text(good.replace(old, new))
                self.page()

    def test_the_same_run_again_says_nothing_new(self):
        self.start(one=("pass", A))
        self.check(one=(A, "older"))
        before = (self.root / "releases/0.0.29.json").read_text()
        self.check(date="2027-01-04", one=(A, "older"))
        self.assertEqual(before, (self.root / "releases/0.0.29.json").read_text())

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
