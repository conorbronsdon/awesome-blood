#!/usr/bin/env python3
"""Tests for find.py, with a GitHub that is made up. None of them goes online."""
import contextlib
import datetime
import email.message
import http.client
import io
import re
import tempfile
import threading
import unittest
import urllib.error
from pathlib import Path

import find

NOW = datetime.datetime(2026, 12, 14, 6, tzinfo=datetime.timezone.utc)


def error(code, text="", **headers):
    message = email.message.Message()
    for name, value in headers.items():
        message[name.replace("_", "-")] = value
    return urllib.error.HTTPError("https://api.github.com/", code, "no", message, io.BytesIO(text.encode()))


class Fake:
    """Answers as GitHub does. A repository is found by every question that covers its day."""

    def __init__(self, *repos, trees=None):
        self.repos, self.trees, self.asked, self.lock = {r["nameWithOwner"]: r for r in repos}, trees or {}, [], threading.Lock()
        self.hidden, self.down, self.manifests = set(), False, {}
        self.missing, self.long, self.most, self.left = set(), set(), 0, None

    def __call__(self, url, data=None):
        with self.lock:
            self.asked.append(url if data is None else data.get("variables", {}).get("q", "names"))
        if self.down:
            raise error(502)
        if "/search/code" in url:
            page, kind, low, high = re.search(r"&page=(\d+)&q=filename%3A([a-z.]+)%20size%3A(\d+)\.\.(\d+)$", url).groups()
            there = [n for n, size in self.manifests.items() if int(low) <= size <= int(high) and kind == "package.blood"]
            at = int(page) * 100 - 100
            return {"total_count": len(there), "items": [{"name": "package.blood", "repository": {"full_name": re.sub("#.*", "", n), "fork": False}} for n in there[:1000][at:at + 100]]}
        if data is None and url.split("/git/")[0].split("repos/")[1] in self.missing:
            raise error(404)
        if data is None:
            name = re.search("repos/([^/]+/[^/]+)/", url)[1]
            return {"truncated": name in self.long, "tree": self.trees.get(name, [])}
        if "variables" not in data:
            if self.most and data["query"].count("repository(") > self.most:
                raise error(502)
            names = [f"{a}/{b}" for a, b in re.findall(r'owner: "([^"]+)", name: "([^"]+)"', data["query"])]
            there = {f"r{i}": self.repos.get(n) for i, n in enumerate(names)}
            return {"data": {"rateLimit": {"remaining": 900}, **there}, "errors": [{"type": "NOT_FOUND", "path": [k]} for k, v in there.items() if v is None]}
        start, end = re.search(r"created:(\S+)\.\.(\S+)", data["variables"]["q"]).groups()
        found = [r for n, r in sorted(self.repos.items()) if start <= r["createdAt"] <= end and n not in self.hidden]
        at, many = int(data["variables"]["after"] or 0), data["variables"]["many"]
        if self.left is not None:
            self.left -= 1
        return {"data": {"rateLimit": {"remaining": 900 if self.left is None else self.left}, "search": {"repositoryCount": len(found), "pageInfo": {"hasNextPage": at + many < len(found), "endCursor": str(at + many)}, "nodes": [{"nameWithOwner": r["nameWithOwner"]} for r in found[at:at + many]]}}}


def repo(name, other=100, commit="a", **more):
    return {"nameWithOwner": name, "isFork": False, "isPrivate": False, "createdAt": "2026-12-13T10:00:00Z", "pushedAt": "2026-12-13T11:00:00Z", "stargazerCount": 1, "forkCount": 0, "description": "x",
            "languages": {"totalSize": other}, "defaultBranchRef": {"target": {"oid": commit * 40}}, "package": {"__typename": "Blob"}, "workspace": None, **more}


def files(*sizes):
    return [{"path": path, "type": "blob", "mode": "100644", "size": size} for path, size in sizes]


def run(github, kept=None, known=(), **more):
    with contextlib.redirect_stdout(io.StringIO()) as said:
        found, failed = find.find(github, kept or {}, set(known), NOW, wait=lambda seconds: None, **more)
    assert bool(failed) == ("without an answer" in said.getvalue())
    return found, said.getvalue()


