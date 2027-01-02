#!/usr/bin/env python3
"""Tests what the Explore page does with the data, with Node.js. Run it after changing LOGIC in explore_page.py."""
import json
import re
import subprocess
import unittest

import build_readme
from explore_page import LOGIC, WHERE

ALLOWED = {"kind": [0, 1, 2], "stars": [5, 100], "pushed": [1, 7], "sort": ["stars", "new"]}
TRIED = [{"repo": "a/Both", "result": "pass", "listed": True, "kind": 1, "page": "a/Both", "share": 4, "about": "Ours.", "stars": 9},
         {"repo": "a/off", "result": "untested", "said": "No package to check", "listed": True, "kind": 2, "about": "Off the map.", "stars": None},
         {"repo": "a/old", "result": "older", "listed": False, "kind": 0}]
MOST = ["0\t10\t50\ta/old", "1\t90\t9\ta/both", "0\t95\t0\ta/new", "0\t1\t3\t<b>/x", "0\t1\t3\ta/b/c", "2\t2\t7\ta/twice"]
PARTLY = ["1\t90\t9\ta/both\t4.0\tThe map's words\tOther", "1\t5\t200\ta/part\t30.5\tSome <b>Blood</b>\tOther", "2\t2\t7\ta/twice\t12\tIn both files\tOther"]
START = f"{LOGIC}\nconst tried = {json.dumps(TRIED)}, allowed = {json.dumps(ALLOWED)};\nconst all = gather(tried, {json.dumps(MOST)}, {json.dumps(PARTLY)}), base = {{ ...DEFAULT }};\nconst setting = {{ saved: new Set(['a/new']), day: '2027-01-08', since: 80 }}, names = s => choose(all, {{ ...base, ...s }}, setting).hits.map(p => p.repo);\n"


def run(code, start=START):
    done = subprocess.run(["node", "-"], input=f"{start}\nconsole.log(JSON.stringify((() => {{ {code} }})()));", capture_output=True, text=True, encoding="utf-8")
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


