#!/usr/bin/env python3
"""Write the results in README.md, and a badge for each checked project, from projects.tsv and checked.json.

--check fails if they differ or a row is malformed.
"""
import csv
import datetime
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MARKS = {"pass": "✅", "update": "🔧", "older": "🕰️", "untested": "➖", "other": "➖"}
BADGES = {"pass": ("passes check", "#1a7f37"), "update": ("passes after update", "#1a7f37"), "older": ("doesn't pass", "#6e7781"), "untested": ("not checked", "#6e7781")}
START, END = "<!-- projects:start -->\n", "<!-- projects:end -->"
CHECKED = "<!-- checked:start -->\n", "<!-- checked:end -->"


def rows():
    with (ROOT / "projects.tsv").open(encoding="utf-8", newline="") as f:
        out = list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
    seen = set()
    for r in out:
        if None in r or None in r.values() or not all(r.values()):
            sys.exit(f"projects.tsv: wrong number of columns: {r}")
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", r["repo"]) or r["repo"].lower() in seen:
            sys.exit(f"projects.tsv: bad or repeated repo: {r['repo']}")
        if r["status"] not in MARKS or not re.fullmatch(r"[0-9a-f]{12}" + "|-" * (r["status"] == "untested"), r["commit"]) or "|" in r["description"]:
            sys.exit(f"projects.tsv: bad status, commit or description: {r['repo']}")
        seen.add(r["repo"].lower())
    return out


def tables(items):
    text = ""
    for section in dict.fromkeys(r["section"] for r in items):
        text += f"## {section}\n\n| | Project | What it does |\n| :-: | --- | --- |\n"
        for r in items:
            if r["section"] == section:
                name = r["repo"].split("/")[1]
                text += f"| {MARKS[r['status']]} | [{name}](https://github.com/{r['repo']}) | {r['description']} |\n"
        text += "\n"
    return text


def checked():
    info = json.loads((ROOT / "checked.json").read_text(encoding="utf-8"))
    day = datetime.date.fromisoformat(info["date"])
    if not re.fullmatch(r"\d+\.\d+\.\d+", info["blood"]):
        sys.exit("checked.json: bad Blood version")
    return f"**Last full check: {day.day} {day:%B %Y}, with Blood {info['blood']} on Linux.** Newer entries were checked when they were added, unless they have a ➖.\n"


def badge(label, message, color):
    left, right = (round(len(text) * 6.6) + 14 for text in (label, message))
    texts = "".join(
        f'<text x="{x}" y="14" text-anchor="middle" textLength="{width - 14}">{text}</text>'
        for x, width, text in ((left / 2, left, label), (left + right / 2, right, message)))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{left + right}" height="20" role="img" aria-label="{label}: {message}">'
            f'<title>{label}: {message}</title><clipPath id="r"><rect width="{left + right}" height="20" rx="3"/></clipPath>'
            f'<g clip-path="url(#r)"><rect width="{left}" height="20" fill="#444"/><rect x="{left}" width="{right}" height="20" fill="{color}"/></g>'
            f'<g fill="#fff" font-family="Verdana,DejaVu Sans,sans-serif" font-size="11">{texts}</g></svg>\n')


def badges(items):
    """The badge files, by path. A project that gave no answer on this release says so instead of keeping an old result."""
    info = json.loads((ROOT / "checked.json").read_text(encoding="utf-8"))
    out = {}
    for r in items:
        if r["status"] in BADGES:  # "other" isn't a Blood program
            message, color = ("not checked", "#6e7781") if r["repo"] in info.get("unanswered", []) else BADGES[r["status"]]
            out[ROOT / "badges" / f"{r['repo']}.svg"] = badge(f"Blood {info['blood']}", message, color)
    return out


def put(text, marks, body):
    head, rest = text.split(marks[0])
    return head + marks[0] + body + marks[1] + rest.split(marks[1])[1]


def main():
    path = ROOT / "README.md"
    old = path.read_text(encoding="utf-8")
    new = put(put(old, CHECKED, checked()), (START, END), "\n" + tables(rows()))
    files, there = badges(rows()), set((ROOT / "badges").glob("*/*.svg"))
    if "--check" in sys.argv[1:]:
        if new != old or there != set(files) or any(p.read_text(encoding="utf-8") != text for p, text in files.items()):
            sys.exit("README.md or a badge is out of date: run python3 scripts/build_readme.py")
        return
    for gone in there - set(files):
        gone.unlink()
    for p, text in files.items():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    path.write_text(new, encoding="utf-8")


if __name__ == "__main__":
    main()
