"""Finds Blood projects that Blood Watch doesn't have, with GitHub's own search. refresh.py uses it.

It asks for the topics people give their Blood projects, and for "blood" in the name or description, in slices of time, because
GitHub shows only the first 1,000 answers to a question. It also looks for package.blood and workspace.blood files anywhere in a
repository, because a project with a little Blood often has it in a folder, and doesn't say so. That search is slow, so a run does
a part of it. A project counts if it isn't a fork and has one of those two files. Its share of Blood is measured as Blood Watch
does it: the bytes of its .blood files, of those and the bytes of every other language GitHub sees.

The sizes of the files take one more request for each project, so found.tsv keeps the share with the commit it's from, and a run
measures only as many as GitHub allows: first the new ones, then those that changed and are nearest to one of our limits. The rest
keep the share they had. If GitHub doesn't answer, the projects in found.tsv stay as they are, and the tracker says so.

The days of the last two weeks are searched every time, the newest first. The days before them take turns, a quarter in each week,
so that a run doesn't grow until GitHub stops it.
"""
import concurrent.futures
import csv
import datetime
import http.client
import io
import json
import re
import threading
import time
import unicodedata
import urllib.error
import urllib.parse

GRAPHQL = "https://api.github.com/graphql"
TREE = "https://api.github.com/repos/{}/git/trees/{}?recursive=1"
COLUMNS = ["repo", "commit", "share", "stars", "forks", "created", "pushed", "description"]
SINCE = datetime.datetime(2026, 12, 12, tzinfo=datetime.timezone.utc)
FIRST = datetime.datetime(2008, 1, 1, tzinfo=datetime.timezone.utc)
SECOND = datetime.timedelta(seconds=1)
# An older project counts too, if it's in Blood now. Without one of our topics it has to be changed since, or there are too many.
NEW = ["topic:blood-lang", "topic:blood-language", "topic:bloodlang", "topic:blood", "blood in:name", "blood in:description"]
OLD = ["topic:blood-lang", "topic:blood-language", "topic:bloodlang", "topic:blood pushed:>=2026-12-12", "blood in:name pushed:>=2026-12-12", "blood in:description pushed:>=2026-12-12"]
FIELDS = ("nameWithOwner isFork isPrivate createdAt pushedAt stargazerCount forkCount description languages(first: 1) { totalSize } defaultBranchRef { target { oid } } "
          'package: object(expression: "HEAD:package.blood") { __typename } workspace: object(expression: "HEAD:workspace.blood") { __typename }')
SEARCH = ("query($q: String!, $many: Int!, $after: String) { rateLimit { remaining } search(type: REPOSITORY, query: $q, first: $many, after: $after) "
          "{ repositoryCount pageInfo { hasNextPage endCursor } nodes { ... on Repository { nameWithOwner } } } }")
CODE = "https://api.github.com/search/code?per_page=100&page={}&q={}"
MANIFESTS = {"package.blood", "workspace.blood"}
# GitHub allows 10 of these a minute. Its search leaves out files over 384 KB.
PACE, BIGGEST = 6.5, 384 * 1024
# In seconds, for one run
WALK = 18 * 60
# In bytes. On 1 January 2027, all of it took 58 minutes, and about 15 from each of these to the next.
STARTS = [0, 160, 336, 768]
IGNORED = {".blood", ".git", "node_modules", "target", ".cache", ".wrangler"}
# GitHub lets the weekly job send 1,000 requests of this kind in an hour, and our list needs some of them.
TREES = 800
# In seconds, for all of it
LONGEST = 35 * 60


class Silent(Exception):
    """GitHub gave no usable answer, even after some more tries."""


class Closed(Silent):
    """GitHub doesn't let us ask this."""


class Late(Silent):
    """The time was over before this was asked."""


def is_limit(error):
    """Whether a refusal says that we asked too much. Some say it only in their text."""
    try:
        said = error.read(4096).decode("utf-8", "replace").lower()
    except (OSError, http.client.HTTPException, ValueError, AttributeError):
        said = ""
    return bool(error.code == 429 or error.headers.get("retry-after") or error.headers.get("x-ratelimit-remaining") == "0" or "rate limit" in said or "abuse" in said)


