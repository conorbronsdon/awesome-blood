#!/usr/bin/env python3
"""Pick what the film of what's new shows, from the last weekly update: news.tsv and news.txt.

python3 news.py HOURS TOTAL DAY    HOURS is hours.txt from the snapshot to compare with, TOTAL its number of projects,
                                   and DAY is how the film says its date.
"""
import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STOPS = 3
# zoom, turn, trip and stay, as in film.tsv. Each stop is a different kind of shot, and none is long.
SHOTS = [(110, 20, 9, 13), (34, 75, 8, 12), (75, -15, 9, 14)]


def pick(projects, details, skip=()):
    """The projects that gained the most stars, each from a different region, without those in `skip`."""
    region = {r[3].lower(): r[0] for r in projects}
    seen, out = set(), []
    for row in sorted(details, key=lambda r: -int(r["new_stars"] or 0)):
        name = row["name"].lower()
        if name in skip or name not in region or region[name] in seen or int(row["new_stars"] or 0) < 1:
            continue
        seen.add(region[name])
        out.append((row["name"], int(row["new_stars"])))
    return out[:STOPS]


def main():
    hours, total, day = sys.argv[1:]
    projects = [line.split("\t") for line in (HERE / "projects.txt").read_text(encoding="utf-8").splitlines()]
    with (HERE / "details.tsv").open(encoding="utf-8", newline="") as f:
        details = list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
    names = {r[3].lower(): r[3] for r in projects}
    # The whole film already showed these.
    shown = {line.split("\t")[0].lower() for line in (HERE / "film.tsv").read_text(encoding="utf-8").splitlines()[1:]}
    rows = [(names[repo.lower()], *shot, f"+{gained:,} stars since {day}") for (repo, gained), shot in zip(pick(projects, details, shown), SHOTS)]
    if len(projects) <= int(total):
        sys.exit("the map didn't grow")
    if len(rows) < STOPS:
        sys.exit("not enough projects gained stars")
    (HERE / "news.tsv").write_text("".join("\t".join(map(str, r)) + "\n" for r in [("repo", "zoom", "turn", "trip", "stay", "words"), *rows]), encoding="utf-8", newline="\n")
    (HERE / "news.txt").write_text(f"{int(hours)}\n{int(total)}\n", encoding="utf-8", newline="\n")
    print(*("\t".join(map(str, r)) for r in rows), sep="\n")


if __name__ == "__main__":
    main()
