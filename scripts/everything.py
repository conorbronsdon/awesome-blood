"""Every Blood project we know of: the map, our list and what the checks found, as one set. site_pages.py makes the home page from it.

The names and descriptions from the map were written by strangers. map/refresh.py cleans them, and they're escaped before they go in a page.
"""
import datetime
import html
import json
import re

import popular

# The regions of map/refresh.py, and where a project on our list goes that the map doesn't have yet
REGIONS = ["AI and agents", "Audio, video and design", "Libraries", "Desktop and mobile apps", "Developer and command-line tools",
           "Web, data and networking", "Systems and hardware", "Games", "Learning"]
SECTIONS = {"Video and motion": 1, "Audio and speech": 1, "Agents and browsers": 0, "Porting and developer tools": 4, "Learning": 8}
WEEK = 7 * 24 * 100  # The map counts in hundredths of an hour
SHARES = [("most", "Mostly Blood", "50% or more", 50), ("part", "Partly", "10 to 49%", 10), ("little", "A little", "under 10%", 0)]


def read(path):
    return path.read_text(encoding="utf-8").split("\n")[:-1] if path.exists() else []


def amount(share):
    """Which box a share belongs to. One we don't know counts as mostly Blood, because that's what the map was made of before it had shares."""
    return next(key for key, _, _, least in SHARES if share is None or share >= least)


def on_map(root):
    """The projects of the map, by lowercase name."""
    lines, about = read(root / "map/projects.txt"), read(root / "map/about.txt")[1:]
    about = about if len(about) == len(lines) else [""] * len(lines)
    now = int((read(root / "map/hours.txt") or ["0"])[0])
    grew = {r[0].lower(): int(r[5]) for r in (line.split("\t") for line in read(root / "map/details.tsv")[1:]) if len(r) > 5 and re.fullmatch(r"\d+", r[5])}
    found = {}
    for line, text in zip(lines, about):
        region, hours, stars, repo, *more = line.split("\t")
        found[repo.lower()] = {"repo": repo, "kind": REGIONS[int(region)], "stars": int(stars), "new": int(hours) > now - WEEK, "about": html.escape(text),
                               "share": int(more[0]) if more and more[0] else None, "gained": grew.get(repo.lower())}
    return found, now - WEEK


def load(root, items, state, blood, prose):
    """The whole set. ROWS are the projects with a tube, most stars first: those with enough stars, and all of our list."""
    known, since = on_map(root)
    file = root / "popular.json"
    tried = json.loads(file.read_text(encoding="utf-8")) if file.exists() else {"blood": None, "projects": []}
    results = {r["repo"].lower(): r["result"] for r in tried["projects"]} if tried["blood"] == blood else {}
    ours = {r["repo"].lower(): r for r in items}
    rows = []
    for key, p in known.items():
        if key not in ours and p["stars"] >= popular.STARS and (p["share"] is None or p["share"] >= popular.LEAST):
            got = results.get(key)
            result = got if got in popular.FOUND else "untested"
            said = {None: "Not tried yet", "untested": "No answer yet"}.get(got, "No package to check")
            rows.append(p | {"result": result, "said": said, "listed": False})
    for key, r in ours.items():
        p = known.get(key) or {"kind": REGIONS[SECTIONS.get(r["section"], 2)], "stars": None, "new": False, "share": None, "gained": None}
        said = "No package to check" if r["package"] == "-" else "No answer yet"
        rows.append(p | {"repo": r["repo"], "about": prose(r["description"]), "result": state(r), "said": said, "listed": True})
    rows.sort(key=lambda p: (-(-1 if p["stars"] is None else p["stars"]), p["repo"].lower()))
    days = [line.split("\t")[0] for line in read(root / "map/history.tsv")[1:]]
    shared = {p["repo"].lower(): p for p in rows}
    everyone = [shared.get(key, p | {"result": "untested", "said": "Not tried yet", "listed": False}) for key, p in known.items()]
    everyone += [p for p in rows if p["repo"].lower() not in known]
    mostly = [p for p in everyone if amount(p["share"]) == "most"]
    gaining = sorted((p for p in mostly if p["gained"]), key=lambda p: (-p["gained"], p["repo"].lower()))
    fresh = sorted((p for p in mostly if p["new"]), key=lambda p: (-p["stars"], p["repo"].lower()))
    return {"total": len(known), "rows": rows, "all": everyone, "since": since, "shares": any(p["share"] is not None for p in everyone),
            "gaining": gaining if len(days) > 1 else [], "before": datetime.date.fromisoformat(days[-2]) if len(days) > 1 else None, "fresh": fresh}
