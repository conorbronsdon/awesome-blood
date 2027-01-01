#!/usr/bin/env python3
"""Rebuild the ecosystem snapshot: projects.txt, partly.txt, sorted.txt, about.txt, hours.txt and stars.txt for the map, history.tsv, and TRACKER.md to read.

Usage: refresh.py [--sort | --about] [WATCH.json CATALOG.json GITHUB.json]   (default: download them, with GH_TOKEN set for GitHub)

With files, it doesn't ask GitHub, and uses the projects in found.tsv as they are.

--sort only sorts the projects that are already in projects.txt into sub-categories again, and writes sorted.txt. It doesn't ask GitHub.
--about does the same for the descriptions of those projects, in about.txt.

Counts public GitHub repositories that are at least half Blood, and the projects on our own list (../projects.tsv), whatever their
share. They come from Blood Watch, and from our own search for what it doesn't have (find.py, which keeps them in found.tsv).
Those with less Blood go to partly.txt, and aren't counted or drawn. A project on our list can be in both files.
A project keeps its region from one snapshot to the next, unless regions.tsv, our list's section or the catalog names another.
Names, descriptions and categories come from strangers, so names are checked before use, and descriptions are
cleaned, go only into about.txt and are never printed. The page shows them as plain text.
"""
import collections
import csv
import datetime
import json
import math
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

import find

HERE = Path(__file__).resolve().parent
WATCH = "https://blood-watch.kit-langton.workers.dev/data/latest.json"
CATALOG = "https://raw.githubusercontent.com/ExtraBinoss/awesome-blood/HEAD/site/public/catalog.json"
API = "https://api.github.com/"
GITHUB = API + "repos/"
START = datetime.datetime(2026, 12, 12, tzinfo=datetime.timezone.utc)
REGIONS = ["AI and agents", "Audio, video and design", "Libraries", "Desktop and mobile apps", "Developer and command-line tools",
           "Web, data and networking", "Systems and hardware", "Games", "Learning"]
CATEGORIES = {
    "AI and coding agents": 0, "Creative tools": 1, "Libraries": 2, "Desktop apps": 3, "Mobile apps": 3, "Developer tools": 4,
    "Command line": 4, "Servers and APIs": 5, "Networking": 5, "Databases and data formats": 5, "Web apps": 5,
    "Operating systems": 6, "Hardware": 6, "Games": 7, "Game engines and tools": 7, "Learning": 8}
SECTIONS = {"Video and motion": 1, "Audio and speech": 1, "Agents and browsers": 0, "Porting and developer tools": 4, "Learning": 8}
COMMON = set("a an the and or for of in to with on by is it from your you that this as at written blood bloody language lang "
             "native pure built using based".split())
OTHER = "Other"
# GitHub allows 350 letters in a description. Anything far longer is not one, and would only slow the sorting down.
LONGEST = 1000
# A project with more lines than this in each of its files is a joke about size, and its lines would drown those of all the others
DENSEST = 100_000
HALF, PARTLY = 0.5, 0.1
NAME = re.compile(r"[A-Za-z0-9-]{1,39}/[\w.-]{1,100}", re.ASCII)


def sign(request):
    """Add the token, but only for GitHub's API."""
    if request.full_url.startswith(API) and os.environ.get("GH_TOKEN"):
        request.add_unredirected_header("Authorization", f"Bearer {os.environ['GH_TOKEN']}")
    return request


class Redirect(urllib.request.HTTPRedirectHandler):
    """GitHub redirects a renamed project to another address of its API, which needs the token again."""
    def redirect_request(self, *args):
        request = super().redirect_request(*args)
        return request and sign(request)


def download(url, data=None):
    request = sign(urllib.request.Request(url, None if data is None else json.dumps(data).encode(), {"User-Agent": "awesome-blood"}))
    with urllib.request.build_opener(Redirect).open(request, timeout=60) as answer:
        data = answer.read(64 << 20)
    return json.loads(data)


def clock():
    return datetime.datetime.now(datetime.timezone.utc)


def is_name(value):
    return isinstance(value, str) and NAME.fullmatch(value) is not None