class GitHub:
    """Asks GitHub, waits when it says so, and gives up when the time is over. `send` takes an address and data, and returns the answer."""

    def __init__(self, send, wait=time.sleep, clock=time.monotonic, longest=None):
        self.send, self.wait, self.clock = send, wait, clock
        self.end = clock() + (LONGEST if longest is None else longest)
        self.spent = threading.Event()
        # How many requests to leave for what comes later
        self.reserve = 20

    def ask(self, url, data=None, tries=5):
        refused = 0
        for n in range(tries):
            if self.spent.is_set() or self.clock() > self.end:
                if not n and not self.spent.is_set():
                    raise Late(url)
                break
            pause = 2 ** n
            try:
                answer = self.send(url, data)
                if data is None:
                    return answer
                # A field that is null because of an error isn't an answer, unless the error is that the repository is gone
                found = answer.get("data")
                for e in answer.get("errors") or []:
                    if isinstance(found, dict) and e.get("type") != "NOT_FOUND":
                        found.pop((e.get("path") or [None])[0], None)
                if isinstance(found, dict) and set(found) - {"rateLimit"}:
                    if (found.get("rateLimit") or {}).get("remaining", 1000) < self.reserve:
                        self.spent.set()
                    return found
            except urllib.error.HTTPError as error:
                if error.code in (404, 409, 422, 451):
                    return None
                if error.code == 401:
                    raise Closed(url)
                if error.code in (403, 429):
                    after, reset = error.headers.get("retry-after") or "", error.headers.get("x-ratelimit-reset") or ""
                    pause = min(int(after), 120) if after.isdecimal() else 30 * (n + 1)
                    refused += not is_limit(error)
                    if error.headers.get("x-ratelimit-remaining") == "0":
                        pause = int(reset) - time.time() + 2 if reset.isdecimal() else 3600
                        if pause > 90:
                            self.spent.set()
                            break
                        pause = max(pause, 1)
            except (OSError, http.client.HTTPException, ValueError, AttributeError):
                pass
            self.wait(pause)
        # Only if every try was refused, and none with a word about a limit, it isn't about a limit
        raise Closed(url) if refused == tries else Silent(url)


def stamp(at):
    return f"{at:%Y-%m-%dT%H:%M:%SZ}"


def windows(now):
    """The questions, each with the first and last second it's about."""
    day = datetime.timedelta(days=1)
    today = (now - SINCE).days
    turn = today // 7 % 4
    recent, before = range(today, max(today - 15, -1), -1), range(today - 15, -1, -1)
    for n in recent:
        for words in NEW:
            yield words, SINCE + n * day, min(SINCE + (n + 1) * day - SECOND, now)
    for words in OLD:
        yield words, FIRST, SINCE - SECOND
    for n in before:
        if n % 4 == turn:
            for words in NEW:
                yield words, SINCE + n * day, SINCE + (n + 1) * day - SECOND


def search(github, words, start, end):
    """The names one question finds, the smaller questions to ask instead if there are too many, and whether some are left out."""
    many, after, found, left = 100, None, [], 1000
    while True:
        variables = {"q": f"{words} is:public fork:false created:{stamp(start)}..{stamp(end)}", "many": many, "after": after}
        try:
            answer = github.ask(GRAPHQL, {"query": SEARCH, "variables": variables}, 3 if many > 20 else 5)["search"]
        except Silent:
            # A large page can take GitHub too long
            if many <= 20 or github.spent.is_set() or github.clock() > github.end:
                raise
            many = 20
            continue
        if answer["repositoryCount"] > 1000 and end > start:
            middle = start + (end - start) // 2
            middle = middle.replace(microsecond=0)
            return [], [(words, start, middle), (words, middle + SECOND, end)], False
        found += [r["nameWithOwner"] for r in answer["nodes"] if r]
        left -= many
        if not answer["pageInfo"]["hasNextPage"] or left <= 0:
            return found, [], answer["repositoryCount"] > 1000
        after = answer["pageInfo"]["endCursor"]


