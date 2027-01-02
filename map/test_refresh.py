#!/usr/bin/env python3
"""Tests for refresh.py: which projects count, how they get a region, and what the page may contain."""
import contextlib
import datetime
import importlib.util
import io
import json
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent


def repo(name, stars=1, share=1.0, created="2026-12-20T00:00:00Z", description=""):
    return {"name": name, "stars": stars, "bloodShare": share, "createdAt": created, "description": description}


CATALOG = {"entries": [
    {"repo": "a/chess", "category": "Games", "description": "chess board game"},
    {"repo": "a/tetris", "category": "Games", "description": "falling blocks game"},
    {"repo": "a/json", "category": "Libraries", "description": "json parser library"},
    {"repo": "a/odd", "category": "Not a category", "description": "x"}]}


def load(folder):
    sys.path.insert(0, str(HERE))  # For find.py
    spec = importlib.util.spec_from_file_location("refresh_live", folder / "refresh.py")
    refresh = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(refresh)
    return refresh


class Refresh(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)
        for name in "refresh.py", "find.py":
            shutil.copy(HERE / name, self.dir)
        (self.dir / "regions.tsv").write_text("repo\tregion\nA/Fixed\tLearning\n", encoding="utf-8")
        self.divide("Games\tBoard games\tchess, board game", "Games\tBlocks\tfalling block, *tris")

    def divide(self, *lines):
        (self.dir / "subcategories.tsv").write_text("\n".join(["region\tsubcategory\twords", *lines]) + "\n", encoding="utf-8")

    def sorting(self):
        """The sub-category of each project, after a check that the file fits projects.txt."""
        first, *names = (self.dir / "sorted.txt").read_text(encoding="utf-8").split("\n")[:-1]
        self.assertEqual(int(first), load(self.dir).checksum((self.dir / "projects.txt").read_text(encoding="utf-8")))
        self.assertEqual(len(names), len(self.rows()))
        return {r[3]: name for r, name in zip(self.rows(), names)}

    def run_it(self, repos, at="2026-12-31T09:00:00Z", catalog=CATALOG, **more):
        for name, data in ("w.json", {"capturedAt": at, "repos": repos, **more}), ("c.json", catalog), ("g.json", {}):
            (self.dir / name).write_text(json.dumps(data), encoding="utf-8")
        return subprocess.run([sys.executable, "refresh.py", "w.json", "c.json", "g.json"], cwd=self.dir, capture_output=True, text=True, encoding="utf-8")

    def rows(self):
        return [line.split("\t") for line in (self.dir / "projects.txt").read_text(encoding="utf-8").splitlines()]

    def test_what_counts(self):
        result = self.run_it([repo("a/half", share=0.5), repo("a/less", share=0.49), repo("a/none", share=None), repo("Anomalyco/Blood"),
                              repo("a/early", created="2020-02-01T23:59:59Z"), repo("a/later", created="2026-12-31T09:00:01Z"), repo("a/first", created="2026-12-12T00:00:00Z")])
        self.assertEqual(result.returncode, 0, result.stderr)
        # An older project is there from the start, but isn't new
        self.assertEqual([(r[1], r[3]) for r in self.rows()], [("0", "a/early"), ("0", "a/first"), ("19200", "a/half")])
        self.assertIn("Projects created in the last 7 days: 0.", (self.dir / "TRACKER.md").read_text(encoding="utf-8"))
        self.assertEqual((self.dir / "hours.txt").read_text(), "46500\n")

    def test_regions(self):
        self.run_it([repo("a/json"), repo("a/new", description="a chess game"), repo("a/fixed", description="game"), repo("b/awesome-blood")])
        self.assertIn("The region of 1 of these projects is a guess", (self.dir / "TRACKER.md").read_text(encoding="utf-8"))
        self.assertEqual({r[3]: r[0] for r in self.rows()}, {"a/json": "2", "a/new": "7", "a/fixed": "8", "b/awesome-blood": "8"})
        # A guess stays, even when the description changes
        again = self.run_it([repo("a/json"), repo("a/new", 8, description="json parser library"), repo("a/fixed"), repo("b/awesome-blood")], "2027-01-04T09:00:00Z")
        self.assertEqual(again.returncode, 0, again.stderr)
        self.assertEqual({r[3]: (r[0], r[2]) for r in self.rows()}["a/new"], ("7", "8"))

    def ours(self, listed, github, repos):
        """The map's rows by name, with these projects on our list and these answers from GitHub."""
        folder = self.dir / "map"
        folder.mkdir()
        for name in "refresh.py", "find.py", "regions.tsv", "subcategories.tsv":
            shutil.copy(self.dir / name, folder)
        (self.dir / "projects.tsv").write_text("section\trepo\tdescription\n" + "".join(f"{s}\t{r}\tx\n" for s, r in listed), encoding="utf-8")
        answers = {name: {"private": False, "full_name": name, "stargazers_count": 3, "created_at": "2026-12-30T00:00:00Z", **more} for name, more in github.items()}
        for name, data in ("w.json", {"capturedAt": "2026-12-31T09:00:00Z", "repos": repos}), ("c.json", CATALOG), ("g.json", answers):
            (folder / name).write_text(json.dumps(data), encoding="utf-8")
        result = subprocess.run([sys.executable, "refresh.py", "w.json", "c.json", "g.json"], cwd=folder, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stderr)
        rows = [line.split("\t") for line in (folder / "projects.txt").read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(rows), len({r[3].lower() for r in rows}))
        return {r[3]: r[:3] for r in rows}

    def test_every_project_on_our_list_is_on_the_map(self):
        rows = self.ours(
            [("Audio and speech", "a/little"), ("Learning", "a/old"), ("Libraries and apps", "a/unseen"), ("Video and motion", "a/gone"),
             ("Video and motion", "a/hidden"), ("Audio and speech", "a/json"), ("Learning", "../bad"), ("Learning", "a/tomorrow")],
            {"a/little": {}, "a/old": {}, "a/unseen": {}, "a/hidden": {"private": True}, "a/json": {}, "a/tomorrow": {"created_at": "2027-01-01T00:00:00Z"}},
            [repo("a/chess"), repo("a/json"), repo("a/little", share=0.1), repo("a/old", created="2026-01-01T00:00:00Z"), repo("a/other", share=0.1)])
        self.assertEqual(set(rows), {"a/chess", "a/json", "a/little", "a/old", "a/unseen"})
        self.assertEqual((rows["a/little"][0], rows["a/json"][0], rows["a/old"]), ("1", "1", ["8", "0", "1"]))
        self.assertEqual(rows["a/unseen"][1:], ["43200", "3"])

    def test_a_project_that_only_our_list_knows_gets_a_subcategory(self):
        self.divide("Audio, video and design\tSynths\tsynth", "Audio, video and design\tFrom our list\tx")
        self.ours([("Audio and speech", "a/unseen")], {"a/unseen": {"description": "a synth"}}, [repo("a/chess")])
        folder = self.dir / "map"
        weekly = (folder / "sorted.txt").read_text(encoding="utf-8")
        self.assertIn("From our list", weekly.split("\n"))
        # --sort gives the same answer as the weekly update
        (folder / "sorted.txt").unlink()
        again = subprocess.run([sys.executable, "refresh.py", "--sort", "w.json", "c.json"], cwd=folder, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(again.returncode, 0, again.stderr)
        self.assertEqual((folder / "sorted.txt").read_text(encoding="utf-8"), weekly)

    def test_a_renamed_project_on_our_list_counts_once(self):
        renamed = {"a/before": {"full_name": "A/Now"}, "a/now": {"full_name": "A/Now"}}
        both, old, new = [("Learning", "a/before"), ("Learning", "a/now")], [("Learning", "a/before")], [("Learning", "a/now")]
        for listed, seen, expected in ((both, [], "a/now"), (both, ["a/before"], "a/now"), (both, ["a/now"], "a/now"), (both, ["a/before", "a/now"], "a/now"),
                                       (old, [], "a/before"), (old, ["a/now"], "a/before"), (old, ["a/before"], "a/before"), (new, ["a/now"], "a/now")):
            for share in 1.0, 0.1:
                with self.subTest(listed=listed, seen=seen, share=share):
                    self.setUp()
                    rows = self.ours(listed, {k: renamed[k] for _, k in listed}, [repo("a/chess")] + [repo(name, share=share) for name in seen])
                    self.assertEqual(set(rows), {"a/chess", expected})

    def test_details_for_the_stats_page(self):
        spec = importlib.util.spec_from_file_location("refresh", self.dir / "refresh.py")
        refresh = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(refresh)
        full = {**repo("a/chess", stars=9), "files": 3, "lines": 120, "forks": 2, "pushedAt": "2026-12-30T10:00:00Z"}
        odd = {**repo("a/odd"), "files": True, "lines": -1, "forks": "2\t", "pushedAt": "2026-12-30\t<b>"}
        # A billion lines are a joke, and five million are a copy of the compiler
        joke, copy = {**repo("a/joke"), "files": 1002, "lines": 10**9}, {**repo("a/copy"), "files": 7187, "lines": 5012966}
        rows = [{"name": "a/chess", "stars": 9, "share": 0.999}, {"name": "a/odd", "stars": 1, "share": 0.07}, {"name": "a/unseen", "stars": 3, "share": 0}, {"name": "a/joke", "stars": 1, "share": 1.0}, {"name": "a/copy", "stars": 1, "share": 1}]
        self.assertEqual(refresh.details(rows, [full, odd, None, joke, copy], {"a/chess": (7, 4)}).splitlines(), [
            "name\tfiles\tlines\tforks\tpushed\tnew_stars\tshare", "a/chess\t3\t120\t2\t2026-12-30\t5\t99", "a/odd\t\t\t\t2026-12-30\t\t7", "a/unseen\t\t\t\t\t\t",
            "a/joke\t1002\t\t\t\t\t100", "a/copy\t7187\t5012966\t\t\t\t100"])

    def test_unsafe_names_and_text_stay_out(self):
        bad = ["a/b](http://x)", "a/b\tc", "a/b\n# c", "a|b/c", "a/<b>", "no-slash"]
        self.run_it([repo(n, stars=99) for n in bad] + [repo("a/good", description="[click](http://evil.example) <script>")])
        self.assertEqual([r[3] for r in self.rows()], ["a/good"])
        self.assertNotIn("evil", (self.dir / "TRACKER.md").read_text(encoding="utf-8"))

    def test_growth(self):
        self.run_it([repo("a/chess", 5), repo("a/json", 9)])
        self.run_it([repo("a/chess", 25), repo("a/json", 8), repo("a/tetris", 3, created="2027-01-03T00:00:00Z")], "2027-01-04T09:00:00Z")
        page = (self.dir / "TRACKER.md").read_text(encoding="utf-8")
        self.assertIn("**3 projects on 4 January 2027.**", page)
        self.assertIn("| Region | Projects | Created since 2026-12-31 | Older, found since 2026-12-31 |", page)
        self.assertIn("| Games | 2 | 1 | 0 |", page)
        self.assertIn("| Libraries | 1 | 0 | 0 |", page)
        self.assertIn("| Learning | 0 | 0 | 0 |", page)
        self.assertIn("## Most new stars since 2026-12-31\n\n| Project | Region | New stars |\n| --- | --- | ---: |\n| [chess](https://github.com/a/chess) | Games | +20 |\n\n", page)
        self.assertIn("Projects created in the last 7 days: 1.", page)
        self.assertNotIn("GitHub didn't answer", page)
        self.assertEqual(len((self.dir / "history.tsv").read_text(encoding="utf-8").splitlines()), 3)

    def history(self):
        head, *rows = [line.split("\t") for line in (self.dir / "history.tsv").read_text(encoding="utf-8").splitlines()]
        return [dict(zip(head, row, strict=True)) for row in rows]

    def keep(self, *projects):
        """Write found.tsv as the search would."""
        fields = {"commit": "a" * 40, "share": 1.0, "stars": 2, "forks": 0, "created": "2026-12-20T00:00:00Z", "pushed": "2026-12-30T00:00:00Z", "description": ""}
        lines = ["repo\t" + "\t".join(fields), *("\t".join(map(str, [name, *{**fields, **more}.values()])) for name, more in projects)]
        (self.dir / "found.tsv").write_text("\n".join(lines) + "\n", encoding="utf-8")

    def test_found_is_not_created(self):
        """A project that a wider search finds is on the map, but it isn't growth."""
        self.run_it([repo("a/chess")])
        self.keep(("b/older", {"created": "2026-12-25T00:00:00Z"}), ("b/ancient", {"created": "2019-01-01T00:00:00Z"}), ("b/new", {"created": "2027-01-02T00:00:00Z"}))
        result = self.run_it([repo("a/chess"), repo("a/tetris", created="2027-01-03T00:00:00Z"), repo("a/json", created="2026-12-31T08:00:00Z")], "2027-01-04T09:00:00Z")
        self.assertEqual(result.returncode, 0, result.stderr)
        first, second = self.history()
        self.assertEqual([first[k] for k in ("projects", "hours", "created", "found", "partly")], ["1", "46500", "", "", "0"])
        self.assertEqual([second[k] for k in ("projects", "hours", "created", "found", "partly")], ["6", "56100", "2", "3", "0"])
        page = (self.dir / "TRACKER.md").read_text(encoding="utf-8")
        self.assertIn("2 of them were created since 2026-12-31. We also found 3 older ones", page)
        self.assertIn("Projects created in the last 7 days: 3.", page)

    def test_a_history_without_the_new_columns(self):
        refresh = load(self.dir)
        (self.dir / "history.tsv").write_text("\t".join(["date", "projects", *refresh.REGIONS]) + "\n2026-12-31\t1" + "\t0" * 9 + "\n", encoding="utf-8")
        (self.dir / "projects.txt").write_text("7\t0\t1\ta/chess\n", encoding="utf-8")
        (self.dir / "hours.txt").write_text("46532\n", encoding="utf-8")
        result = self.run_it([repo("a/chess")], "2027-01-04T09:00:00Z")
        self.assertEqual(result.returncode, 0, result.stderr)
        first, second = self.history()
        self.assertEqual((first["hours"], first["created"], first["found"]), ("46532", "", ""))
        self.assertEqual((second["created"], second["found"]), ("0", "0"))

    def test_partly_blood(self):
        """Less than half Blood: in a file of their own, and not in the count."""
        self.keep(("b/third", {"share": 0.333, "stars": 50, "description": "a chess <b>game</b>"}), ("b/known", {"share": 1.0}), ("b/unusable", {"share": ""}))
        result = self.run_it([repo("a/chess"), repo("a/half", share=0.5), repo("a/almost", share=0.499, created="2020-01-01T00:00:00Z"), repo("a/tenth", share=0.1, description="two\tlines\n"),
                              repo("a/less", share=0.0999), {**repo("a/speck", share=0), "bloodBytes": 7}, {**repo("a/zero", share=0), "bloodBytes": 0}, repo("B/Known", share=0.2), repo("a/later", share=0.2, created="2027-01-01T00:00:00Z")])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual({r[3] for r in self.rows()}, {"a/chess", "a/half"})
        rows = [line.split("\t") for line in (self.dir / "partly.txt").read_text(encoding="utf-8").splitlines()]
        # Blood Watch's share counts if both have one
        self.assertEqual([r[1:] for r in rows], [["0", "1", "a/almost", "49", "", "Other"], ["19200", "1", "B/Known", "20", "", "Other"], ["19200", "1", "a/less", "9.9", "", "Other"], ["19200", "1", "a/speck", "0.1", "", "Other"],
                                                   ["19200", "1", "a/tenth", "10", "two lines", "Other"], ["19200", "50", "b/third", "33", "a chess <b>game</b>", rows[5][6]]])
        last = self.history()[0]
        self.assertEqual((rows[5][0], last["projects"], last["partly"], last["little"]), ("7", "2", "4", "2"))
        self.assertIn("Another 4 projects that are 10% to 50% Blood, and 2 with less, aren't counted", (self.dir / "TRACKER.md").read_text(encoding="utf-8"))

    def test_a_partly_blood_project_on_our_list_is_counted_once(self):
        rows = self.ours([("Learning", "a/little")], {"a/little": {}}, [repo("a/chess"), repo("a/little", share=0.3)])
        self.assertEqual(set(rows), {"a/chess", "a/little"})
        folder = self.dir / "map"
        self.assertIn("\ta/little\t30\t", (folder / "partly.txt").read_text(encoding="utf-8"))
        self.assertTrue((folder / "history.tsv").read_text(encoding="utf-8").endswith("\t0\t0\n"))

    def test_a_renamed_letter_case_is_the_same_project(self):
        self.run_it([repo("a/New", 5, description="a chess game")])
        self.run_it([repo("A/new", 9, description="json parser library")], "2027-01-04T09:00:00Z")
        self.assertEqual([(r[0], r[3]) for r in self.rows()], [("7", "A/new")])
        self.assertIn("| Games | +4 |", (self.dir / "TRACKER.md").read_text(encoding="utf-8"))

    def test_stars_the_renderer_cannot_draw_are_skipped(self):
        self.run_it([repo("a/huge", 2**63), repo("a/over", 10_000_001), repo("a/negative", -1), repo("a/text", "5"), repo("a/none", None), repo("a/good", 0), repo("a/most", 10_000_000)])
        self.assertEqual([r[3] for r in self.rows()], ["a/good", "a/most"])

    def test_a_bad_record_does_not_stop_the_update(self):
        good = repo("a/chess", 5)
        bad = [None, "text", {}, repo(None), repo(7), repo("a/x", created="soon"), repo("a/x", created=None), repo("a/x", created="2026-12-20T00:00:00"), repo("a/x", share="1"), repo("a/x", share=float("nan")), repo("a/x", share=True), repo("a/x", share=2), repo("a/x", share=-1)]
        bad += [{k: v for k, v in good.items() if k != gone} for gone in ("name", "stars", "bloodShare", "createdAt")]
        listed = [None, "text", {}, {"repo": "broken", "category": "Games"}, {"repo": None, "category": "Games"}, {"repo": 7, "category": "Games"}, {"repo": "a/y"}, {"repo": "a/y", "category": ["Games"]},
                  {"repo": "a/z", "category": "Games", "description": 7}]
        result = self.run_it(bad + [good, repo("A/Chess", 9), repo("a/plain", description=None), repo("a/number", description=7)], catalog={"entries": listed + CATALOG["entries"]})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([(r[2], r[3]) for r in self.rows()], [("5", "a/chess"), ("1", "a/number"), ("1", "a/plain")])

    def test_a_bad_record_does_not_change_a_guess(self):
        repos = [repo("a/chess", share=0.1, description="rook"), repo("a/json"), repo("a/new", description="rook")]
        for extra in [], [repo("a/chess", stars=-1, description="nothing")], [repo("a/json", stars=-1, description="rook rook_rook")]:
            for path in ("projects.txt", "history.tsv"):
                (self.dir / path).unlink(missing_ok=True)
            self.run_it(extra + repos + extra)
            self.assertEqual({r[3]: r[0] for r in self.rows()}, {"a/json": "2", "a/new": "7"})

    def test_refuses_a_download_with_nothing_usable(self):
        for repos, catalog in ([repo("a/chess")], {"entries": [{"repo": "broken", "category": "Games"}]}), ([repo("broken")], CATALOG):
            result = self.run_it(repos, catalog=catalog)
            self.assertIn("no usable projects", result.stderr)
            self.assertFalse((self.dir / "projects.txt").exists())

    def test_the_stars_of_the_language(self):
        good = [{"at": "2026-12-12T01:00:00Z", "stars": 1}, {"at": "2026-12-13T00:00:00Z", "stars": 1401}, {"at": "2026-12-31T09:00:00Z", "stars": 1400}]
        self.assertEqual(self.run_it([repo("a/chess")], starHistory=good).returncode, 0)
        self.assertEqual((self.dir / "stars.txt").read_text(), "100\t1\n2400\t1401\n46500\t1400\n")
        late = {"at": "2026-12-31T09:00:01Z", "stars": 9}
        for bad in None, [], "text", good[:1], good[:2], good[::-1], [{"at": "2026-12-31T08:00:00Z", "stars": 9}, good[2]], [*good, late], [*good, None], [{"at": "soon", "stars": 1}, *good], [{"at": "2026-12-12T00:30:00", "stars": 1}, *good], [{"at": "2026-12-12T00:30:00Z", "stars": 0}, *good], [{"at": "2026-12-12T00:30:00Z", "stars": True}, *good]:
            (self.dir / "history.tsv").unlink()
            result = self.run_it([repo("a/chess")], starHistory=bad)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("stars.txt stays as it is", result.stdout)
            self.assertEqual((self.dir / "stars.txt").read_text(), "100\t1\n2400\t1401\n46500\t1400\n")

    def test_subcategories(self):
        games = {"entries": [*CATALOG["entries"], *({"repo": f"a/{n}", "category": "Games"} for n in ("other", "both", "bloodtris", "moved", "plain"))]}
        repos = [repo("a/chess"), repo("a/tetris"), repo("a/json", description="chess"), repo("a/other", description="<b>evil</b> game"),
                 repo("a/both", description="Falling blocks, with a chess board game mode"), repo("a/bloodtris"), repo("A/Moved", description="chess"), repo("a/plain", description="(chess) https://x.example/chess")]
        self.divide("Games\tBoard games\tchess, board game", "Games\tBlocks\tfalling block, *tris, a/moved")
        result = self.run_it(repos, catalog=games)
        self.assertEqual(result.returncode, 0, result.stderr)
        expected = {"a/chess": "Board games", "a/tetris": "Blocks", "a/json": "", "a/other": "Other", "a/both": "Board games", "a/bloodtris": "Blocks", "A/Moved": "Blocks", "a/plain": "Other"}
        self.assertEqual(self.sorting(), expected)
        self.assertNotIn("evil", (self.dir / "sorted.txt").read_text(encoding="utf-8") + result.stdout)

        # --sort applies a change to the projects on the map and touches nothing else
        before = {p.name: p.read_bytes() for p in self.dir.iterdir() if p.is_file() and p.name != "sorted.txt"}
        (self.dir / "w.json").write_text(json.dumps({"capturedAt": "2027-02-01T00:00:00Z", "repos": [*repos[1:], repo("a/new")]}), encoding="utf-8")
        self.divide("Games\tClassics\tchess, tetris")
        again = subprocess.run([sys.executable, "refresh.py", "--sort", "w.json", "c.json"], cwd=self.dir, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(again.returncode, 0, again.stderr)
        self.assertEqual({k for k, v in self.sorting().items() if v == "Classics"}, {"a/chess", "a/tetris", "a/both", "A/Moved"})
        for name in before.keys() - {"w.json", "subcategories.tsv"}:
            self.assertEqual((self.dir / name).read_bytes(), before[name], name)

    def test_sorting_again_also_does_the_partly_blood(self):
        self.divide("Games\tBoard games\tchess")
        games = {"entries": [*CATALOG["entries"], *({"repo": f"a/{n}", "category": "Games"} for n in ("one", "two"))]}
        repos = [repo("a/plain"), {**repo("a/one", description="chess"), "bloodShare": 0.2}, {**repo("a/two", description="a wallet"), "bloodShare": 0.05}]
        self.assertEqual(self.run_it(repos, catalog=games).returncode, 0)
        before = [line.split("\t") for line in (self.dir / "partly.txt").read_text(encoding="utf-8").splitlines()]
        self.assertEqual({r[3]: r[6] for r in before}, {"a/one": "Board games", "a/two": "Other"})
        # Blood Watch doesn't have the second one now, so its description in the file is used
        (self.dir / "w.json").write_text(json.dumps({"capturedAt": "2027-02-01T00:00:00Z", "repos": repos[:2]}), encoding="utf-8")
        self.divide("Games\tBoard games\tchess", "Games\tCrypto\twallet")
        again = subprocess.run([sys.executable, "refresh.py", "--sort", "w.json", "c.json"], cwd=self.dir, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(again.returncode, 0, again.stderr)
        after = [line.split("\t") for line in (self.dir / "partly.txt").read_text(encoding="utf-8").splitlines()]
        self.assertEqual([r[:6] for r in after], [r[:6] for r in before])
        self.assertEqual({r[3]: r[6] for r in after}, {"a/one": "Board games", "a/two": "Crypto"})

    def test_a_bad_subcategories_file_stops_the_update_before_it_writes(self):
        for lines in (["Game\tBoard\tchess"], ["Games\tBoard"], ["Games\t<b>\tchess"], ["Games\tAll\tchess"], ["Games\tBoard\tche$$"], ["Games\tBoard\t*"], ["Games\tOther\tchess"],
                      ["Games\tBoard games\tchess", "Games\tBoard-games\tgo"], ["Games\tBoard\ta/x", "Games\tBlocks\tA/X"]):
            self.divide(*lines)
            result = self.run_it([repo("a/chess")])
            self.assertIn("subcategories.tsv", result.stderr, lines)
            self.assertNotIn("Traceback", result.stderr, lines)
            self.assertFalse((self.dir / "projects.txt").exists() or (self.dir / "TRACKER.md").exists())

    def test_a_hostile_description_does_not_stall_the_sorting(self):
        refresh = load(HERE)
        groups = refresh.load_subcategories()[2]
        start = time.perf_counter()
        for text in ("(" * 1_000_000, "(a" * 500_000, "http" * 250_000, "a " * 500_000, "a" * 1_000_000):
            refresh.subcategory("a/b", [text, text], groups)
        self.assertLess(time.perf_counter() - start, 5)

    def test_the_real_subcategories(self):
        refresh = load(HERE)
        groups = refresh.load_subcategories()
        for names in groups.values():
            self.assertGreater(len(names), 1)
        # sorted.txt fits the projects on the map, and the sum is the one the renderer writes
        projects = (HERE / "projects.txt").read_text(encoding="utf-8")
        first, *names = (HERE / "sorted.txt").read_text(encoding="utf-8").split("\n")[:-1]
        self.assertEqual(int(first), refresh.checksum(projects))
        self.assertEqual(first, (HERE / "vessels.txt").read_text(encoding="utf-8").split("\n")[0].split()[4])
        self.assertEqual(len(names), len(projects.splitlines()))

    def test_descriptions(self):
        """One line for each project, in the order of projects.txt, and nothing that hides or turns text."""
        said = {"a/plain": "A <b>chess</b> game", "a/lines": " two\nlines\tand\u2028a tab ", "a/turned": "safe\u202egnp.exe\u200b\x07", "a/emoji": "\U0001f469\u200d\U0001f4bb tools", "a/none": None, "a/long": "x" * 5000}
        self.assertEqual(self.run_it([repo(name, description=text) for name, text in said.items()]).returncode, 0)

        def read():
            first, *texts = (self.dir / "about.txt").read_text(encoding="utf-8").split("\n")[:-1]
            self.assertEqual(int(first), load(self.dir).checksum((self.dir / "projects.txt").read_text(encoding="utf-8")))
            self.assertEqual(len(texts), len(self.rows()))
            return {r[3]: text for r, text in zip(self.rows(), texts)}

        self.assertEqual(read(), {"a/plain": "A <b>chess</b> game", "a/lines": "two lines and a tab", "a/turned": "safegnp.exe", "a/emoji": "\U0001f469\u200d\U0001f4bb tools",
                                  "a/none": "", "a/long": "x" * 349 + "\u2026"})
        # --about writes the same file again and no other
        weekly = (self.dir / "about.txt").read_bytes()
        (self.dir / "about.txt").unlink()
        before = {p.name: p.read_bytes() for p in self.dir.iterdir() if p.is_file()}
        result = subprocess.run([sys.executable, "refresh.py", "--about", "w.json", "c.json"], cwd=self.dir, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual((result.returncode, result.stdout), (0, "5 projects have a description\n"), result.stderr)
        self.assertEqual((self.dir / "about.txt").read_bytes(), weekly)
        self.assertEqual({p.name: p.read_bytes() for p in self.dir.iterdir() if p.is_file() and p.name != "about.txt"}, before)

    def test_the_real_descriptions(self):
        first, *texts = (HERE / "about.txt").read_text(encoding="utf-8").split("\n")[:-1]
        projects = (HERE / "projects.txt").read_text(encoding="utf-8")
        self.assertEqual((int(first), len(texts)), (load(self.dir).checksum(projects), len(projects.splitlines())))

    def test_dates_are_in_utc(self):
        result = self.run_it([repo("a/chess")], "2027-01-04T00:30:00+02:00")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("**1 projects on 3 January 2027.**", (self.dir / "TRACKER.md").read_text(encoding="utf-8"))
        self.assertTrue((self.dir / "history.tsv").read_text(encoding="utf-8").splitlines()[1].startswith("2027-01-03\t"))
        self.assertEqual((self.dir / "hours.txt").read_text(), "55050\n")
        self.assertEqual(self.run_it([repo("a/chess")], "2027-01-04T00:10:00Z").returncode, 0)
        self.assertEqual(self.run_it([repo("a/chess")], "2027-01-05T23:59:59Z").returncode, 0)
        self.assertEqual((self.dir / "hours.txt").read_text(), "59999\n")
        self.assertIn("no time zone", self.run_it([repo("a/chess")], "2027-01-06T00:10:00").stderr)

    def test_a_download_must_be_recent(self):
        refresh = load(self.dir)
        watch = {"capturedAt": "2026-12-31T09:00:00Z", "repos": [repo("a/chess")]}
        captured = datetime.datetime(2026, 12, 31, 9, tzinfo=datetime.timezone.utc)
        limit = captured + datetime.timedelta(days=3)

        def run_at(now):
            with mock.patch.object(refresh, "download", side_effect=lambda url, data=None: watch if url == refresh.WATCH else CATALOG), \
                 mock.patch.object(refresh.find, "find", side_effect=lambda send, kept, known, now: (kept, 3)), \
                 mock.patch.object(refresh, "clock", return_value=now), mock.patch.object(sys, "argv", ["refresh.py"]), \
                 contextlib.redirect_stdout(io.StringIO()):
                refresh.main()

        with self.assertRaisesRegex(SystemExit, "too old"):
            run_at(limit + datetime.timedelta(seconds=1))
        with self.assertRaisesRegex(SystemExit, "in the future"):
            run_at(captured - datetime.timedelta(hours=1, seconds=1))
        self.assertFalse((self.dir / "projects.txt").exists())
        self.assertFalse((self.dir / "history.tsv").exists())
        run_at(limit)
        self.assertEqual([r[3] for r in self.rows()], ["a/chess"])
        # The search above left questions open, and the page says so
        self.assertIn("GitHub didn't answer all of our questions", (self.dir / "TRACKER.md").read_text(encoding="utf-8"))

    def test_refuses_a_bad_download_a_second_run_and_older_data(self):
        self.run_it([repo(f"a/p{i}") for i in range(10)])
        before = (self.dir / "projects.txt").read_bytes()
        for repos, at in ([repo("a/p1")], "2027-01-04T09:00:00Z"), ([repo(f"a/p{i}") for i in range(10)], "2026-12-31T20:00:00Z"), ([repo(f"a/p{i}") for i in range(10)], "2026-12-30T09:00:00Z"):
            self.assertNotEqual(self.run_it(repos, at).returncode, 0)
            self.assertEqual((self.dir / "projects.txt").read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