class Find(unittest.TestCase):
    def test_what_counts(self):
        github = Fake(repo("a/Half"), repo("a/old", createdAt="2015-01-01T00:00:00Z"), repo("a/pure", other=0), repo("a/fork", isFork=True), repo("a/private", isPrivate=True), repo("a/none", package=None),
                      repo("a/space", package=None, workspace={"__typename": "Blob"}), repo("a/empty", defaultBranchRef=None), repo("anomalyco/blood"), repo("a/watched"),
                      trees={"a/Half": files(("src/main.blood", 100), ("main.c", 9999)), "a/old": files(("a.blood", 300)), "a/space": files(("a.blood", 25))})
        found, said = run(github, known=["a/watched"])
        self.assertEqual({k: p["share"] for k, p in found.items()}, {"a/half": 0.5, "a/old": 0.75, "a/pure": 1.0, "a/space": 0.2})
        # Blood only needs no list of files, and what Blood Watch has isn't asked about
        self.assertEqual(sorted(re.search("repos/(.+)/git", u)[1] for u in github.asked if "/git/" in u), ["a/Half", "a/old", "a/space"])
        self.assertIn("4 projects that Blood Watch doesn't have", said)

    def test_a_little_blood_in_a_folder(self):
        github = Fake(repo("a/big", other=10**6, package=None), repo("a/speck", other=10**9, package=None), repo("a/words", package=None), repo("a/pure", other=0, package=None),
                      trees={"a/big": files(("tools/x/package.blood", 100), ("tools/x/a.blood", 19900)), "a/speck": files(("x/package.blood", 9))})
        github.manifests, github.hidden = {"a/big": 100, "a/speck": 9, "a/pure": 300}, {"a/big", "a/speck", "a/pure"}
        found, _ = run(github)
        # The smallest share is still some. One with no other language is all Blood.
        self.assertEqual({k: p["share"] for k, p in found.items()}, {"a/big": 0.02, "a/speck": 0.001, "a/pure": 1.0})
        # Next time it's known, even if that search doesn't get to it
        github.manifests = {}
        again, _ = run(github, kept=found)
        self.assertEqual(again, {k: {**p, "blood": False} for k, p in found.items()})

    def test_the_walk_finds_every_size_once(self):
        for start in find.STARTS:
            github = Fake()
            github.manifests = {f"a/p{i}#": i % 700 for i in range(6000)} | {f"b/p{i}#": 42 for i in range(900)} | {"c/last": find.BIGGEST}
            with contextlib.redirect_stdout(io.StringIO()):
                names, missed = find.walk(find.GitHub(github, wait=lambda s: None), start)
            self.assertEqual((len(names), missed), (6901, 0), start)
            self.assertLess(len(github.asked), 160)

    def test_a_token_that_may_not_search_code(self):
        """It's the same every week, so it's said in the log and isn't a question without an answer."""
        for refusal in (lambda: error(401), lambda: error(403, x_ratelimit_remaining="9")):
            github = Fake(repo("a/x", other=0))

            def send(url, data=None):
                if "/search/code" in url:
                    raise refusal()
                return github(url, data)
            found, said = run(send)
            self.assertEqual(set(found), {"a/x"})
            self.assertIn("isn't open to this token", said)
            self.assertNotIn("without an answer", said)

    def test_a_code_search_that_fails_is_counted(self):
        for refusal in (lambda: error(502), lambda: error(403, retry_after="5"), lambda: error(403, x_ratelimit_remaining="0")):
            github = Fake(repo("a/x", other=0))

            def send(url, data=None):
                if "/search/code" in url:
                    raise refusal()
                return github(url, data)
            found, said = run(send)
            self.assertEqual(set(found), {"a/x"})
            self.assertIn("1 questions without an answer", said)

    def test_only_a_refusal_every_time_is_closed(self):
        bare, limit = lambda: error(403, x_ratelimit_remaining="9"), lambda: error(403, "You have exceeded a secondary rate limit.", x_ratelimit_remaining="9")
        for answers, closed in (([bare] * 3, True), ([lambda: error(401)], True), ([limit] * 3, False), ([lambda: error(502), lambda: error(403, retry_after="5"), bare], False), ([bare, bare, lambda: error(502)], False)):
            left = [make() for make in answers]

            def send(url, data=None):
                raise left.pop(0)
            with self.assertRaises(find.Silent) as caught:
                find.GitHub(send, lambda seconds: None).ask("x", tries=3)
            self.assertEqual((type(caught.exception) is find.Closed, left), (closed, []))

    def test_one_refusal_at_the_end_of_the_time_is_not_closed(self):
        at = [0]

        def send(url, data=None):
            at[0] += 100
            raise error(403, x_ratelimit_remaining="9")
        github = find.GitHub(send, lambda seconds: None, lambda: at[0], 60)
        for kind in find.Silent, find.Late:
            with self.assertRaises(find.Silent) as caught:
                github.ask("x")
            self.assertIs(type(caught.exception), kind)

    def test_a_code_search_that_stops_halfway_is_counted(self):
        for refusal in (lambda: error(502), lambda: error(403, x_ratelimit_remaining="9"), lambda: error(422)):
            github, asked = Fake(), []
            github.manifests = {f"a/p{i}": i for i in range(5000)}

            def send(url, data=None):
                asked.append(url)
                if len(asked) > 4:
                    raise refusal()
                return github(url, data)
            with contextlib.redirect_stdout(io.StringIO()):
                names, missed = find.walk(find.GitHub(send, lambda seconds: None))
            self.assertTrue(names)
            self.assertEqual(missed, 1)

    def test_a_second_with_too_many_is_counted(self):
        found, said = run(Fake(*(repo(f"a/p{i:04}", other=0) for i in range(1200))))
        self.assertEqual(len(found), 1000)
        self.assertIn("without an answer", said)

    def test_a_dropped_connection_is_asked_again(self):
        github, dropped = Fake(repo("a/x"), trees={"a/x": files(("a.blood", 300))}), set()

        def send(url, data=None):
            # Each question fails once
            key = (url, str(data))
            if key not in dropped:
                dropped.add(key)
                raise http.client.IncompleteRead(b"half")
            return github(url, data)
        found, said = run(send)
        self.assertEqual(found["a/x"]["share"], 0.75)
        self.assertNotIn("without an answer", said)

    def test_a_size_with_too_many_files_is_counted(self):
        github = Fake()
        github.manifests = {f"a/p{i}": 42 for i in range(1100)}
        with contextlib.redirect_stdout(io.StringIO()) as said:
            names, missed = find.walk(find.GitHub(github, wait=lambda s: None))
        self.assertEqual((len(names), missed), (1000, 1))
        self.assertIn("not all package.blood files of 42 to 42 bytes", said.getvalue())

    def test_four_weeks_get_to_every_size(self):
        """Each run has 18 minutes for a part of it. The sizes are spread as on GitHub."""
        sizes = [(16, 48, 735), (48, 128, 5980), (128, 320, 9800), (320, 768, 9900), (768, 20000, 5300)]
        manifests = {f"a/p{low}-{i}": low + i % (high - low) for low, high, many in sizes for i in range(many)}
        seen, spaces = set(), 0
        for start in find.STARTS:
            at, github = [0], Fake()
            github.manifests = manifests
            def wait(seconds):
                at[0] += seconds + 0.7
            with contextlib.redirect_stdout(io.StringIO()):
                names, _ = find.walk(find.GitHub(github, wait, lambda: at[0], find.WALK), start)
            seen |= set(names)
            spaces += any("workspace.blood" in url for url in github.asked)
        self.assertEqual((len(seen), spaces), (len(manifests), 1))

    def test_the_walk_stops_in_time_and_keeps_what_it_has(self):
        at, github = [0], Fake()
        github.manifests = {f"a/p{i}#": i for i in range(5000)}
        def wait(seconds):
            at[0] += seconds
        with contextlib.redirect_stdout(io.StringIO()) as said:
            names, missed = find.walk(find.GitHub(github, wait, lambda: at[0], 60))
        self.assertTrue(0 < len(names) < 5000)
        self.assertIn("its time was over at package.blood files of", said.getvalue())
        self.assertEqual(missed, 0)

    def test_the_share_is_measured_as_blood_watch_does(self):
        tree = files(("package.blood", 10), ("src/a.blood", 20), ("vendor/b.blood", 30), ("node_modules/x/c.blood", 1000), ("Target/d.blood", 1000), (".blood/e.blood", 1000), ("x/.blood", 1000), ("blood", 1000), ("f.blood.txt", 1000))
        tree += [{"path": "link.blood", "type": "blob", "mode": "120000", "size": 1000}, {"path": "folder.blood", "type": "tree"}]
        found, _ = run(Fake(repo("a/x", other=140), trees={"a/x": tree}))
        self.assertEqual(found["a/x"]["share"], 0.3)

    def test_a_day_with_too_many_is_divided(self):
        many = [repo(f"a/p{i:04}", other=0, createdAt=f"2026-12-13T{i % 24:02}:{i % 60:02}:00Z") for i in range(2500)]
        found, said = run(Fake(*many))
        self.assertEqual(len(found), 2500)
        self.assertNotIn("without an answer", said)

    def test_the_windows_cover_every_second_once(self):
        for words in find.NEW:
            spans = sorted((a, b) for w, a, b in find.windows(NOW) if w == words)
            self.assertEqual((spans[0][0], spans[-1][1]), (find.FIRST if words in find.OLD else find.SINCE, NOW))
            self.assertTrue(all(b + find.SECOND == c for (_, b), (c, _) in zip(spans, spans[1:])))

    def test_older_days_take_turns(self):
        for weeks in (6, 30):
            first = NOW + datetime.timedelta(weeks=weeks)
            runs = [list(find.windows(first + datetime.timedelta(weeks=w))) for w in range(4)]
            for run in runs:
                starts = [a for w, a, _ in run if w == "blood in:name"]
                # Today is the first, then the two weeks before it, and no day is there twice
                self.assertEqual([a.date() for a in starts[:15]], [(run[0][2] - datetime.timedelta(days=n)).date() for n in range(15)])
                self.assertEqual(len(starts), len(set(starts)))
            days = {a.date() for run in runs for w, a, _ in run if w == "blood in:name"}
            self.assertTrue(all((find.SINCE + datetime.timedelta(days=n)).date() in days for n in range((first - find.SINCE).days + 1)))
            self.assertLess(len(runs[0]), 6 * (15 + 2 + weeks * 7 // 4 + 2))

    def test_only_what_changed_is_measured_again(self):
        trees = {f"a/{n}": files(("a.blood", 100)) for n in ("same", "near", "far", "new")}
        before, _ = run(Fake(repo("a/same"), repo("a/near"), repo("a/far", other=1), trees=trees))
        self.assertEqual((before["a/near"]["share"], before["a/far"]["share"]), (0.5, 0.99))
        github = Fake(repo("a/same", other=300, stargazerCount=7), repo("a/near", other=300, commit="b"), repo("a/far", other=300, commit="b"), repo("a/new", other=300), trees=trees)
        # Two requests: first the new one, then the one nearest to half
        after, said = run(github, before, trees=2)
        self.assertEqual({k: (p["share"], p["commit"][0]) for k, p in after.items()}, {"a/same": (0.5, "a"), "a/near": (0.25, "b"), "a/far": (0.99, "a"), "a/new": (0.25, "a")})
        self.assertEqual(after["a/same"]["stars"], 7)
        # A new one that there was no request for isn't in the file, so that it's new again the next time
        found, said = run(github, before, trees=0)
        self.assertNotIn("a/new", found)
        self.assertIn("1 new ones left", said)

    def test_when_github_is_down_everything_stays(self):
        github = Fake(repo("a/x", other=0), repo("a/y", other=0))
        before, _ = run(github)
        github.down = True
        after, said = run(github, dict(before))
        self.assertEqual(find.text(after), find.text(before))
        self.assertIn("without an answer", said)

    def test_a_list_of_files_that_is_not_there_is_asked_again(self):
        """A passing 404 must not take a project off the map, or keep a new one off it."""
        github = Fake(repo("a/x"), trees={"a/x": files(("a.blood", 300))})
        before, _ = run(github)
        github.repos["a/x"], github.repos["a/new"] = repo("a/x", commit="b"), repo("a/new")
        github.trees = {"a/x": files(("a.blood", 100)), "a/new": files(("a.blood", 100))}
        github.missing = {"a/x", "a/new"}
        during, said = run(github, before)
        self.assertEqual({k: (p["share"], p["commit"][0]) for k, p in during.items()}, {"a/x": (0.75, "a")})
        self.assertIn("2 questions without an answer", said)
        github.missing = set()
        after, _ = run(github, during)
        self.assertEqual({k: (p["share"], p["commit"][0]) for k, p in after.items()}, {"a/x": (0.5, "b"), "a/new": (0.5, "a")})

    def test_too_many_files_keep_the_share(self):
        github = Fake(repo("a/x"), trees={"a/x": files(("a.blood", 300))})
        before, _ = run(github)
        github.repos["a/x"], github.repos["a/new"], github.long = repo("a/x", commit="b"), repo("a/new"), {"a/x", "a/new"}
        after, _ = run(github, before)
        self.assertEqual({k: (p["share"], p["commit"][0]) for k, p in after.items()}, {"a/x": (0.75, "b"), "a/new": ("", "a")})

    def test_a_group_that_fails_is_divided(self):
        github = Fake(*(repo(f"a/p{i}", other=0) for i in range(60)))
        github.most = 7
        found, said = run(github)
        self.assertEqual(len(found), 60)
        self.assertNotIn("without an answer", said)

    def test_the_budget_ends_in_the_search(self):
        """The newest days come first, and those we have are still looked up."""
        github = Fake(repo("a/kept", other=0, stars=1))
        before, _ = run(github)
        github.repos = {"a/kept": repo("a/kept", other=0, stargazerCount=9), "a/today": repo("a/today", other=0, createdAt="2026-12-14T01:00:00Z"), "a/old": repo("a/old", other=0, createdAt="2015-01-01T00:00:00Z")}
        github.hidden, github.left = {"a/kept"}, 311
        found, said = run(github, before)
        self.assertIn("without an answer", said)
        self.assertEqual({k: p["stars"] for k, p in found.items()}, {"a/kept": 9, "a/today": 1})

    def test_a_project_the_search_does_not_show(self):
        github = Fake(repo("a/topic", other=0), repo("a/gone", other=0), repo("a/before", other=0), repo("a/left", other=0))
        before, _ = run(github)
        del github.repos["a/gone"]
        github.repos["a/before"] = repo("A/After", other=0)
        github.repos["a/left"] = repo("a/left", package=None)
        github.hidden = {"a/topic", "a/before", "A/After", "a/left"}
        after, _ = run(github, before)
        self.assertEqual({p["repo"] for p in after.values()}, {"a/topic", "A/After", "a/left"})

    def test_waits_and_gives_up(self):
        waits, answers = [], [error(429, retry_after="7"), error(502), {"data": None}, {"ok": 1}]

        def send(url, data=None):
            answer = answers.pop(0)
            if isinstance(answer, Exception):
                raise answer
            return answer
        github = find.GitHub(send, waits.append)
        with self.assertRaises(find.Silent):
            github.ask("x", {}, tries=3)
        self.assertEqual(waits, [7, 2, 4])
        # An error about a repository that is gone is an answer, another one isn't
        answers[:] = [{"data": {"r0": None, "r1": None, "r2": {}}, "errors": [{"type": "NOT_FOUND", "path": ["r0"]}, {"path": ["r1", "languages"]}]}]
        self.assertEqual(github.ask("x", {}), {"r0": None, "r2": {}})
        answers[:] = [error(404)]
        self.assertIsNone(github.ask("x"))
        # Nothing more is asked when the hour's requests are used up
        answers[:] = [error(403, x_ratelimit_remaining="0"), {"ok": 1}]
        for _ in range(2):
            with self.assertRaises(find.Silent):
                github.ask("x")
        self.assertEqual(len(answers), 1)

    def test_found_tsv(self):
        found, _ = run(Fake(repo("a/x", other=0, description="two\tlines\nand \"quotes\""), repo("a/big", other=5), trees={}))
        found["a/big"]["share"] = ""
        text = find.text(found)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "found.tsv"
            self.assertEqual(find.load(path), {})
            path.write_text(text + "a/bad\tshort\n" + "a/worse\t" + "a" * 40 + "\t7\t1\t1\tx\tx\tx\n", encoding="utf-8")
            again = find.load(path)
        self.assertEqual(find.text(again), text)
        self.assertEqual(again["a/x"]["description"], 'two lines and "quotes"')
        self.assertEqual([r["name"] for r in find.as_watch(again)], ["a/x"])


if __name__ == "__main__":
    unittest.main()
