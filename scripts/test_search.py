#!/usr/bin/env python3
"""Tests the search of the home page, with Node.js. Run it after changing SEARCH_SCRIPT in site_pages.py."""
import json
import subprocess
import sys

from site_pages import SEARCH_SCRIPT

PROJECTS = {  # By stars, as the page has them
    "a/arcade": "Classic games for the terminal",
    "a/bloodcad": "Models for 3D printing",
    "a/parts": "Parametric modeling with constraints",
    "a/draw": "A CAD program",
    "a/table": "Reads CSV files and keeps leading zeros",
    "a/rows": "CSV command-line tool",
    "a/player": "Video player that can resume",
    "a/hear": "Dictation for your desktop, in C++",
    "a/radio": "Plays internet radio on iOS",
    "a/libs": "Small libraries",
}
CASES = [  # What is typed, whether descriptions are loaded, the names found in order, whether they're only close
    ("", True, list(PROJECTS), False),
    ("  ", True, list(PROJECTS), False),
    ("CAD", True, ["a/draw", "a/parts", "a/arcade", "a/bloodcad"], False),
    ("computer-aided design", True, ["a/parts", "a/draw"], False),
    ("computer aided design", True, ["a/parts", "a/draw"], False),
    ("stt", True, ["a/hear"], False),
    ("CLI tools", True, ["a/rows"], False),
    ("library", True, ["a/libs"], False),
    ("game", True, ["a/arcade"], False),
    ("playe", True, ["a/player"], False),
    ("how do I resume a video?", True, ["a/player"], False),
    ("c++", True, ["a/hear"], False),
    ("a/rows", True, ["a/rows"], False),
    ("os", True, ["a/table", "a/radio"], False),  # Parts of "zeros" and "iOS", never the word "o"
    ("leading zeros lost in CSV", True, ["a/table"], True),
    ("leading zeros lost in CSV", False, [], False),
    ("zzz", True, [], False),
    ("zzz qqq", True, [], False),
    (".*", True, [], False),
    ("( [ \\", True, [], False),
    ("the", True, ["a/arcade"], False),  # A small word counts when it's all there is
    ("resume playback", True, [], False),  # One word of two is a guess, not a close match
    ("csv zebra giraffe", True, [], False),
]
RUN = """
const { projects, cases } = JSON.parse(require('fs').readFileSync(0, 'utf8'));
console.log(JSON.stringify(cases.map(([text, near]) => { const { hits, close } = search(projects, text, near); return [hits.map(p => p.repo), close]; })));
"""


def main():
    projects = [{"repo": repo, "words": f"{repo} {about}".lower()} for repo, about in PROJECTS.items()]
    done = subprocess.run(["node", "-e", SEARCH_SCRIPT + RUN], input=json.dumps({"projects": projects, "cases": CASES}), capture_output=True, text=True, encoding="utf-8")
    assert done.returncode == 0, done.stderr
    failed = 0
    for (text, near, names, close), answer in zip(CASES, json.loads(done.stdout), strict=True):
        if answer != [names, close]:
            failed += 1
            print(f"{text!r}, descriptions {near}: wanted {[names, close]}, got {answer}")
    print(f"{len(CASES) - failed} of {len(CASES)} searches are right")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
