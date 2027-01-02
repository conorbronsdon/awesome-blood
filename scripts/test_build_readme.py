#!/usr/bin/env python3
"""Tests for the pages that build_readme.py writes."""
import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree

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
        for script in (SCRIPT, SCRIPT.with_name("breaks.py"), SCRIPT.with_name("how_to.py"), SCRIPT.with_name("project_pages.py"), SCRIPT.with_name("release_report.py"), SCRIPT.with_name("site_pages.py"), SCRIPT.with_name("everything.py"), SCRIPT.with_name("explore_page.py"), SCRIPT.with_name("popular.py")):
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
        for text, scripts in ((self.page("a/one"), 1), (self.read("projects/index.html"), 1), (self.read("index.html"), 1)):
            self.assertEqual([t for t, _ in Tags(text).tags].count("script"), scripts)
        self.assertNotIn("script", [t for t, _ in Tags(self.read("agents/index.html")).tags])
        self.assertEqual(bad, json.loads(self.read("agents/projects.json"))["projects"][0]["description"])

    def test_each_result_has_its_answer(self):
        rows = [("S", f"a/{s}", ".", s, "a" * 12, "Does it.") for s in ("pass", "update", "older", "untested", "other")] + [("S", "a/silent", "cmd/tool", "pass", "a" * 12, "Does it.")]
        self.assertEqual(0, self.build(*rows, unanswered=["a/silent"]).returncode)
        for repo, answer, badge in (("a/pass", "Passes", "passes check"), ("a/update", "Passes after an update", "passes after update"), ("a/older", "Doesn't pass", "doesn't pass"),
                                    ("a/untested", "No result", "not checked"), ("a/silent", "No result", "not checked")):
            self.assertIn(f'<p class="answer">{answer} on Blood 0.0.29</p>', self.page(repo))
            self.assertIn(f"Blood 0.0.29: {badge}", (self.root / f"badges/{repo}.svg").read_text(encoding="utf-8"))
        self.assertNotIn("We checked", self.page("a/silent"))
        self.assertIn("The package we check is in <code>cmd/tool</code>.", self.page("a/silent"))
        self.assertIn("[➖](https://exploreblood.com/projects/a/silent/)", (self.root / "README.md").read_text(encoding="utf-8"))
        self.assertFalse((self.root / "projects/a/other").exists())
        self.assertIn("<h1>Our 5 Blood projects</h1>", (self.root / "projects/index.html").read_text(encoding="utf-8"))

    def test_the_list_counts_what_its_buttons_show(self):
        rows = [("One & two", f"a/{s}", ".", s, "a" * 12, "Does it.") for s in ("pass", "update", "older")] + [("Three", "b/PASS", ".", "pass", "a" * 12, "Does it.")]
        self.build(*rows)
        text = self.read("projects/index.html")
        shown = re.findall(r'data-result="(\w+)"', text)
        counts = re.findall(r'<button type="button" value="(\w+)".*?<strong>(\d+)</strong>', text)
        self.assertEqual([("pass", "2"), ("update", "1"), ("older", "1"), ("untested", "0")], counts)
        self.assertEqual([int(n) for _, n in counts], [shown.count(value) for value, _ in counts])
        self.assertEqual(["in-one-two", "in-three"], re.findall(r'<option value="(in-[^"]+)"', text))
        self.assertEqual(["in-one-two", "in-three"], re.findall(r'<section class="part kind" id="([^"]+)"', text))
        self.assertIn(">a/pass</a>", text)  # Two projects have this name, so the owner tells them apart
        self.assertIn(">update</a>", text)
        self.assertIn('<a href="../../#in-one-two">See all 3</a>', self.page("a/pass"))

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
        every = json.loads(self.read("agents/checked.json"))
        self.assertEqual({"a/pass", "a/update", "a/older"}, {p["repo"] for p in every["projects"]})
        self.assertEqual(set(every["results"]), set(every["next"]))
        self.assertIn("- [a/silent](https://github.com/a/silent): No result. Does it.\n", self.read("llms.txt"))
        self.assertNotIn("a/other", self.read("llms.txt") + self.read("index.html"))

    def test_projects_with_one_name_show_their_owners(self):
        rows = [("S", repo, ".", "pass", "a" * 12, "See [docs](https://x.example) for items[0] and <https://x.example>.") for repo in ("a/Same", "b/same", "c/other")]
        self.assertEqual(0, self.build(*rows).returncode)
        labels = [a["aria-label"] for t, a in Tags(self.read("index.html")).tags if a.get("class", "").startswith("t ") and "aria-label" in a]
        self.assertEqual(["a/Same: Passes", "b/same: Passes", "other: Passes"], labels)
        self.assertIn("See [docs] (https://x.example) for items[0] and < https://x.example>.", self.read("llms.txt"))

    def map(self, *rows, days=("2026-12-28", "2027-01-04"), grew=()):
        """A map with one line for each (kind, hours, stars, repo, share, description). A share under 50 puts it in partly.txt."""
        most, partly = [r for r in rows if r[4] == "" or r[4] >= 50], [r for r in rows if r[4] != "" and r[4] < 50]
        (self.root / "map").mkdir(exist_ok=True)
        for name, text in (("projects.txt", "".join("\t".join(map(str, r[:4])) + "\n" for r in most)), ("about.txt", "0\n" + "".join(r[5] + "\n" for r in most)),
                           ("partly.txt", "".join("\t".join(map(str, [*r, "Other"])) + "\n" for r in partly)),
                           ("hours.txt", "20000\n"), ("history.tsv", "date\tprojects\n" + "".join(f"{d}\t1\n" for d in days)),
                           ("details.tsv", "name\tfiles\tlines\tforks\tpushed\tnew_stars\tshare\n" + "".join(f"{repo}\t\t\t\t\t{n}\t\n" for repo, n in grew))):
            (self.root / "map" / name).write_text(text, encoding="utf-8")

    def popular(self, blood="0.0.29", **results):
        rows = [{"repo": f"m/{name}", "result": r.replace("_", "-"), "commit": "b" * 12, "package": "."} for name, r in results.items()]
        (self.root / "popular.json").write_text(json.dumps({"blood": blood, "date": "2027-01-04", "stars": 5, "projects": rows}))

    def tubes(self):
        return {a["aria-label"]: (a["class"], a["href"]) for t, a in Tags(self.read("index.html")).tags if t == "a" and a.get("class", "").startswith("t ")}

    def key(self):
        return dict(re.findall(r'<a href="explore/\?result=(\w+)">.*?<strong>([\d,]+)</strong>', self.read("index.html")))

    MAP = [(0, 100, 900, "m/good", 90, "Good."), (1, 19000, 50, "m/bad", "", "Bad."), (2, 100, 5, "M/Both", 80, "From the map."), (3, 100, 4, "m/few", 100, "Few."),
           (4, 19000, 800, "m/part", 12, "Part."), (5, 100, 9000, "m/little", 9.9, "Little."), (6, 100, 7, "m/fork", 90, "Fork."), (7, 100, 6, "m/new", 90, "New.")]

    def test_the_page_about_errors_is_linked_only_when_it_exists(self):
        page = self.root / "releases/what-breaks/index.html"
        row = ("S", "a/b", ".", "pass", "a" * 12, "One.")
        (self.root / "errors").mkdir(exist_ok=True)
        saved = self.root / "errors/0.0.29.json"
        saved.write_text(json.dumps({"blood": "0.0.29", "projects": [{"repo": "x/y", "commit": "b" * 12, "message": "[load] rejected unbound_name: z"}]}), encoding="utf-8")
        self.assertEqual(0, self.build(row).returncode)
        self.assertTrue(page.exists())
        for name in ("projects/index.html", "sitemap.xml"):
            self.assertIn("releases/what-breaks/", (self.root / name).read_text(encoding="utf-8"))
        saved.write_text("{", encoding="utf-8")
        done = self.build(row)
        self.assertEqual(0, done.returncode)
        self.assertIn("Left out the page about errors", done.stderr)
        self.assertFalse(page.exists())
        for name in ("projects/index.html", "sitemap.xml"):
            self.assertNotIn("releases/what-breaks/", (self.root / name).read_text(encoding="utf-8"))

    def test_a_how_to_page_shows_the_files_as_they_are(self):
        code = 'let a: Vec<str> = ["<b>", "a \\" b", r#"{"c": 1}"#] // in & out'
        folder = self.root / "how-to/one"
        (folder / "src").mkdir(parents=True)
        (folder / "src/one.blood").write_text(code + "\n", encoding="utf-8")
        (folder / "package.blood").write_text("Package {}\n", encoding="utf-8")
        (self.root / "how-to/tested.json").write_text('{"blood": "0.0.29", "date": "2027-01-04"}')
        guide = {"folder": "one", "title": "How?", "short": "One", "about": "About.", "intro": "Use `a<b>`.", "manifest": "All of it.", "file": "src/one.blood",
                 "run": "blood run", "output": "<i>", "notes": ["Note."], "more": "More.", "projects": [["not/listed", "does it."]]}
        (self.root / "how-to/guides.json").write_text(json.dumps([guide]), encoding="utf-8")
        row = ("S", "a/b", ".", "pass", "a" * 12, "One.")
        self.assertEqual(0, self.build(row).returncode)
        shown = re.search(r'<pre class="code" id="c2"[^>]*>(.*?)</pre>', self.read("how-to/one/index.html"), re.S)[1]
        self.assertEqual(code, html.unescape(re.sub(r"</?(b|i|span)[^>]*>", "", shown)))
        self.assertIn("<code>a&lt;b&gt;</code>", self.read("how-to/one/index.html"))
        self.assertIn("on Blood 0.0.29 on 4 January 2027", self.read("how-to/index.html"))
        self.assertIn("how-to/one/", self.read("sitemap.xml"))
        self.assertIn("how-to/one/): ", self.read("llms.txt"))
        self.assertNotIn("blood pkg lock", self.read("how-to/one/index.html"))
        guide |= {"manifest": "Then run `blood pkg lock`.", "notes": ["Read [the <limits>](https://e.com/a#b) or [not this](javascript:x)."]}
        (self.root / "how-to/guides.json").write_text(json.dumps([guide]), encoding="utf-8")
        self.assertEqual(0, self.build(row).returncode)
        made = self.read("how-to/one/index.html")
        self.assertLess(made.index('tabindex="0">blood pkg lock</pre>'), made.index('tabindex="0">blood run</pre>'))
        self.assertIn('Read <a href="https://e.com/a#b">the &lt;limits&gt;</a> or [not this](javascript:x).', made)
        (self.root / "how-to/guides.json").write_text("[]")
        self.assertEqual(1, self.build(row, check=True).returncode)
        self.assertEqual(0, self.build(row).returncode)
        self.assertFalse((self.root / "how-to/one/index.html").exists())

    def test_the_home_page_has_popular_projects_and_our_list(self):
        self.map(*self.MAP, (0, 1, 3, "<b>/x", "", "Not a name."), (0, 1, 3, "a/b/c", "", "Not a name."))
        self.popular(good="pass", bad="older", Both="older", part="update", fork="fork")
        self.assertEqual(0, self.build(("S", "m/both", ".", "pass", "a" * 12, "From *us*."), ("Learning", "z/off", "-", "untested", "-", "Off the map.")).returncode)
        home = self.read("index.html")
        self.assertIn("<strong>7</strong> <span>Blood projects</span>", home)
        # Our own result counts for a project that's on our list. Every one links to its page, and one with less than half Blood isn't here.
        self.assertEqual({"good: Passes": ("t pass", "projects/m/good/"), "bad: Doesn't pass": ("t older", "projects/m/bad/"),
                          "fork: No package to check": ("t untested", "projects/m/fork/"), "new: Not tried yet": ("t untested", "projects/m/new/"),
                          "both: Passes": ("t pass", "projects/m/both/"), "off: No package to check": ("t untested", "projects/z/off/")}, self.tubes())
        names = [a["data-repo"] for t, a in Tags(home).tags if "data-repo" in a]
        self.assertEqual(["m/good", "m/bad", "m/both", "m/fork", "m/new", "z/off"], names)  # By kind
        self.assertIn('data-about="From us."', home)
        self.assertNotIn("From the map.", home)
        self.assertFalse((self.root / "projects/m/few").exists())
        # The counts start with what's mostly Blood: not part or little. Few and off are in "no result yet".
        self.assertEqual({"pass": "2", "update": "0", "older": "1", "untested": "4"}, self.key())
        self.assertEqual(7, sum(map(int, self.key().values())))  # The same number as in the headline
        self.assertIn("3 of 7 projects have a result.", home)
        explore = self.read("explore/index.html")
        self.assertIn("<strong>7</strong> projects", explore)
        self.assertEqual(7, explore.split('id="hits"')[1].split("</ul>")[0].count("<li>"))

    def records(self, folder, version, before, **projects):
        """A file of releases/. Each project is its package and its record."""
        path = self.root / folder / f"{version}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"blood": version, "before": before, "started": "2027-01-04", "updated": "2027-01-05", "projects": {name.replace("__", "/"): {"package": ".", **p} for name, p in projects.items()}}))

    def test_a_popular_project_has_a_page_that_says_nobody_vetted_it(self):
        self.map(*self.MAP, grew=[("m/good", 3)])
        self.popular(good="pass", bad="older", fork="fork", part="update")
        self.records("popular/releases", "0.0.29", None, m__new={"before": None, "silent": ["timed-out", "-", "2027-01-05"]})
        self.build(("S", "m/both", ".", "pass", "a" * 12, "From *us*."))
        good, both = self.page("m/good"), self.page("m/both")
        for text in ("nobody submitted or vetted it", '<p class="answer">Passes on Blood 0.0.29</p>', "We checked <a href=\"https://github.com/m/good/tree/" + "b" * 12, "+3 since 28 December", "Good."):
            self.assertIn(text, good)
        self.assertNotIn("badges/", good)
        self.assertFalse((self.root / "badges/m/good.svg").exists())
        self.assertIn("badges/m/both.svg", both)
        self.assertNotIn("nobody submitted", both)
        self.assertIn("It's a fork", self.page("m/fork"))
        self.assertIn("We tried it on 5 January 2027, but got no answer: the check ran out of time.", self.page("m/new"))
        # Only what is drawn on the map has a place there
        self.assertIn('map/#m/good"', good)
        self.assertNotIn("map/#", self.page("m/part"))
        self.assertIn("12% <span class=\"soft\">of the code", self.page("m/part"))
        self.assertIn("projects/m/good/</loc>", self.read("sitemap.xml"))
        self.assertEqual({"m/good", "m/bad", "m/both", "m/part", "m/fork", "m/new"}, set(json.loads(re.search(r"new Map\((\[.*?\])", self.read("projects/any/index.html"))[1])))

    def test_a_project_keeps_its_page_when_it_loses_a_star(self):
        self.map(*self.MAP)
        self.records("popular/releases", "0.0.28", None, M__Few={"before": None, "first": ["pass", "c" * 12], "now": ["pass", "c" * 12]}, m__gone={"before": None, "first": ["pass", "c" * 12], "now": ["pass", "c" * 12]})
        self.build(("S", "a/one", ".", "pass", "a" * 12, "Does it."))
        self.assertIn('<p class="answer">No result on Blood 0.0.29</p>', self.page("m/few"))
        self.assertIn("<strong>0.0.28</strong><span>Passes</span>", self.page("m/few"))
        self.assertIn("so we don't try it any more", self.page("m/few"))
        self.assertNotIn("tried again each week", self.page("m/few"))
        self.assertFalse((self.root / "projects/m/gone").exists())  # It isn't on the map any more
        self.records("popular/releases", "0.0.29", "0.0.28", m__few={"before": None, "first": ["older", "d" * 12], "now": ["older", "d" * 12]})
        self.build(("S", "a/one", ".", "pass", "a" * 12, "Does it."))
        self.assertIn('<p class="answer">Doesn\'t pass on Blood 0.0.29</p>', self.page("m/few"))
        self.assertIn("so we don't try it any more", self.page("m/few"))
        self.assertNotIn("tried again each week", self.page("m/few"))
        self.assertIn("tried again each week", self.page("a/one"))

    def test_a_name_that_cannot_be_a_folder_goes_to_the_shared_page(self):
        names = ["m/..", "m/.dots", "m/_under", "m/end.", "m/CON", "m/nul.txt", "con/one", "m/index.html", "any/index.html", "m/feed.xml"]
        self.map(*((0, 100, 50, name, "", "One.") for name in names))
        self.popular(**{"end.": "pass", "CON": "untested"})
        self.build(("S", "a/one", ".", "pass", "a" * 12, "Does it."))
        self.assertEqual({f"projects/any/#{name}" for name in names} | {"projects/a/one/"}, {href for _, href in self.tubes().values()})
        self.assertFalse((self.root / "projects/m").exists() or (self.root / "projects/con").exists())
        results = json.loads(re.search(r"results = new Map\((.*)\), untried", self.read("projects/any/index.html"))[1])
        self.assertEqual(0, self.build(check=True).returncode)
        self.assertEqual([("m/end.", "Passes on Blood 0.0.29")], [(name, said[1]) for name, said in results])
        self.assertIn("<h1>Our 1 Blood projects</h1>", self.read("projects/index.html"))

    def test_no_name_can_break_the_build(self):
        """Each of these gets a page of its own, and the next build and check still agree."""
        names = ["any/any", "projects/projects", "m/index", "m/index.html.html", "m/feed.xml.xml", "m/sitemap.xml", "m/a.svg", "m/README.md", "m/-", "m/%s" % ("x" * 100)]
        self.map(*((0, 100, 50, name, "", "One.") for name in names))
        for _ in range(2):
            self.assertEqual(0, self.build(("S", "a/one", ".", "pass", "a" * 12, "Does it.")).returncode)
            self.assertEqual(0, self.build(check=True).returncode)
        self.assertEqual({"a/one", *names}, {p.parent.relative_to(self.root / "projects").as_posix() for p in self.root.glob("projects/*/*/index.html")})
        (self.root / "projects/m/stray.txt").write_text("x")
        self.assertNotEqual(0, self.build(check=True).returncode)
        details = self.root / "map/details.tsv"
        details.write_text("name\tfiles\tlines\tforks\tpushed\tnew_stars\tshare\nany/any\t\t\t\t2026-13-45\t\t\n")
        self.assertEqual(0, self.build(("S", "a/one", ".", "pass", "a" * 12, "Does it.")).returncode)

    def test_a_listed_project_uses_only_the_records_of_our_list(self):
        self.records("popular/releases", "0.0.29", None, a__one={"before": None, "silent": ["timed-out", "-", "2027-01-05"]})
        self.build(("S", "a/one", ".", "pass", "a" * 12, "Does it."))
        self.assertNotIn("no answer", self.page("a/one"))

    def test_an_older_release_shows_when_there_is_no_record_of_this_one(self):
        self.records("releases", "0.0.28", None, a__one={"before": None, "first": ["older", "b" * 12], "now": ["older", "b" * 12]})
        self.build(("S", "a/one", ".", "pass", "a" * 12, "Does it."))
        self.assertIn("<strong>0.0.28</strong><span>Doesn't pass</span>", self.page("a/one"))

    def test_no_name_can_break_the_shared_page(self):
        names = ["REGIONS/REGIONS", "m/OWN", "m/RESULTS"]
        self.map(*((0, 100, 50, name, "", "One.") for name in names))
        self.build(("S", "a/one", ".", "pass", "a" * 12, "Does it."))
        text = self.read("projects/any/index.html")
        self.assertEqual({"a/one", *names}, set(json.loads(re.search(r"own = new Map\((\[.*?\])", text)[1])))
        self.assertIn('const regions = ["AI and agents"', text)
        self.assertNotRegex(text, "%[A-Z]+%")

    def test_history_and_feed(self):
        one = {"before": ["older", "1" * 12], "first": ["older", "1" * 12], "now": ["pass", "3" * 12]}
        self.records("releases", "0.0.29", "0.0.28", a__one=one, a__late={"before": None, "first": ["pass", "2" * 12], "now": ["pass", "2" * 12]})
        self.build(("S", "a/one", ".", "pass", "3" * 12, "<b>Does</b> it."), ("S", "a/late", ".", "pass", "2" * 12, "Does it."))
        page = self.page("a/one")
        self.assertIn("<strong>0.0.29</strong><span>Passes</span><a", page)
        self.assertIn("<strong>0.0.28</strong><span>Doesn't pass</span><a", page)
        feed = ElementTree.fromstring(self.read("projects/a/one/feed.xml"))
        found = [(i.findtext("title"), i.findtext("guid")) for i in feed.iter("item")]
        self.assertEqual([("one now passes on Blood 0.0.29", "a/one@0.0.29/now/pass"), ("one doesn't pass on Blood 0.0.29", "a/one@0.0.29/first/older")], found)
        self.assertNotIn("pubDate", self.read("projects/a/one/feed.xml"))  # We don't know the day of each answer
        self.assertNotIn("Does", self.read("projects/a/one/feed.xml"))
        before = self.read("projects/a/one/feed.xml")
        self.records("releases", "0.0.29", "0.0.28", a__one=one | {"now": ["pass", "4" * 12]})
        self.build(("S", "a/one", ".", "pass", "4" * 12, "Does it."))
        self.assertEqual(before, self.read("projects/a/one/feed.xml"))  # A new commit with the same result isn't news

    def test_a_page_names_the_common_errors_without_quoting_them(self):
        (self.root / "errors").mkdir()
        say = lambda repo, commit, text: {"repo": repo, "commit": commit, "message": text}
        known = "[load] rejected unbound_name: <i>secret</i>"
        (self.root / "errors/0.0.29.json").write_text(json.dumps({"blood": "0.0.29", "projects": [say("a/known", "a" * 12, known), say("a/rare", "a" * 12, "odd <i>secret</i>"), say("a/moved", "b" * 12, known)]}))
        self.build(*(("S", f"a/{n}", ".", "older", "a" * 12, "Does it.") for n in ("known", "rare", "moved")))
        self.assertIn('releases/what-breaks/#unbound-name">', self.page("a/known"))
        self.assertIn("has none of", self.page("a/rare"))
        self.assertNotIn("what-breaks", self.page("a/moved"))  # The message is about another commit
        for name in ("known", "rare", "moved"):
            self.assertNotIn("secret", self.page(f"a/{name}"))

    def test_agents_get_every_result_we_have(self):
        self.map(*self.MAP)
        self.popular(good="pass", bad="older", quiet="untested")
        (self.root / "errors").mkdir()
        say = lambda repo, commit: {"repo": repo, "commit": commit, "message": f"{repo} \u201c<b>odd</b>\n"}
        mine = [("S", "a/mine", ".", "older", "b" * 12, "Does it."), ("S", "a/moved", ".", "older", "c" * 12, "Does it.")]
        names = {r["repo"].split("/")[1]: r for r in json.loads((self.root / "popular.json").read_text())["projects"]}
        (self.root / "errors/0.0.29.json").write_text(json.dumps({"blood": "0.0.29", "projects": [say(names["bad"]["repo"], names["bad"]["commit"]), say("a/mine", "b" * 12), say("a/moved", "d" * 12)]}))
        self.build(*mine)
        found = {p["repo"].split("/")[1]: p for p in json.loads(self.read("agents/checked.json"))["projects"]}
        self.assertEqual({"good": False, "bad": False, "mine": True, "moved": True}, {n: p["listed"] for n, p in found.items()})
        self.assertEqual({"bad", "mine"}, {n for n, p in found.items() if "error" in p})  # The other message is about another commit
        self.assertTrue(found["mine"]["page"].endswith("/projects/a/mine/"))
        self.popular(blood="0.0.28", good="pass")
        self.build(*mine)
        self.assertEqual({"a/mine", "a/moved"}, {p["repo"] for p in json.loads(self.read("agents/checked.json"))["projects"]})

    def test_results_of_another_release_are_not_shown(self):
        self.map(*self.MAP)
        self.popular(blood="0.0.28", good="pass", bad="older")
        self.build(("S", "a/one", ".", "pass", "a" * 12, "Does it."))
        self.assertEqual("t untested", self.tubes()["good: Not tried yet"][0])
        self.assertEqual("1", self.key()["pass"])

    def test_gaining_stars_needs_two_snapshots(self):
        row = ("S", "a/one", ".", "pass", "a" * 12, "Does it.")
        grew = [("m/good", 3), ("m/few", 40), ("m/bad", 0), ("m/new", ""), ("m/little", 999), ("m/fork", -2)]
        self.map(*self.MAP, grew=grew)
        self.build(row)
        part = self.read("index.html").split('id="gaining"')[1].split("</section>")[0]
        self.assertIn("since 28 December", part)
        self.assertEqual([("few", "+40"), ("good", "+3")], re.findall(r'">([^<]+)</a><span class="stars">([^<]+)<', part))
        self.map(*self.MAP, days=["2027-01-04"], grew=grew)
        self.build(row)
        self.assertNotIn('id="gaining"', self.read("index.html"))

    def test_new_this_week_is_seven_days_before_the_map(self):
        self.map((0, 3200, 5, "m/old", "", "Old."), (0, 3201, 1, "m/fresh", "", "<b>Fresh</b>"), (0, 19999, 2, "m/last", "", "Last."))
        self.build(("S", "a/one", ".", "pass", "a" * 12, "Does it."))
        part = self.read("index.html").split('id="fresh"')[1].split("</section>")[0]
        self.assertEqual(["last", "fresh"], re.findall(r'<a href="[^"]+">([^<]+)</a>', part))
        self.assertIn("&lt;b&gt;Fresh", part)

    def test_two_new_projects_with_one_name_show_their_owners(self):
        self.map((0, 19998, 1, "m/tool", "", "One."), (0, 19999, 2, "n/Tool", "", "Two."), (0, 19997, 3, "m/other", "", "Three."))
        self.build(("S", "a/one", ".", "pass", "a" * 12, "Does it."))
        part = self.read("index.html").split('id="fresh"')[1].split("</section>")[0]
        self.assertEqual({"m/tool", "n/Tool", "other"}, set(re.findall(r'<a href="[^"]+">([^<]+)</a>', part)))

    def test_the_home_page_says_what_a_release_did(self):
        sys.path.insert(0, str(SCRIPT.parent))
        import site_pages
        one = lambda before, now: {"package": ".", "before": [before, "a" * 12], "first": [now, "a" * 12], "now": [now, "a" * 12], "same": now}
        projects = {"a/kept": one("pass", "pass"), "a/new": one("pass", "update"), "a/already": one("update", "update"), "a/old": one("older", "older"), "a/moved": one("pass", "older") | {"package": "x"}, "b/gone": one("pass", "older")}
        report, listed = {"blood": "0.0.30", "before": "0.0.29", "projects": projects}, {name: "." for name in projects if name != "b/gone"}
        said = re.sub("<[^>]+>", "", site_pages.release(report, listed))
        self.assertIn("We tried 3 projects on our list that passed on 0.0.29 again, at the same commit. All still pass. 1 now needs blood pkg update, and 1 already needed it.", said)
        projects["a/stopped"], listed["a/stopped"] = one("pass", "older"), "."
        self.assertIn("We tried 4 projects on our list that passed on 0.0.29 again, at the same commit. 3 still pass and 1 doesn't.", site_pages.release(report, listed))
        self.assertEqual("", site_pages.release(report | {"before": None}, listed))
        self.assertEqual("", site_pages.release(None, listed))

    def test_a_row_of_tubes_has_an_end(self):
        self.map(*((0, 1, 100 - n, f"m/p{n:02}", "", "One.") for n in range(40)), (1, 1, 90, "m/half", 20, "Partly."))
        self.build(("S", "a/one", ".", "pass", "a" * 12, "Does it."))
        home = self.read("index.html")
        self.assertEqual([f"p{n:02}: Not tried yet" for n in range(36)], [name for name in self.tubes() if name.startswith("p")])
        self.assertIn('<a href="explore/?kind=0">AI and agents</a></h3><span class="soft">40 projects</span>', home)
        self.assertNotIn("half: ", "".join(self.tubes()))  # Less than half Blood, and not in any count here
        self.assertIn('href="explore/?result=pass&amp;kind=2">1 passes</a>', home)

    def test_one_on_our_list_can_be_in_both_files(self):
        self.map((0, 1, 9, "a/one", "", "One."), (0, 1, 9, "A/One", 30, "One."))
        self.build(("S", "a/one", ".", "pass", "a" * 12, "Does it."))
        self.assertIn("<strong>0</strong> <span>Blood projects", self.read("index.html"))  # 30% isn't mostly Blood, on our list or not
        self.assertIn('"share":30.0', self.read("explore/index.html"))
        self.assertEqual("0", self.key()["pass"])

    def test_the_map_job_publishes_every_file_this_writes(self):
        self.build(("S", "a/one", ".", "pass", "a" * 12, "Does it."))
        jobs = (SCRIPT.parent.parent / ".github/workflows/map.yml").read_text(encoding="utf-8")
        added = next(line for line in jobs.splitlines() if "git add README.md" in line).split()
        for path in self.root.rglob("*"):
            name = path.relative_to(self.root).as_posix()
            if path.is_file() and not name.startswith(("scripts/", "projects.tsv", "checked.json")):
                self.assertTrue(any(name == a or name.startswith(a + "/") for a in added), name)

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
        shared, stars = SCRIPT.parent.parent / "stats/index.html", set()
        for path in (*self.root.rglob("index.html"), shared):
            text = path.read_text(encoding="utf-8")
            up = "../" * (len(path.relative_to(shared.parent.parent if path == shared else self.root).parts) - 1)
            self.assertEqual([up or "./", "https://github.com/conorbronsdon/awesome-blood", *(up + to for to in ("explore/", "map/", "releases/", "stats/", "how-to/", "agents/"))], [a["href"] for t, a in Tags(text.split("<nav")[1].split("</nav>")[0]).tags if t == "a"][:8], path)
            self.assertRegex(text.split("</nav>")[1], r'CONTRIBUTING\.md">Add your project</a>')  # Phones don't show the menu's link
            stars.add(re.search(r'<a class="star".*?</a>', text)[0])
            self.assertIn(f'<link rel="stylesheet" href="{up}site/site.css">', text)
        self.assertEqual(1, len(stars), "the star button isn't the same everywhere")
        for name in ("whale-dark-1600.webp", "whale-dark-2560.webp", "whale-loop.webm", "whale-loop.mp4"):
            self.assertTrue((SCRIPT.parent.parent / "art" / name).exists(), name)
        for name in ("site.css", "archivo.woff2"):
            self.assertTrue((SCRIPT.parent.parent / "site" / name).exists())

    def test_a_folder_pages_would_skip_is_refused(self):
        for repo in ("a/_one", "a/.one", "a/one.", "a/con", "AUX/one", "a/index.html", "a/feed.xml", "a./one", "index.html/one"):
            self.assertIn("GitHub Pages", self.build(("S", repo, ".", "pass", "a" * 12, "Does it.")).stderr)


if __name__ == "__main__":
    unittest.main()
