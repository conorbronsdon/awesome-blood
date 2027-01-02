#!/usr/bin/env python3
"""Runs submission.py on pull requests in a temporary repository, with a stand-in for GitHub."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import submission

REAL_RUN, README_SCRIPT = submission.run, submission.ROOT / "scripts/build_readme.py"
HEAD = "section\trepo\tpackage\tstatus\tcommit\tdescription\n"
OLD = "Learning\ta/first\t.\tpass\t123456789abc\tShows the first thing to learn.\n"
ROW = "Learning\tnew/thing\tapps/cli\tuntested\t-\tTurns notes into a small web page."
GOOD = {"full_name": "new/thing", "private": False, "archived": False, "disabled": False, "fork": False,
        "license": {"key": "mit"}, "pushed_at": "2999-01-01T00:00:00Z"}


class Submission(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.hub, self.work = self.tmp / "hub.git", self.tmp / "work"
        self.git(self.tmp, "init", "-q", "--bare", "-b", "main", str(self.hub))
        self.git(self.tmp, "init", "-q", "-b", "main", str(self.work))
        self.git(self.work, "config", "user.name", "t")
        self.git(self.work, "config", "user.email", "t@example.invalid")
        self.git(self.work, "remote", "add", "origin", str(self.hub))
        (self.work / "scripts").mkdir()
        for script in (README_SCRIPT, README_SCRIPT.with_name("breaks.py"), README_SCRIPT.with_name("how_to.py"), README_SCRIPT.with_name("explore_page.py"), README_SCRIPT.with_name("project_pages.py"), README_SCRIPT.with_name("release_report.py"), README_SCRIPT.with_name("site_pages.py"), README_SCRIPT.with_name("everything.py"), README_SCRIPT.with_name("popular.py")):
            shutil.copy(script, self.work / "scripts")
        (self.work / "checked.json").write_text('{"blood": "0.0.26", "date": "2026-12-29"}')
        (self.work / "projects.tsv").write_text(HEAD + OLD)
        (self.work / "README.md").write_text("<!-- checked:start -->\n<!-- checked:end -->\n<!-- projects:start -->\n<!-- projects:end -->\n")
        self.commit("main")
        self.info, self.account, self.labels, self.comments, self.merges = dict(GOOD), "2020-01-01T00:00:00Z", [], [], True
        self.stars = [["x/y"] * 100, ["Me/List"]]
        for name, value in (("ROOT", self.work), ("TABLE", self.work / "projects.tsv"), ("REPO", "me/list"), ("run", self.fake)):
            patch = mock.patch.object(submission, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def git(self, where, *args):
        return subprocess.run(["git", *args], cwd=where, check=True, capture_output=True, text=True).stdout.strip()

    def commit(self, ref):
        self.git(self.work, "add", "-A")
        self.git(self.work, "commit", "-q", "-m", "x")
        self.git(self.work, "push", "-q", "origin", f"+HEAD:{ref}")
        return self.git(self.work, "rev-parse", "HEAD")

    def pull(self, table=None, files=None):
        """Push a pull request that starts at main, then return to main."""
        if table is not None:
            (self.work / "projects.tsv").write_bytes(table.encode())
        for name, text in (files or {}).items():
            (self.work / name).write_text(text)
        self.sha = self.commit("refs/pull/7/head")
        self.git(self.work, "reset", "-q", "--hard", "origin/main")

    def fake(self, *args, check=True):
        if args[0] != "gh":
            return REAL_RUN(*args, check=check)
        path, out, code, err = next(a for a in args[2:] if "/" in a), None, 0, ""
        if path.endswith("/merge"):
            if self.merges:
                self.assertIn(f"sha={self.sha}", args)
                self.git(self.hub, "update-ref", "refs/heads/main", self.sha)
            else:
                code, err = 1, "HTTP 405"
        elif path.endswith("/pulls/7"):
            out = {"state": "open", "draft": False, "head": {"sha": self.sha}, "base": {"ref": "main"},
                   "user": {"login": "someone"}, "labels": [{"name": n} for n in self.labels]}
        elif "/starred?" in path:
            if self.stars is None:
                code, err = 1, "HTTP 404"
            else:
                out = [{"full_name": name} for name in self.stars[int(path.split("&page=")[1]) - 1]]
        elif path.startswith("users/"):
            out = {"created_at": self.account}
        elif "/pulls?" in path:
            out = [{"number": 7, "draft": False, "head": {"sha": self.sha}, "user": {"login": "someone"},
                    "labels": [{"name": n} for n in self.labels]}]
        elif "/files?" in path:
            out = [{"filename": name} for name in self.git(self.hub, "diff", "--name-only", "main", self.sha).split()]
        elif path.endswith("comments?per_page=100"):
            out = [{"id": 1, "user": {"login": "github-actions[bot]"}, "body": self.comments[-1][5:]}] if self.comments else []
        elif path.endswith(("/comments", "/comments/1")):
            self.comments.append(args[-1])
        elif path == "repos/new/thing":
            out, code, err = (self.info, 0, "") if self.info else (None, 1, "HTTP 404")
        return subprocess.CompletedProcess(args, code, json.dumps(out), err)

    def finish(self, result="new/thing abcdef123456 pass", tested="0.0.26"):
        with mock.patch.dict(os.environ, RESULT=result, TESTED=tested):
            return submission.finish("7", self.sha)

    def held(self, words, **kwargs):
        before = self.git(self.hub, "rev-parse", "main")
        self.assertIn(words, self.finish(**kwargs))
        self.assertEqual(before, self.git(self.hub, "rev-parse", "main"))
        self.assertIn(words, self.comments[-1])

    def test_a_good_line_is_merged_and_published(self):
        for end in ("\n", ""):
            with self.subTest(end=end):
                self.setUp()
                self.pull(HEAD + OLD + ROW + end)
                self.assertEqual("Merged new/thing: update", self.finish("new/thing abcdef123456 update"))
                self.assertIn("new/thing\tapps/cli\tupdate\tabcdef123456\t", self.git(self.hub, "show", "main:projects.tsv"))
                self.assertIn("| [🔧](https://exploreblood.com/projects/new/thing/) | [thing](https://github.com/new/thing) | Turns notes", self.git(self.hub, "show", "main:README.md"))
                page = self.git(self.hub, "show", "main:projects/new/thing/index.html")
                self.assertIn('<p class="answer">Passes after an update on Blood 0.0.26</p>', page)
                self.assertIn('We checked only the package in <code>apps/cli</code>, at <a href="https://github.com/new/thing/tree/abcdef123456">commit abcdef1</a> on Linux.', page)
                self.assertIn('<a href="new/thing/">thing</a><span class="mark">Passes after an update</span>', self.git(self.hub, "show", "main:projects/index.html"))
                self.assertIn("new/thing", self.git(self.hub, "show", "main:index.html"))
                self.assertIn("new/thing", self.git(self.hub, "show", "main:llms.txt"))
                self.assertIn("new/thing", self.git(self.hub, "show", "main:agents/projects.json"))
                self.assertIn("<loc>https://exploreblood.com/projects/new/thing/</loc>", self.git(self.hub, "show", "main:sitemap.xml"))
                self.assertIn("https://exploreblood.com/projects/new/thing/", self.comments[-1])

    def test_a_result_from_an_older_release_is_not_shown_as_the_newest(self):
        self.pull(HEAD + OLD + ROW + "\n")
        self.assertEqual("Merged new/thing: pass", self.finish(tested="0.0.25"))
        self.assertEqual(["new/thing"], json.loads(self.git(self.hub, "show", "main:checked.json"))["unanswered"])
        self.assertIn('<p class="answer">No result on Blood 0.0.26</p>', self.git(self.hub, "show", "main:projects/new/thing/index.html"))
        self.assertIn("on Blood 0.0.25", self.comments[-1])

    def test_a_project_that_comes_back_is_in_the_release_report_again(self):
        report = {"blood": "0.0.26", "before": "0.0.25", "started": "2026-12-29", "updated": "2026-12-29", "projects": {
            "new/thing": {"package": "apps/cli", "before": ["pass", "1" * 12], "first": ["older", "1" * 12], "now": ["older", "1" * 12], "same": "older"}}}
        (self.work / "releases").mkdir()
        (self.work / "releases/0.0.26.json").write_text(json.dumps(report))
        self.commit("main")
        self.pull(HEAD + OLD + ROW + "\n")
        self.finish()
        self.assertIn("new/thing", self.git(self.hub, "show", "main:releases/0.0.26/index.html"))

    def test_a_project_on_the_map_gets_its_link(self):
        self.assertEqual(submission.on_map("new/thing"), "")
        (self.work / "map").mkdir()
        (self.work / "map/projects.txt").write_text("4\t756\t0\tNew/Thing\n5\t1\t2\ta/new/thing-else\n")
        self.assertIn("https://exploreblood.com/map/#new/thing", submission.on_map("new/thing"))
        self.assertEqual(submission.on_map("new/thing-else"), "")

    def test_a_branch_behind_main_only_counts_its_own_line(self):
        self.pull(HEAD + OLD + ROW + "\n")
        (self.work / "projects.tsv").write_text(HEAD + OLD.replace("a/first", "b/second") + OLD)
        self.commit("main")
        self.assertEqual("new/thing", submission.inspect("7", self.sha)[1])

    def test_other_changes_wait(self):
        for table, files in ((HEAD + OLD + ROW + "\n", {"README.md": "x"}), (HEAD + OLD + ROW + "\n", {"scripts/new.py": "x"}),
                             (HEAD + ROW + "\n", None), (HEAD + OLD.replace("first thing", "last thing") + ROW + "\n", None),
                             (HEAD + OLD + ROW + "\n" + ROW.replace("thing", "two") + "\n", None), (HEAD + ROW + "\n" + OLD + "\n", None)):
            with self.subTest(table=table, files=files):
                self.setUp()
                self.pull(table, files)
                self.held("other than" if files else "exactly one line")

    def test_a_link_in_place_of_the_list_waits(self):
        (self.work / "projects.tsv").unlink()
        (self.work / "projects.tsv").symlink_to("/etc/passwd")
        self.pull()
        self.held("kind of file")

    def test_unsafe_or_wrong_columns_wait(self):
        text = "Turns notes into a small web page."
        for old, new, words in ((text, text + "\r<img src=x>", "plain sentence"), (text, "See https://spam.example today.", "plain sentence"),
                                (text, "Go to www.spam.example now.", "plain sentence"), (text, "A [link](x) to somewhere.", "plain sentence"),
                                (text, "Text with <b>tags</b> in it.", "plain sentence"), (text, "Ends without a full stop", "plain sentence"),
                                (text, "One | two columns here.", "plain sentence"), (text, "The fastest way to do it.", "speed claim"),
                                ("apps/cli", "../x", "package column"), ("apps/cli", "a/../../x", "package column"),
                                ("apps/cli", "--help", "package column"), ("apps/cli", "-", "no package folder"),
                                ("new/thing", "new/thing;id", "owner/name"), ("new/thing", "new/_thing", "underscore"), ("new/thing", "A/First", "already"),
                                ("Learning", "Mine", "existing ones"), ("\t-\t", "\t", "six columns")):
            with self.subTest(new=new):
                self.setUp()
                self.pull(HEAD + OLD + ROW.replace(old, new) + "\n")
                self.held(words)

    def test_projects_and_accounts_that_need_a_look_wait(self):
        for change, words in (({"license": None}, "license"), ({"fork": True}, "fork"), ({"archived": True}, "archived"),
                              ({"full_name": "x/y"}, "moved"), ({"pushed_at": "2020-01-01T00:00:00Z"}, "180 days"), (None, "no public project")):
            with self.subTest(words=words):
                self.setUp()
                self.pull(HEAD + OLD + ROW + "\n")
                self.info = {**GOOD, **change} if change else None
                self.held(words)
        self.info, self.account = GOOD, "2999-01-01T00:00:00Z"
        self.held("30 days old")

    def test_only_a_clear_pass_is_merged(self):
        self.pull(HEAD + OLD + ROW + "\n")
        for result, words in (("", "no answer"), ("new/thing - clone-failed", "no answer"), ("new/thing abcdef123456 older", "doesn't pass"),
                              ("new/thing - pass", "doesn't pass"), ("a/first abcdef123456 pass", "no answer"),
                              ("new/thing abcdef123456 pass\nx", "no answer"), ("new/thing abcdef123456 no-such-package", "no folder")):
            with self.subTest(result=result):
                self.held(words, result=result)
        self.merges = False
        self.held("couldn't merge")

    def test_a_pull_request_is_judged_once_for_each_commit(self):
        self.pull(files={"README.md": "x"})
        self.assertEqual([], submission.find())
        self.pull(HEAD + OLD + ROW + "\n")
        self.assertEqual([{"pr": 7, "sha": self.sha}], submission.find())
        self.held("no answer", result="")
        self.assertEqual([], submission.find())
        self.pull(HEAD + OLD + ROW.replace("notes", "words") + "\n")
        self.assertEqual([{"pr": 7, "sha": self.sha}], submission.find())
        self.labels = ["no-auto-merge"]
        self.assertEqual([], submission.find())

    def test_a_star_is_needed_and_enough_to_be_checked_again(self):
        self.pull(HEAD + OLD + ROW + "\n")
        for stars in ([["x/y"] * 100, []], [["x/y"]], None):
            self.stars = stars
            self.held("star this list")
            self.assertEqual([], submission.find())
        self.stars = [["x/y"] * 100, ["Me/List"]]
        self.assertEqual([{"pr": 7, "sha": self.sha}], submission.find())
        self.assertEqual("Merged new/thing: pass", self.finish())

    def test_other_problems_come_before_the_star(self):
        self.pull(HEAD + OLD + ROW + "\n")
        self.stars, self.info = None, {**GOOD, "license": None}
        self.held("license")
        self.stars = [["me/list"]]
        self.assertEqual([], submission.find())

    def test_a_label_or_a_newer_commit_stops_it_quietly(self):
        self.pull(HEAD + OLD + ROW + "\n")
        self.labels = ["no-auto-merge"]
        self.assertRaises(submission.Skip, self.finish)
        self.labels, checked = [], self.sha
        self.pull(HEAD + OLD + ROW.replace("notes", "words") + "\n")
        self.assertRaises(submission.Skip, submission.finish, "7", checked)
        self.assertEqual([], self.comments)


if __name__ == "__main__":
    sys.exit(unittest.main())
