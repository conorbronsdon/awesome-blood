#!/usr/bin/env python3
"""Tests for the pages that build_readme.py writes."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "build_readme.py"
HEAD = "section\trepo\tpackage\tstatus\tcommit\tdescription\n"


class Tags(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.tags = []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


class Test(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        (self.root / "scripts").mkdir()
        for script in (SCRIPT, SCRIPT.with_name("release_report.py")):
            shutil.copy(script, self.root / "scripts")
        (self.root / "README.md").write_text("<!-- checked:start -->\n<!-- checked:end -->\n<!-- projects:start -->\n<!-- projects:end -->\n")

    def build(self, *rows, check=False, **info):
        if rows:
            (self.root / "projects.tsv").write_text(HEAD + "".join("\t".join(r) + "\n" for r in rows), encoding="utf-8")
            (self.root / "checked.json").write_text(json.dumps({"blood": "0.0.29", "date": "2027-01-04", **info}))
        return subprocess.run([sys.executable, "scripts/build_readme.py", *["--check"] * check], cwd=self.root, capture_output=True, text=True)

    def page(self, repo):
        return (self.root / "projects" / repo / "index.html").read_text(encoding="utf-8")

    def test_a_description_cannot_add_html(self):
        bad = """<script>alert(1)</script><img src=x onerror="x()"> "quoted" & 'more'."""
        self.assertEqual(0, self.build(("A & <b>", "a/one", ".", "pass", "a" * 12, bad)).returncode)
        for text in (self.page("a/one"), (self.root / "projects/index.html").read_text(encoding="utf-8")):
            tags = Tags(text).tags
            self.assertNotIn("b", [t for t, _ in tags])
            self.assertFalse([a for _, a in tags if "onerror" in a])
            self.assertNotIn("alert(1)</script>", text)
            self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", text)
        self.assertEqual([t for t, _ in Tags(self.page("a/one")).tags].count("script"), 1)

    def test_each_result_has_its_answer(self):
        rows = [("S", f"a/{s}", ".", s, "a" * 12, "Does it.") for s in ("pass", "update", "older", "untested", "other")] + [("S", "a/silent", "cmd/tool", "pass", "a" * 12, "Does it.")]
        self.assertEqual(0, self.build(*rows, unanswered=["a/silent"]).returncode)
        for repo, answer, badge in (("a/pass", "Passes", "passes check"), ("a/update", "Passes after an update", "passes after update"), ("a/older", "Doesn't pass", "doesn't pass"),
                                    ("a/untested", "Not checked", "not checked"), ("a/silent", "Not checked", "not checked")):
            self.assertIn(f'<p class="answer">{answer}</p>', self.page(repo))
            self.assertIn("Does it work on Blood 0.0.29?", self.page(repo))
            self.assertIn(f"Blood 0.0.29: {badge}", (self.root / f"badges/{repo}.svg").read_text(encoding="utf-8"))
        self.assertNotIn("We checked", self.page("a/silent"))
        self.assertIn("The package we check is in <code>cmd/tool</code>.", self.page("a/silent"))
        self.assertIn("[➖](https://conorbronsdon.github.io/awesome-blood/projects/a/silent/)", (self.root / "README.md").read_text(encoding="utf-8"))
        self.assertFalse((self.root / "projects/a/other").exists())
        self.assertIn("1 of the 5 Blood projects on our list pass", (self.root / "projects/index.html").read_text(encoding="utf-8"))

    def test_check_notices_an_old_edited_or_missing_page(self):
        one, two = (("S", f"a/{n}", ".", "pass", "a" * 12, "Does it.") for n in ("one", "two"))
        self.build(one, two)
        self.assertEqual(0, self.build(check=True).returncode)
        path = self.root / "projects/a/two/index.html"
        text = path.read_text(encoding="utf-8")
        path.write_text(text + "x", encoding="utf-8")
        self.assertNotEqual(0, self.build(check=True).returncode)
        path.unlink()
        self.assertNotEqual(0, self.build(check=True).returncode)
        path.write_text(text, encoding="utf-8")
        self.assertEqual(0, self.build(one).returncode)
        self.assertFalse(path.exists())
        self.assertNotIn("a/two", (self.root / "sitemap.xml").read_text(encoding="utf-8"))

    def test_a_folder_pages_would_skip_is_refused(self):
        for repo in ("a/_one", "a/.one"):
            self.assertIn("GitHub Pages", self.build(("S", repo, ".", "pass", "a" * 12, "Does it.")).stderr)


if __name__ == "__main__":
    unittest.main()
