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
        for script in (SCRIPT, SCRIPT.with_name("release_report.py"), SCRIPT.with_name("site_pages.py")):
            shutil.copy(script, self.root / "scripts")
        (self.root / "README.md").write_text("<!-- checked:start -->\n<!-- checked:end -->\n<!-- projects:start -->\n<!-- projects:end -->\n")

    def build(self, *rows, check=False, **info):
        if rows:
            (self.root / "projects.tsv").write_text(HEAD + "".join("\t".join(r) + "\n" for r in rows), encoding="utf-8")
            (self.root / "checked.json").write_text(json.dumps({"blood": "0.0.29", "date": "2027-01-04", **info}))
        return subprocess.run([sys.executable, "scripts/build_readme.py", *["--check"] * check], cwd=self.root, capture_output=True, text=True)

    def read(self, path):
        return (self.root / path).read_text(encoding="utf-8")

    def page(self, repo):
        return (self.root / "projects" / repo / "index.html").read_text(encoding="utf-8")

    def test_a_description_cannot_add_html(self):
        bad = """<script>alert(1)</script><img src=x onerror="x()"> "quoted" & 'more'."""
        self.assertEqual(0, self.build(("A & <b>", "a/one", ".", "pass", "a" * 12, bad)).returncode)
        for text in (self.page("a/one"), *(self.read(p) for p in ("projects/index.html", "index.html"))):
            tags = Tags(text).tags
            self.assertNotIn("b", [t for t, _ in tags])
            self.assertFalse([a for _, a in tags if "onerror" in a])
            self.assertNotIn("alert(1)</script>", text)
            self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", text)
        for text in (self.page("a/one"), self.read("index.html")):
            self.assertEqual([t for t, _ in Tags(text).tags].count("script"), 1)
        self.assertNotIn("script", [t for t, _ in Tags(self.read("agents/index.html")).tags])
        self.assertEqual(bad, json.loads(self.read("agents/projects.json"))["projects"][0]["description"])

    def test_each_result_has_its_answer(self):
        rows = [("S", f"a/{s}", ".", s, "a" * 12, "Does it.") for s in ("pass", "update", "older", "untested", "other")] + [("S", "a/silent", "cmd/tool", "pass", "a" * 12, "Does it.")]
        self.assertEqual(0, self.build(*rows, unanswered=["a/silent"]).returncode)
        for repo, answer, badge in (("a/pass", "Passes", "passes check"), ("a/update", "Passes after an update", "passes after update"), ("a/older", "Doesn't pass", "doesn't pass"),
                                    ("a/untested", "Not checked", "not checked"), ("a/silent", "Not checked", "not checked")):
            self.assertIn(f'<p class="answer">{answer}</p>', self.page(repo))
            self.assertIn("Does it pass on Blood 0.0.29?", self.page(repo))
            self.assertIn(f"Blood 0.0.29: {badge}", (self.root / f"badges/{repo}.svg").read_text(encoding="utf-8"))
        self.assertNotIn("We checked", self.page("a/silent"))
        self.assertIn("The package we check is in <code>cmd/tool</code>.", self.page("a/silent"))
        self.assertIn("[➖](https://conorbronsdon.github.io/awesome-blood/projects/a/silent/)", (self.root / "README.md").read_text(encoding="utf-8"))
        self.assertFalse((self.root / "projects/a/other").exists())
        self.assertIn("1 of the 5 Blood projects on our list pass", (self.root / "projects/index.html").read_text(encoding="utf-8"))

    def test_agents_get_the_result_to_show_and_what_to_do(self):
        rows = [("S", f"a/{s}", ".", s, "a" * 12, "Does *it*.") for s in ("pass", "update", "older", "other")] + [
            ("S", "a/silent", "cmd/tool", "pass", "b" * 12, "Does it."), ("S", "a/never", "-", "untested", "-", "Does it.")]
        self.assertEqual(0, self.build(*rows, unanswered=["a/silent"]).returncode)
        data = json.loads(self.read("agents/projects.json"))
        self.assertEqual(("0.0.29", "2027-01-04"), (data["blood"], data["last_full_check"]))
        found = {p["repo"]: (p["result"], p["commit"], p["package"]) for p in data["projects"]}
        self.assertEqual({"a/pass": ("pass", "a" * 12, "."), "a/update": ("update", "a" * 12, "."), "a/older": ("older", "a" * 12, "."),
                          "a/silent": ("untested", None, "cmd/tool"), "a/never": ("untested", None, None)}, found)
        self.assertEqual("Does it.", data["projects"][0]["description"])
        self.assertEqual(set(data["results"]), set(data["next"]))
        self.assertIn("- [a/silent](https://github.com/a/silent): Not checked. Does it.\n", self.read("llms.txt"))
        self.assertNotIn("a/other", self.read("llms.txt") + self.read("index.html"))

    def test_projects_with_one_name_show_their_owners(self):
        rows = [("S", repo, ".", "pass", "a" * 12, "See [docs](https://x.example) for items[0] and <https://x.example>.") for repo in ("a/Same", "b/same", "c/other")]
        self.assertEqual(0, self.build(*rows).returncode)
        labels = [a["aria-label"] for t, a in Tags(self.read("index.html")).tags if a.get("class", "").startswith("t ") and "aria-label" in a]
        self.assertEqual(["a/Same: Passes", "b/same: Passes", "other: Passes"], labels)
        self.assertIn("See [docs] (https://x.example) for items[0] and < https://x.example>.", self.read("llms.txt"))

    def test_the_home_page_counts_what_it_shows(self):
        rows = [("S", f"a/{n}", p, s, "a" * 12, "Does it.") for n, p, s in (("one", ".", "pass"), ("two", "x", "update"), ("three", ".", "older"), ("four", "-", "untested"), ("five", ".", "pass"), ("six", ".", "pass"))]
        self.assertEqual(0, self.build(*rows, unanswered=["a/five", "a/six"]).returncode)
        home = self.read("index.html")
        self.assertIn("on 5 projects with the newest Blood release", home)
        self.assertIn("<strong>1</strong> <span>Blood project passes on 0.0.29</span>", home)
        self.assertIn("2 of these have no result for 0.0.29 yet. Not checked: 1 more on the list.", home)
        self.assertIn("On 0.0.29, 1 on our list pass as published, and 1 more pass after an update", home)
        self.assertEqual(["pass", "update", "older", *["untested"] * 3], [a["data-result"] for t, a in Tags(home).tags if "data-result" in a])
        tubes = {a["aria-label"]: (a["class"], a["href"]) for t, a in Tags(home).tags if t == "a" and a.get("class", "").startswith("t ")}
        self.assertEqual({"one: Passes": ("t pass", "projects/a/one/"), "two: Passes after an update": ("t update", "projects/a/two/"), "three: Doesn't pass": ("t older", "projects/a/three/"),
                          **{f"{n}: Not checked": ("t untested", f"projects/a/{n}/") for n in ("four", "five", "six")}}, tubes)
        for s, n in (("pass", 1), ("update", 1), ("older", 1), ("untested", 3)):
            self.assertRegex(home, f'value="{s}".*<strong>{n}</strong>')

    def test_the_guide_for_this_release_is_used_once_it_exists(self):
        row = ("S", "a/one", ".", "older", "a" * 12, "Does it.")
        self.build(row)
        self.assertIn("update-kit/README.md", self.read("agents/projects.json"))
        (self.root / "update-kit").mkdir()
        (self.root / "update-kit/0.0.29.md").write_text("x")
        self.assertNotEqual(0, self.build(check=True).returncode)
        self.build(row)
        self.assertIn("update-kit/0.0.29.md", self.read("agents/projects.json"))

    def test_the_weekly_job_publishes_every_file_this_writes(self):
        self.build(("S", "a/one", ".", "pass", "a" * 12, "Does it."))
        jobs = (SCRIPT.parent.parent / ".github/workflows/weekly.yml").read_text(encoding="utf-8")
        added = next(line for line in jobs.splitlines() if "git add README.md" in line).split()
        for path in self.root.rglob("*"):
            name = path.relative_to(self.root).as_posix()
            if path.is_file() and not name.startswith("scripts/"):
                self.assertTrue(any(name == a or name.startswith(a + "/") for a in added), name)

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

    def test_every_page_has_the_same_menu_and_stylesheet(self):
        self.build(("S", "a/one", ".", "pass", "a" * 12, "Does it."))
        shared = SCRIPT.parent.parent / "stats/index.html"
        for path in (*self.root.rglob("index.html"), shared):
            text = path.read_text(encoding="utf-8")
            up = "../" * (len(path.relative_to(shared.parent.parent if path == shared else self.root).parts) - 1)
            self.assertEqual([up or "./", *(up + to for to in ("projects/", "map/", "stats/", "agents/"))], [a["href"] for t, a in Tags(text.split("<nav")[1].split("</nav>")[0]).tags if t == "a"][:5], path)
            self.assertIn(f'<link rel="stylesheet" href="{up}site/site.css">', text)
        for name in ("site.css", "archivo.woff2"):
            self.assertTrue((SCRIPT.parent.parent / "site" / name).exists())

    def test_a_folder_pages_would_skip_is_refused(self):
        for repo in ("a/_one", "a/.one"):
            self.assertIn("GitHub Pages", self.build(("S", repo, ".", "pass", "a" * 12, "Does it.")).stderr)


if __name__ == "__main__":
    unittest.main()
