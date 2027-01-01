#!/usr/bin/env python3
"""Put the output of check.sh into projects.tsv and checked.json when it says something new.

Usage: apply_results.py RESULTS VERSION DATE CHECKED
CHECKED is the projects.tsv that check.sh read. The list may have changed since: a line that was added or given another
package folder in the meantime keeps its result, and counts as not checked if that came from an older release.
Adds what it found to the report on this release in releases/.
Prints a summary, or nothing if the Blood version is the same and neither a result nor the report changed.
The summary says "Needs a review" when more than a quarter of the passing projects stopped passing.
The results come from a job that compiled other people's code, so every value is checked before use.
"""
import datetime
import json
import re
import sys
from pathlib import Path

import release_report

ROOT = Path(__file__).resolve().parent.parent
FOUND = {"pass", "update", "older"}
PASSING = {"pass", "update"}
NO_ANSWER = {"timed-out", "update-failed", "clone-failed", "no-such-package"}
WORDS = {"pass": "✅ passes", "update": "🔧 passes after a package update", "older": "🕰️ doesn't pass", "untested": "➖ not checked"}


def packages(lines):
    """The package folder of each project that check.sh tries."""
    return {r[1]: r[2] for r in lines[1:] if r[2] != "-"}


def read(path):
    return [line.split("\t") for line in Path(path).read_text(encoding="utf-8").splitlines()]


def main():
    source, version, date, tried = sys.argv[1:]
    datetime.date.fromisoformat(date)
    if not re.fullmatch(r"\d{1,4}\.\d{1,4}\.\d{1,4}", version):
        sys.exit("bad Blood version")
    table = ROOT / "projects.tsv"
    lines, expected = read(table), packages(read(tried))
    results = {}
    for line in Path(source).read_text(encoding="utf-8").splitlines():
        match = re.fullmatch(r"([\w.-]+/[\w.-]+) ([0-9a-f]{12}|-) ([a-z-]+)", line)
        if not match or match[1] not in expected or match[1] in results or match[3] not in FOUND | NO_ANSWER:
            sys.exit(f"unexpected result line: {line[:120]!r}")
        if match[3] in FOUND and match[2] == "-":
            sys.exit(f"result without a commit: {match[1]}")
        results[match[1]] = match[2], match[3]
    if set(results) != set(expected):
        sys.exit(f"no result for: {', '.join(sorted(set(expected) - set(results)))}")
    silent = {repo: status for repo, (_, status) in results.items() if status in NO_ANSWER}
    if len(silent) * 4 > len(expected):
        sys.exit(f"{len(silent)} of {len(expected)} projects gave no answer, so this looks like a problem with the run")

    listed = packages(lines)
    late = {repo for repo, package in listed.items() if expected.get(repo) != package}
    results = {repo: found for repo, found in results.items() if repo in listed and repo not in late}
    old = [list(r) for r in lines]
    changes, passing, stopped = [], 0, 0
    for r in lines[1:]:
        commit, status = results.get(r[1], (None, None))
        if status in FOUND:
            passing += r[3] in PASSING
            stopped += r[3] in PASSING and status not in PASSING
            if status != r[3]:
                changes.append(f"| [{r[1]}](https://github.com/{r[1]}) | {WORDS[r[3]]} | {WORDS[status]} |")
            r[3], r[4] = status, commit
    info = ROOT / "checked.json"
    last = json.loads(info.read_text(encoding="utf-8"))
    before, unanswered = last["blood"], sorted(last.get("unanswered", []))
    # Projects whose result is from an older release, because they gave no answer on this one or weren't tried.
    waiting = sorted(repo for repo in late | (set(silent) & set(results)) if version != before or repo in unanswered)
    news = release_report.record(ROOT, version, date, old, last, results)
    if not news and not changes and version == before and waiting == unanswered:
        return
    table.write_text("".join("\t".join(r) + "\n" for r in lines), encoding="utf-8")
    info.write_text(json.dumps({"blood": version, "date": date} | ({"unanswered": waiting} if waiting else {})) + "\n", encoding="utf-8")

    print(f"Checked {len(expected)} projects with Blood {version} on Linux on {date}.")
    if version != before:
        print(f"The list was last checked with Blood {before}.")
    print("\n| Project | Before | Now |\n| --- | --- | --- |\n" + "\n".join(changes) if changes else "\nNo project's result changed.")
    if silent:
        print("\nNo answer this time, so the old result stays:\n")
        print("\n".join(f"- {repo}: {status.replace('-', ' ')}" for repo, status in sorted(silent.items())))
    print("\nThis checks types and ownership only.")
    if stopped * 4 > passing:
        print(f"\nNeeds a review: {stopped} of the {passing} projects that passed don't any more. Check that the run itself is sound.")


if __name__ == "__main__":
    main()