def text_or_empty(value):
    return value if isinstance(value, str) else ""


def star_lines(points, now):
    """The stars of the language itself over time, or nothing if a point is unusable or the first or last day is missing."""
    lines, last, first = [], -1, None
    try:
        for p in points:
            at, stars = datetime.datetime.fromisoformat(p["at"].replace("Z", "+00:00")), p["stars"]
            hours = int((at - START).total_seconds() // 36)
            if type(stars) is not int or not 1 <= stars <= 10_000_000 or hours <= last or at > now:
                return None
            lines.append(f"{hours}\t{stars}\n")
            last, first = hours, hours if first is None else first
    except (AttributeError, KeyError, TypeError, ValueError):
        return None
    return lines if len(lines) > 1 and first <= 2400 and last >= (now - START).total_seconds() // 36 - 2400 else None


def records(repos):
    """The well-formed repositories, once each. A bad record is skipped, so it can't stop the update."""
    found = {}
    for r in repos:
        try:
            name, share, stars = r["name"], r["bloodShare"], r["stars"]
            created = datetime.datetime.fromisoformat(r["createdAt"].replace("Z", "+00:00"))
            # Too little Blood for Blood Watch's three decimals is still some
            if share == 0 and type(r.get("bloodBytes")) is int and r["bloodBytes"] > 0:
                share = 0.001
            # The renderer takes a square root of the stars
            if is_name(name) and type(share) in (int, float) and 0 <= share <= 1 and type(stars) is int and 0 <= stars <= 10_000_000 and created.tzinfo:
                found.setdefault(name.lower(), {"name": name, "share": share, "stars": stars, "created": created, "description": text_or_empty(r.get("description"))})
        except (AttributeError, KeyError, TypeError, ValueError):
            continue
    return found


def on_our_list():
    """The projects on our own list, with their section and description."""
    path = HERE.parent / "projects.tsv"
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as f:
        return {r["repo"].lower(): r for r in csv.DictReader(f, delimiter="\t") if is_name(r["repo"])}


def ask(ours, answers):
    """What GitHub says about each project on our list: its name there now, and a record. One that is gone or private is left out."""
    there = {}
    for key, row in ours.items():
        try:
            repo = answers.get(row["repo"]) if answers is not None else download(GITHUB + row["repo"])
        except urllib.error.HTTPError as error:
            if error.code not in (404, 451):
                raise
            repo = None
        if isinstance(repo, dict) and repo.get("private") is False and is_name(repo.get("full_name")):
            record = records([{"name": repo["full_name"], "bloodShare": 0, "stars": repo.get("stargazers_count"), "createdAt": repo.get("created_at"), "description": repo.get("description")}])
            if record:
                there[key] = next(iter(record.items()))
                continue
        print(f"{row['repo']} is on our list, but GitHub doesn't show it")
    return there


def add_ours(found, known, ours, there, now):
    """Put our list's projects among the others, once each and by the name on our list, even if one was renamed."""
    done = set()
    for key in sorted(there, key=lambda k: there[k][0] != k):  # Current names first
        current, record = there[key]
        record = known.get(current) or known.get(key) or record
        if record["created"] > now:
            continue
        found.pop(key, None)
        if current not in done:
            found.pop(current, None)
            found[key] = dict(record, name=ours[key]["repo"])
            done.add(current)


def catalogued(entries):
    """The catalog's entries that have a proper name and a category we know."""
    return {e["repo"].lower(): e for e in entries
            if isinstance(e, dict) and is_name(e.get("repo")) and text_or_empty(e.get("category")) in CATEGORIES}


def words(name, text):
    found = [w for w in re.findall(r"[a-z0-9]+", f"{name.split('/')[1]} {text or ''}".lower()) if w not in COMMON and len(w) > 1]
    return set(found) | {f"{a}_{b}" for a, b in zip(found, found[1:])}


def learn(examples):
    """A naive Bayes guess at a project's region from the words in its name and description."""
    sizes = collections.Counter(region for _, region in examples)
    seen = collections.defaultdict(collections.Counter)
    for tokens, region in examples:
        seen[region].update(tokens)
    vocabulary = set().union(*seen.values())
    totals = {region: sum(seen[region].values()) + 0.3 * len(vocabulary) for region in sizes}

    def guess(tokens):
        known = tokens & vocabulary
        return max(sorted(sizes), key=lambda r: math.log(sizes[r] / len(examples)) + sum(math.log((seen[r][w] + 0.3) / totals[r]) for w in known))
    return guess


def pattern(word):
    """Matches a word or phrase of subcategories.tsv, or its plural, between spaces. A * stands for any letters."""
    return re.compile(" " + re.escape(word).replace(r"\*", "[a-z0-9]*").replace(r"\ ", " ") + "(?:e?s)? ")


def load_subcategories():
    """For each region, its sub-categories in the order of the file, with their words and the projects put there by hand."""
    path, found = HERE / "subcategories.tsv", {}
    with path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
    if not rows or rows[0] != ["region", "subcategory", "words"]:
        sys.exit("subcategories.tsv: the first line must be region, subcategory, words")
    for number, row in enumerate(rows[1:], 2):
        where = f"subcategories.tsv, line {number}"
        if len(row) != 3 or row[0] not in REGIONS:
            sys.exit(f"{where}: needs a region of the map, a sub-category and its words, with a tab between them")
        region, name, listed = row
        if not re.fullmatch(r"[A-Z0-9][A-Za-z0-9]*(?:,? [A-Za-z0-9-]+)*", name) or len(name) > 40 or name.lower() == "all":
            sys.exit(f"{where}: the sub-category needs a plain name")
        words, projects = found.setdefault(REGIONS.index(region), {}).setdefault(name, ({}, set()))
        for word in filter(None, (w.strip().lower() for w in listed.split(","))):
            if is_name(word):
                projects.add(word)
            elif name != OTHER and re.fullmatch(r"[a-z0-9*]+(?: [a-z0-9*]+)*", word) and re.search("[a-z0-9]", word):
                words[word] = (pattern(word), len(word.split()))
            else:
                sys.exit(f"{where}: {word!r} is not a word, a phrase or a project")
    for region, groups in found.items():
        if len({address(name) for name in groups}) < len(groups):
            sys.exit(f"subcategories.tsv: two sub-categories of {REGIONS[region]} have nearly the same name")
        by_hand = [p for _, projects in groups.values() for p in projects]
        if len(set(by_hand)) < len(by_hand):
            sys.exit(f"subcategories.tsv: a project is in two sub-categories of {REGIONS[region]}")
    return found


def address(name):
    """How the page writes a sub-category in its address."""
    return re.sub("[^a-z0-9]+", "-", name.lower())


def subcategory(name, texts, groups):
    """The sub-category with the most of its words in the project's name and descriptions, or Other if there are none.

    A word in the name or among the first ten of a description counts twice, and a phrase counts once for each of its words.
    If two have the same count, the one whose word comes first wins.
    """
    for group, (_, projects) in groups.items():
        if name.lower() in projects:
            return group
    # "bloodgit" is about git
    title = " ".join(re.sub("^(?:bloody|blood)(?=[a-z0-9]{2})|(?<=[a-z0-9]{2})blood$", "", w) for w in re.findall("[a-z0-9]+", name.split("/")[1].lower()))
    texts = [re.findall("[a-z0-9]+", re.sub(r"\([^()]*\)|https?://\S+|blood (?:programming )?language", " ", text[:LONGEST].lower())) for text in texts]
    places = [f" {' '.join(words)} " for words in [[title], *(t[:10] for t in texts), *texts]]
    best, winner = (0, 0), OTHER
    for group, (words, _) in groups.items():
        points, first = 0, len(places)
        for word, size in words.values():
            found = [i + place.index(match[0]) / 1e6 for i, place in enumerate(places) if (match := word.search(place))]
            if found:
                points += size * (2 if found[0] < len(places) - len(texts) else 1)
                first = min(first, found[0])
        if (points, -first) > best:
            best, winner = (points, -first), group
    return winner


def checksum(text):
    """The same sum as in main.blood and index.html."""
    h = 2166136261
    for byte in text.encode():
        h = (h ^ byte) * 16777619 & 0xffffffff
    return h


def sorted_text(projects, rows, known, listed, groups):
    """The sum of projects.txt, then the sub-category of each of its lines. A region that isn't divided has empty lines."""
    # A project that only our list knows is sorted by our description of it, so that --sort needs no answer from GitHub
    known = {**on_our_list(), **known}
    out = [str(checksum(projects))]
    for region, name in rows:
        key = name.lower()
        texts = [text_or_empty(known[key].get("description")) if key in known else "", text_or_empty(listed[key].get("description")) if key in listed else ""]
        out.append(subcategory(name, texts, groups[region]) if region in groups else "")
    return "\n".join(out) + "\n"


def about_text(projects, names, known):
    """The sum of projects.txt, then the description of each of its lines, which can be empty."""
    known = {**on_our_list(), **known}
    return "\n".join([str(checksum(projects)), *(find.one_line(text_or_empty(known.get(name.lower(), {}).get("description"))) for name in names)]) + "\n"


def describe_again(watch):
    """Write the descriptions of the projects of the last snapshot, and change nothing else."""
    projects = (HERE / "projects.txt").read_text(encoding="utf-8")
    text = about_text(projects, [line.split("\t")[3] for line in projects.splitlines()], records(watch["repos"]))
    (HERE / "about.txt").write_text(text, encoding="utf-8", newline="\n")
    print(f"{sum(map(bool, text.split(chr(10))[1:])):,} projects have a description")


def load_old(file="projects.txt"):
    path = HERE / file
    if not path.exists():
        return {}
    rows = (line.split("\t") for line in path.read_text(encoding="utf-8").split("\n")[:-1])
    return {name.lower(): (int(region), int(stars)) for region, _, stars, name, *_ in rows}


def load_history():
    """The head of history.tsv and its rows, with empty fields for what an older row doesn't have."""
    path, head = HERE / "history.tsv", ["date", "projects", *REGIONS, "hours", "created", "found", "partly", "little"]
    rows = [line.split("\t") for line in path.read_text(encoding="utf-8").splitlines()[1:]] if path.exists() else []
    rows = [row + [""] * (len(head) - len(row)) for row in rows]
    # The first snapshot was made before this column
    if rows and not rows[-1][head.index("hours")] and (HERE / "hours.txt").exists():
        rows[-1][head.index("hours")] = (HERE / "hours.txt").read_text(encoding="utf-8").strip()
    return head, rows


def link(name):
    return f"[{name.split('/')[1]}](https://github.com/{name})"


def ranking(rows, value, heading):
    lines = "".join(f"| {link(r['name'])} | {REGIONS[r['region']]} | {value(r)} |\n" for r in rows)
    return f"| Project | Region | {heading} |\n| --- | --- | ---: |\n{lines}"


def details(rows, repos, old):
    """More about each project, for the stats page. A field is empty when Blood Watch doesn't have it."""
    more = {text_or_empty(r.get("name")).lower(): r for r in repos if isinstance(r, dict)}
    out = ["name\tfiles\tlines\tforks\tpushed\tnew_stars\tshare\n"]
    for r in rows:
        key = r["name"].lower()
        info = more.get(key, {})
        counts = [info[k] if type(info.get(k)) is int and info[k] >= 0 else "" for k in ("files", "lines", "forks")]
        if counts[1] != "" and counts[1] > DENSEST * (counts[0] or 1):
            counts[1] = ""
        pushed = text_or_empty(info.get("pushedAt"))[:10]
        out.append("\t".join(map(str, [r["name"], *counts, pushed if re.fullmatch(r"\d{4}-\d\d-\d\d", pushed, re.ASCII) else "",
                                       r["stars"] - old[key][1] if key in old else "", percent(r["share"]) if r["share"] else ""])) + "\n")
    return "".join(out)


def percent(share):
    """A share as the pages show it. It's rounded down, so that it stays on its own side of 50% and 10%."""
    return f"{int(share * 100 + 1e-6)}" if share >= PARTLY else f"{max(1, int(share * 1000 + 1e-6)) / 10:g}"


def tracker(rows, day, old, before, partly, little, missed=0):
    """`before` is the day of the last snapshot and its hours, or None. `missed` is how many questions GitHub didn't answer."""
    counts = collections.Counter(r["region"] for r in rows)
    since = f" since {before[0]}" if before else ""
    born, met = (collections.Counter(r["region"] for r in rows if r["news"] == kind) for kind in ("created", "found"))
    out = [f"# Blood ecosystem tracker\n\n**{len(rows):,} projects on {day.day} {day:%B %Y}.** ",
           "Updated every Monday from public data. The [stats page](https://conorbronsdon.github.io/awesome-blood/stats/) has charts and every project.\n\n[![The Blood ecosystem drawn as the blood vessels of a whale](map.webp)](https://conorbronsdon.github.io/awesome-blood/map/)\n\n",
           "Looking for something that builds today? The [main list](../README.md) checks its projects against the current Blood release. This page doesn't.\n\n"]
    if before:
        out.append(f"{sum(born.values()):,} of them were created{since}. We also found {sum(met.values()):,} older ones that weren't on the map. Those aren't growth: most of them come from a wider search, or passed half Blood.\n\n")
    if missed:
        out.append("GitHub didn't answer all of our questions this time, so some projects can be missing or have older numbers. A later update asks again.\n\n")
    out.append("## By region\n\n| Region | Projects |" + (f" Created{since} | Older, found{since} |" if before else "") + "\n| --- | ---: |" + (" ---: | ---: |" if before else "") + "\n")
    for k in sorted(range(len(REGIONS)), key=lambda k: -counts[k]):
        out.append(f"| {REGIONS[k]} | {counts[k]:,} |" + (f" {born[k]:,} | {met[k]:,} |" if before else "") + "\n")
    out.append(f"\nThe region of {sum(r['guessed'] for r in rows):,} of these projects is a guess from its name and description. In a test on projects from the ExtraBinoss catalog, 60% of guesses matched it. "
               "To fix one, add a line to [regions.tsv](regions.tsv).\n\n")
    if before:
        gained = [dict(r, gain=r["stars"] - old[r["name"].lower()][1]) for r in rows if r["name"].lower() in old]
        gained = sorted((r for r in gained if r["gain"] > 0), key=lambda r: (-r["gain"], r["name"]))[:15]
        if gained:
            out.append(f"## Most new stars{since}\n\n" + ranking(gained, lambda r: f"+{r['gain']:,}", "New stars") + "\n")
    fresh = [r for r in rows if r["created"] >= day - datetime.timedelta(days=7)]
    out.append(f"## New this week\n\nProjects created in the last 7 days: {len(fresh):,}. These have the most stars.\n\n"
               + ranking(sorted(fresh, key=lambda r: (-r["stars"], r["name"]))[:15], lambda r: f"{r['stars']:,}", "Stars") + "\n")
    out.append("## Most stars\n\n" + ranking(sorted(rows, key=lambda r: (-r["stars"], r["name"]))[:25], lambda r: f"{r['stars']:,}", "Stars") + "\n")
    out.append("## What counts\n\nPublic GitHub repositories that are at least half Blood, and the projects on [our list](../README.md). Some are older than Blood, whose own repository went up on 12 December 2026, and were rewritten in it. "
               f"Another {partly:,} projects that are 10% to 50% Blood, and {little:,} with less, aren't counted here. You can find them on the stats page and with the map's search. "
               "The compiler itself isn't counted. We haven't tried or reviewed most of these projects, and stars don't show how much a project is used.\n\n"
               "Data: [Blood Watch](https://blood-watch.kit-langton.workers.dev), GitHub's search and the [ExtraBinoss catalog](https://github.com/ExtraBinoss/awesome-blood).\n")
    return "".join(out)


def sort_again(watch, catalog, groups):
    """Sort the projects of the last snapshot again, also those that are partly Blood, and change nothing else."""
    projects = (HERE / "projects.txt").read_text(encoding="utf-8")
    rows = [(int(line.split("\t")[0]), line.split("\t")[3]) for line in projects.splitlines()]
    known, listed = records(watch["repos"]), catalogued(catalog["entries"])
    text = sorted_text(projects, rows, known, listed, groups)
    (HERE / "sorted.txt").write_text(text, encoding="utf-8", newline="\n")
    if (HERE / "partly.txt").exists():
        partly = [line.split("\t") for line in (HERE / "partly.txt").read_text(encoding="utf-8").split("\n")[:-1]]
        # The description is in the file, so one that Blood Watch doesn't have now keeps its words
        known = {**{r[3].lower(): {"description": r[5]} for r in partly}, **known}
        inside = sorted_text("", [(int(r[0]), r[3]) for r in partly], known, listed, groups).split("\n")[1:]
        (HERE / "partly.txt").write_text("".join("\t".join([*r[:6], group]) + "\n" for r, group in zip(partly, inside)), encoding="utf-8", newline="\n")
    counts = collections.Counter(zip((region for region, _ in rows), text.splitlines()[1:]))
    for region in sorted(groups):
        print(REGIONS[region] + ": " + ", ".join(f"{name} {n:,}" for (r, name), n in counts.most_common() if r == region))


def main():
    options = sys.argv[1:]
    only = options[0] if options[:1] in (["--sort"], ["--about"]) else None
    groups = load_subcategories()
    given = [json.loads(Path(p).read_text(encoding="utf-8")) for p in options[only is not None:]]
    watch, catalog = given[:2] or (download(WATCH), download(CATALOG))
    more = find.load(HERE / "found.tsv")
    if only:
        watch["repos"] = [*watch["repos"], *find.as_watch(more)]
    if only == "--sort":
        sort_again(watch, catalog, groups)
        return
    if only == "--about":
        describe_again(watch)
        return
    now = datetime.datetime.fromisoformat(watch["capturedAt"].replace("Z", "+00:00"))
    if not now.tzinfo:
        sys.exit(f"the snapshot's time has no time zone: {watch['capturedAt']}")
    now = now.astimezone(datetime.timezone.utc)
    if not given and now - clock() > datetime.timedelta(hours=1):
        sys.exit(f"the snapshot is dated in the future: {watch['capturedAt']}")
    if not given and clock() - now > datetime.timedelta(days=3):
        sys.exit(f"Blood Watch's data is from {now:%Y-%m-%d}, which is too old")
    known, listed = records(watch["repos"]), catalogued(catalog["entries"])
    if not any(r["share"] >= HALF for r in known.values()) or not listed:
        sys.exit("one of the downloads has no usable projects")
    ours = on_our_list()
    # Our list goes first, because it can't do without an answer, and the search can
    there = ask(ours, given[2] if given else None)
    missed = 0
    if not given:
        more, missed = find.find(download, more, known, clock())
        if missed:
            print(f"::warning::GitHub left {missed:,} questions of the search without an answer. The tracker says so.")
    # Blood Watch comes first: of two records of a project, the first is used
    repos = [*watch["repos"], *find.as_watch(more)]
    known = {k: r for k, r in records(repos).items() if k != "anomalyco/blood" and r["created"] <= now}
    found = {k: r for k, r in known.items() if r["share"] >= HALF}
    add_ours(found, known, ours, there, now)
    with (HERE / "regions.tsv").open(encoding="utf-8", newline="") as f:
        fixed = {r["repo"].lower(): REGIONS.index(r["region"]) for r in csv.DictReader(f, delimiter="\t")}
    old, old_partly = load_old(), load_old("partly.txt")
    guess = learn([(words(e["repo"], f"{text_or_empty(e.get('description'))} {known[k]['description'] if k in known else ''}"), CATEGORIES[e["category"]]) for k, e in sorted(listed.items())])

    def place(key, r):
        """A project's region, and whether it's a guess."""
        if key in fixed:
            return fixed[key], False
        if re.search(r"/awesome[-_]", key):
            return REGIONS.index("Learning"), False
        if key in ours and ours[key]["section"] in SECTIONS:
            return SECTIONS[ours[key]["section"]], False
        if key in listed:
            return CATEGORIES[listed[key]["category"]], False
        before = old.get(key) or old_partly.get(key)
        return before[0] if before else guess(words(r["name"], r["description"])), True

    def row(key, r):
        region, guessed = place(key, r)
        return {"name": r["name"], "region": region, "guessed": guessed, "stars": r["stars"], "created": r["created"], "share": r["share"], "description": r["description"],
                "hours": max(0, round((r["created"] - START).total_seconds() / 36))}

    rows = [row(key, r) for key, r in found.items()]
    rows.sort(key=lambda r: (r["hours"], r["name"]))
    if len(rows) < 0.8 * len(old):
        sys.exit(f"only {len(rows)} projects, and there were {len(old)}: the data looks incomplete")

    head, history = load_history()
    today, before = f"{now:%Y-%m-%d}", None
    if history:
        last = dict(zip(head, history[-1]))
        if today <= last["date"]:
            sys.exit(f"the data is from {today}, and the last snapshot is from {last['date']}")
        # Without the hour, the whole of its day counts as after it
        before = last["date"], int(last["hours"] or (datetime.datetime.fromisoformat(last["date"]).replace(tzinfo=datetime.timezone.utc) - START).total_seconds() // 36)
    for r in rows:
        r["news"] = "" if not before else "created" if r["hours"] > before[1] else "" if r["name"].lower() in old else "found"
    partly = sorted((row(key, r) for key, r in known.items() if 0 < r["share"] < HALF), key=lambda r: (r["hours"], r["name"]))
    # Of a project that our list knows by another name, the name on the map is the right one
    counted = {r["name"].lower() for r in rows}
    apart, little = (sum(r["name"].lower() not in counted and (r["share"] >= PARTLY) is most for r in partly) for most in (True, False))
    counts = collections.Counter(r["region"] for r in rows)
    news = collections.Counter(r["news"] for r in rows)
    (HERE / "TRACKER.md").write_text(tracker(rows, now, old, before, apart, little, missed), encoding="utf-8", newline="\n")
    hours = int((now - START).total_seconds() // 36)  # Rounded down, so the map can't show the next day
    history.append([today, len(rows), *(counts[k] for k in range(len(REGIONS))), hours, *([news["created"], news["found"]] if before else ["", ""]), apart, little])
    (HERE / "history.tsv").write_text("".join("\t".join(map(str, line)) + "\n" for line in [head, *history]), encoding="utf-8", newline="\n")
    projects = "".join(f"{r['region']}\t{r['hours']}\t{r['stars']}\t{r['name']}\n" for r in rows)
    (HERE / "projects.txt").write_text(projects, encoding="utf-8", newline="\n")
    # As projects.txt, and then the share of Blood in percent, the description and the sub-category
    inside = sorted_text("", [(r["region"], r["name"]) for r in partly], known, listed, groups).split("\n")[1:]
    (HERE / "partly.txt").write_text("".join(f"{r['region']}\t{r['hours']}\t{r['stars']}\t{r['name']}\t{percent(r['share'])}\t{find.one_line(r['description'])}\t{group}\n" for r, group in zip(partly, inside)), encoding="utf-8", newline="\n")
    (HERE / "found.tsv").write_text(find.text(more), encoding="utf-8", newline="\n")
    (HERE / "sorted.txt").write_text(sorted_text(projects, [(r["region"], r["name"]) for r in rows], known, listed, groups), encoding="utf-8", newline="\n")
    (HERE / "about.txt").write_text(about_text(projects, [r["name"] for r in rows], known), encoding="utf-8", newline="\n")
    (HERE / "details.tsv").write_text(details(rows, repos, old), encoding="utf-8", newline="\n")
    (HERE / "hours.txt").write_text(f"{hours}\n", encoding="utf-8", newline="\n")
    # The map doesn't need these, only the film does, so a problem with them doesn't stop the update
    stars = star_lines(watch.get("starHistory"), now)
    if stars:
        (HERE / "stars.txt").write_text("".join(stars), encoding="utf-8", newline="\n")
    else:
        print("Blood Watch's star history isn't usable, so stars.txt stays as it is")
    print(f"{len(rows)} projects on {today}, {apart} that are partly Blood, and {little} with a little")


if __name__ == "__main__":
    main()