class Test(unittest.TestCase):
    def test_the_files_become_one_list(self):
        got = {p["repo"]: p for p in run("return all")}
        self.assertEqual(["a/part", "a/old", "a/both", "a/twice", "a/new", "a/off"], list(got))  # Most stars first, and no name that isn't one
        self.assertEqual((4, "Ours.", "pass", True), tuple(got["a/both"][k] for k in ("share", "about", "result", "listed")))
        self.assertEqual(12, got["a/twice"]["share"])
        self.assertEqual("Not tried yet", got["a/new"]["said"])

    def test_descriptions_and_details_go_to_the_right_projects(self):
        got = {p["repo"]: p for p in run("describe(all, 5, ['1', 'Old', 'Map', 'New', 'x', 'Twice']); detail(all, ['name', 'A/OLD\\t1\\t2\\t3\\t2027-01-07\\t12\\t81', 'a/new\\t\\t\\t0\\tsoon\\t\\t', 'a/gone\\t']); return all")}
        self.assertEqual(("Old", "2027-01-07", 12, 81), tuple(got["a/old"][k] for k in ("about", "pushed", "gained", "percent")))
        self.assertEqual(("Ours.", "New", ""), (got["a/both"]["about"], got["a/new"]["about"], got["a/new"]["pushed"]))
        self.assertEqual("", run("describe(all, 5, ['1', 'Of', 'another week']); return all.find(p => p.repo === 'a/old').about"))

    def test_filters(self):
        mostly = ["a/old", "a/new", "a/off"]  # One of ours with 4% is a little Blood, like any other
        for change, names in [("{}", mostly), ("{ blood: ['part'] }", ["a/part", "a/twice"]), ("{ blood: ['little'] }", ["a/both"]), ("{ blood: [] }", []), ("{ result: ['pass', 'older'] }", ["a/old"]),
                              ("{ kind: [2] }", ["a/off"]), ("{ stars: 5 }", ["a/old"]), ("{ list: true }", ["a/off"]), ("{ list: true, blood: SHARES }", ["a/both", "a/off"]), ("{ fresh: true }", ["a/new"]), ("{ saved: true }", ["a/new"]), ("{ these: ['a/new', 'a/both', 'x/gone'] }", ["a/new"]), ("{ these: ['a/new', 'a/both'], blood: SHARES }", ["a/both", "a/new"]),
                              ("{ sort: 'name' }", ["a/new", "a/off", "a/old"]), ("{ sort: 'new' }", ["a/new", "a/old", "a/off"]), ("{ pushed: 7 }", [])]:
            self.assertEqual(names, run(f"return names({change})"), change)
        self.assertEqual(["a/old"], run("detail(all, ['name', 'a/old\\t\\t\\t\\t2027-01-07\\t\\t', 'a/new\\t\\t\\t\\t2027-01-06\\t\\t']); return names({ pushed: 1 })"))

    def test_a_count_says_what_its_box_would_show(self):
        """Each count against the list that you get when only that box is checked in its group."""
        for start in ("{}", "{ result: ['pass'] }", "{ blood: ['part', 'little'], stars: 5 }", "{ kind: [1], fresh: true }", "{ list: true, result: ['older'] }"):
            wrong = run(f"""const s = {{ ...base, ...{start} }}, counts = choose(all, s, setting).counts, wrong = [];
              for (const [key, values] of Object.entries({{ result: RESULTS, blood: SHARES, kind: [0, 1, 2] }})) for (const value of values) {{ const n = choose(all, {{ ...s, [key]: [value] }}, setting).hits.length; if (n !== (counts[key][value] || 0)) wrong.push([key, value, n, counts[key][value]]); }}
              for (const key of ['list', 'fresh', 'saved']) {{ const n = choose(all, {{ ...s, [key]: true }}, setting).hits.length; if (n !== counts[key]) wrong.push([key, n, counts[key]]); }}
              return wrong;""")
            self.assertEqual([], wrong, start)
        # What each filter alone keeps out. Nothing that's mostly Blood has 100 stars.
        self.assertEqual({"blood": 1, "stars": 3}, run("return choose(all, { ...base, stars: 100 }, setting).without"))

    def test_an_address_keeps_the_filters(self):
        self.assertEqual("?q=x", run("Object.defineProperty(URLSearchParams.prototype, 'size', { value: undefined }); return write({ ...base, q: 'x' })"))
        for change in ("{}", "{ q: 'a & b=c #1 <i>' }", "{ result: ['pass', 'update'], kind: [0, 2], stars: 100, pushed: 7, sort: 'new' }", "{ blood: ['most', 'part', 'little'], list: true, fresh: true, saved: true }", "{ these: ['a/b', 'c.d/e_f'], blood: [...SHARES] }", "{ blood: [] }"):
            self.assertTrue(run(f"const s = {{ ...base, ...{change} }}; return JSON.stringify(readAddress(write(s), allowed)) === JSON.stringify({{ ...readAddress('', allowed), ...s }})"), change)
        # A link to saved projects has their names. They're still "saved" in the browser that saved them, and somebody's choice in any other.
        mine = "new Set(['a/b', 'c/d'])"
        self.assertEqual("?saved=a/b+c/d", run(f"return write({{ ...base, saved: true, blood: [...SHARES] }}, {mine})"))
        self.assertEqual("?blood=most&saved=a/b+c/d", run(f"return write({{ ...base, saved: true }}, {mine})"))
        self.assertEqual([["most", "part", "little"]] * 2 + [["most"]], run("return ['?saved=1', '?saved=a/b', '?blood=most&saved=a/b'].map(to => readAddress(to, allowed).blood)"))
        # Someone who saved more than fit in an address, and a link with a hundred others of theirs
        self.assertEqual(False, run("const many = new Set([...Array(300).keys()].map(n => 'a/' + n)); return readAddress('?saved=' + [...many].slice(50, 150).join('+'), allowed, many).saved"))
        for other, want in ((mine, [True, []]), ("new Set()", [False, ["a/b", "c/d"]]), ("new Set(['a/b'])", [False, ["a/b", "c/d"]]), ("new Set(['a/b', 'x/y'])", [False, ["a/b", "c/d"]])):
            self.assertEqual(want, run(f"const s = readAddress('?saved=a/b+c/d', allowed, {other}); return [s.saved, s.these]"), other)
        self.assertEqual([100, True], run("const many = new Set([...Array(300).keys()].map(n => 'a/' + n)), to = write({ ...base, saved: true }, many); return [to.split('+').length, readAddress(to, allowed, many).saved]"))
        self.assertEqual("", run("return write(base)"))
        # Anything we don't know is left out.
        self.assertTrue(run("return JSON.stringify(readAddress('?result=x&kind=9+__proto__&stars=7&pushed=-1&sort=toString&blood=all&list=yes&saved=0', allowed)) === JSON.stringify(readAddress('', allowed))"))
        self.assertEqual(["a/b", "c/d"], run("return readAddress('?saved=A/B+c/d+a/b+<b>/x+/x+a/b/c+__proto__', allowed).these"))
        self.assertEqual(100, run("return readAddress('?saved=' + [...Array(300).keys()].map(n => 'a/' + n).join('+'), allowed).these.length"))
        self.assertEqual(300, run("return readAddress('?q=' + 'x'.repeat(9999), allowed).q.length"))

    def test_saved_projects_remember_the_release_before(self):
        seen = lambda old, blood, now: run(f"const m = remember({json.dumps(old)}, '{blood}', {json.dumps(now)}); return [m, changed(m)]")
        first, moved = seen(None, "0.0.29", {"a/x": "pass", "a/y": "untested"})
        self.assertEqual(([], None), (moved, first["before"]))
        second, moved = seen(first, "0.0.30", {"a/x": "older", "a/y": "pass", "a/z": "pass"})  # y had no result, and z wasn't saved
        self.assertEqual([["a/x", "pass", "older"]], moved)
        again, moved = seen(second, "0.0.30", {"a/x": "older", "a/y": "pass"})
        self.assertEqual(([["a/x", "pass", "older"]], "0.0.29"), (moved, again["before"]["blood"]))
        self.assertEqual([], seen(again, "0.0.31", {"a/x": "older"})[1])
        for bad in ({}, [], 7, "x", {"now": 3}, {"now": {"blood": "0.0.1"}}, {"now": {"blood": "0.0.1", "results": {"a/x": "<b>"}}}):
            self.assertEqual([], seen(bad, "0.0.30", {"a/x": "pass"})[1], bad)

    def test_the_page_counts_what_the_builder_counted(self):
        """With this repository's own files: the numbers in the page before and after the script runs, and the home page's."""
        root = build_readme.ROOT
        page, home = ((root / name).read_text(encoding="utf-8") for name in (WHERE + "index.html", "index.html"))
        data = re.search(r'<script id="data" type="application/json">(.*?)</script>', page, re.S)[1]
        files = [json.dumps([line for line in (root / "map" / name).read_text(encoding="utf-8").split("\n")[:-1]]) for name in ("projects.txt", "partly.txt")]
        got = run("const all = gather(data.tried, most, partly), { hits, counts } = choose(all, DEFAULT, { saved: new Set(), day: data.day, since: data.since }); return { n: hits.length, ...counts }",
                  f"{LOGIC}\nconst data = {data}, most = {files[0]}, partly = {files[1]};")
        self.assertIn(f"<strong>{got['n']:,}</strong> projects", page)
        self.assertIn(f"<strong>{got['n']:,}</strong> <span>Blood projects</span>", home)
        written = {(name, value): int(n.replace(",", "")) for name, value, n in re.findall(r'<label class="row"><input type="checkbox" name="(\w+)" value="(\w+)".*?<b>([\d,]+)</b>', page)}
        for (name, value), n in written.items():
            self.assertEqual(n, got[name].get(value, 0) if isinstance(got[name], dict) else got[name], (name, value))
        self.assertEqual(4 + 3 + 9 + 3, len(written))


if __name__ == "__main__":
    unittest.main()