def walk(github, start=0):
    """The names of repositories with a manifest anywhere, by the size of that file, until the time is over, and how many questions had no full answer.

    It begins with package.blood files of `start` bytes and ends with the smaller ones, and workspace.blood files are in between.
    """
    names, missed, open_to_us = {}, 0, False
    for kind, low, last in (("package.blood", start, BIGGEST), ("workspace.blood", 0, BIGGEST), ("package.blood", 0, start - 1)):
        wide = 16
        while low <= last:
            high, page, many = min(low + wide - 1, last), 1, 0
            while page == 1 or page <= 10 and (page - 1) * 100 < many:
                github.wait(PACE)
                try:
                    answer = github.ask(CODE.format(page, urllib.parse.quote(f"filename:{kind} size:{low}..{high}")))
                    many, items = answer["total_count"], answer["items"]
                    open_to_us = True
                    if many > 1000 and high > low:
                        break
                    if answer.get("incomplete_results") or many > 1000 and page == 1:
                        print(f"GitHub's code search: not all {kind} files of {low:,} to {high:,} bytes")
                        missed += 1
                    names.update((i["repository"]["full_name"].lower(), i["repository"]["full_name"]) for i in items if i["name"] in MANIFESTS and not i["repository"]["fork"])
                except (Silent, KeyError, TypeError) as error:
                    if isinstance(error, Closed) and not open_to_us:
                        # It's the same every time, so it isn't a question to count
                        print("GitHub's code search isn't open to this token, so manifests in folders aren't looked for")
                        return names, missed
                    # The end of its time is planned, and another stop isn't
                    late = isinstance(error, Late)
                    print(f"GitHub's code search: {'its time was over' if late else 'no answer'} at {kind} files of {low:,} bytes")
                    return names, missed + (not late)
                page += 1
            if many > 1000 and high > low:
                wide = max(1, (high - low + 1) // 2)
                continue
            low = high + 1
            if many < 400:
                wide *= 2
    return names, missed


def each(work, items, workers):
    """Runs `work` on all items, a few at a time, and returns the answers with None for those that failed."""
    def one(item):
        try:
            return work(item)
        except (Silent, KeyError, TypeError, ValueError):
            return None
    with concurrent.futures.ThreadPoolExecutor(workers) as pool:
        return list(pool.map(one, items))


def look_up(github, names):
    """What GitHub says about these repositories now: None for one that is gone. If it gives no answer, the name isn't in the result."""
    def ask(group):
        parts = " ".join(f"r{i}: repository(owner: {json.dumps(n.split('/')[0])}, name: {json.dumps(n.split('/')[1])}) {{ {FIELDS} }}" for i, n in enumerate(group))
        try:
            answer = github.ask(GRAPHQL, {"query": "query { rateLimit { remaining } " + parts + " }"}, 2 if len(group) > 1 else 3)
        except Silent:
            if len(group) == 1:
                raise
            # Too much for one answer, or one of them makes it fail
            half = len(group) // 2
            return {**(quiet(group[:half]) or {}), **(quiet(group[half:]) or {})}
        return {n: answer[f"r{i}"] for i, n in enumerate(group) if f"r{i}" in answer}

    def quiet(group):
        return each(ask, [group], 1)[0]
    return {n: r for answer in each(ask, [names[i:i + 50] for i in range(0, len(names), 50)], 4) if answer for n, r in answer.items()}


def one_line(text):
    """A description as plain text on one line, without characters that are invisible or turn the text around, and at most as long as GitHub allows."""
    # The joiner between two emoji or letters stays: without it, one emoji falls apart into several
    text = "".join(c if c == "\u200d" or unicodedata.category(c)[0] != "C" else " " if c.isspace() else "" for c in text[:1000])
    text = " ".join(text.split())
    return text if len(text) <= 350 else text[:349].rstrip() + "\u2026"


def record(repo):
    """A repository as we keep it, with what is needed to measure it, or None if it can't count."""
    if not isinstance(repo, dict) or repo["isFork"] or repo["isPrivate"] or not repo["defaultBranchRef"]:
        return None
    return {"repo": repo["nameWithOwner"], "commit": repo["defaultBranchRef"]["target"]["oid"], "share": None, "stars": repo["stargazerCount"], "forks": repo["forkCount"],
            "created": repo["createdAt"], "pushed": repo["pushedAt"] or "", "description": one_line(repo["description"] or ""), "other": repo["languages"]["totalSize"],
            "blood": bool(repo["package"] or repo["workspace"])}


def measure(github, found):
    """The share of Blood in a repository, or "" if its list of files is too long for an answer."""
    # Its manifest is a .blood file, so if there's no other language, this is all Blood
    if not found["other"] and found["blood"]:
        return 1.0
    tree = github.ask(TREE.format(found["repo"], found["commit"]))
    if not isinstance(tree, dict):
        # It isn't there now, which can be a passing problem, so it's asked again when it's found again
        raise Silent(found["repo"])
    if tree.get("truncated"):
        return ""
    blood = 0
    for file in tree["tree"]:
        *folders, name = file["path"].split("/")
        if file["type"] == "blob" and file.get("mode") != "120000" and name.endswith(".blood") and name != ".blood" and not IGNORED & {f.lower() for f in folders}:
            blood += file.get("size") or 0
    return max(0.001, round(blood / (blood + found["other"]), 3)) if blood else 0.0


def load(path):
    """The projects of found.tsv by name. A line that can't be read is left out, and is found again."""
    kept = {}
    if not path.exists():
        return kept
    with path.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            try:
                share = float(row["share"]) if row["share"] else ""
                if (share == "" or 0 <= share <= 1) and re.fullmatch("[0-9a-f]{40,64}", row["commit"]) and "/" in row["repo"] and None not in row.values():
                    kept[row["repo"].lower()] = {**row, "share": share, "stars": int(row["stars"]), "forks": int(row["forks"])}
            except (KeyError, TypeError, ValueError):
                continue
    return kept


def text(projects):
    out = io.StringIO()
    out.write("\t".join(COLUMNS) + "\n")
    for p in sorted(projects.values(), key=lambda p: p["repo"].lower()):
        out.write("\t".join(str(p[c]) for c in COLUMNS) + "\n")
    return out.getvalue()


def find(send, kept, known, now, trees=TREES, wait=time.sleep):
    """Searches GitHub and returns the projects for found.tsv, by name, and how many questions got no answer.

    `kept` are those of the last time, and `known` the names that Blood Watch has."""
    github, names, failed, questions = GitHub(send, wait), {}, 0, list(windows(now))
    # Looking up those we have comes after the search, and matters more
    github.reserve = 300 + len(kept) // 50
    # The slow search goes on beside the others. Each week starts at another size, so all sizes get their turn.
    beside = concurrent.futures.ThreadPoolExecutor(1)
    slow = beside.submit(walk, GitHub(send, wait, longest=WALK), STARTS[(now - SINCE).days // 7 % len(STARTS)])
    while questions:
        more = []
        for answer in each(lambda q: search(github, *q), questions, 4):
            if answer is None:
                failed += 1
                continue
            names.update((name.lower(), name) for name in answer[0])
            more += answer[1]
            failed += answer[2]
        questions = more
    # Also those of the last time, because one that the search doesn't show any more may have lost its topic, or be gone
    nested, missed = slow.result()
    beside.shutdown()
    failed += missed
    github.reserve = 20
    github.spent.clear()
    # Those we know and those with a manifest go first, in case GitHub stops answering
    names = {**{k: p["repo"] for k, p in kept.items()}, **nested, **names}
    kept, seen = dict(kept), {}
    wanted = [n for k, n in names.items() if k not in known]
    there = look_up(github, wanted)
    failed += len(wanted) - len(there)
    for name, repo in there.items():
        seen.setdefault(name.lower(), None)
        try:
            p = record(repo)
        except (KeyError, TypeError):
            continue
        # Without a manifest at the top or in a folder, only the name or the description says blood
        if p and (p["blood"] or name.lower() in nested or name.lower() in kept):
            p["blood"] = p["blood"] or name.lower() in nested
            # It can have another name now
            seen[p["repo"].lower()] = p
            if name.lower() in kept:
                kept.setdefault(p["repo"].lower(), kept[name.lower()])
    out = {k: p for k, p in kept.items() if k not in known and k not in seen}
    new, changed = [], []
    for key, p in seen.items():
        if p is None or key in known or key == "anomalyco/blood":
            continue
        before = kept.get(key)
        if before:
            p["share"] = before["share"]
            if before["commit"] != p["commit"]:
                changed.append((p, before["commit"]))
            out[key] = p
        else:
            new.append(p)
    new.sort(key=lambda p: (-p["stars"], p["repo"]))
    changed.sort(key=lambda c: (min(abs(c[0]["share"] - limit) for limit in (0.5, 0.1)) if c[0]["share"] else 1, c[0]["repo"]))
    # One with no other language needs no request
    free = [p for p in [*new, *(p for p, _ in changed)] if not p["other"] and p["blood"]]
    asked = [p for p in [*new, *(p for p, _ in changed)] if p["other"] or not p["blood"]][:trees]
    shares = {p["repo"]: share for p, share in zip(free + asked, each(lambda p: measure(github, p), free + asked, 6)) if share is not None}
    for p, commit in changed:
        if p["repo"] in shares:
            # If its list of files is too long now, the share it had is the best we know
            p["share"] = p["share"] if shares[p["repo"]] == "" else shares[p["repo"]]
        else:
            p["commit"] = commit
    for p in new:
        if p["repo"] in shares:
            out[p["repo"].lower()] = {**p, "share": shares[p["repo"]]}
    failed += len(free) + len(asked) - len(shares)
    waiting = sum(p["repo"] not in shares for p in new)
    print(f"GitHub's search: {len(names):,} names, {len(out):,} projects that Blood Watch doesn't have, {len(shares):,} measured now, {waiting:,} new ones left for later"
          + (f", and {failed:,} questions without an answer" if failed else ""))
    return out, failed


def as_watch(projects):
    """The same projects in the form of Blood Watch's data."""
    return [{"name": p["repo"], "bloodShare": p["share"], "stars": p["stars"], "forks": p["forks"], "createdAt": p["created"], "pushedAt": p["pushed"], "description": p["description"]}
            for p in projects.values() if p["share"] != ""]
