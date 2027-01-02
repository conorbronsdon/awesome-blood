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
    "a/film": "A movie in code",
    "a/scenes": "Movies made of a box",
    "a/inbox": "Mail",
    "a/feed": "Headlines and news",
    "a/snake": "Python with cad and rawcadquery",
    "a/solid": "CadQuery scripts for CAD in Python",
    "a/coins": "Bitcoin wallet",
    "a/sol": "Wallet for Solana",
    "a/seal": "Cryptography",
    "a/info": "Shows what a computer has: its processor, memory, disks, battery and network, and a webcam picture",
    "a/cam": "Takes a picture with a webcam",
}
CASES = [  # What is typed, whether descriptions are loaded, the names found in order, whether they're only close
    ("", True, list(PROJECTS), False),
    ("  ", True, list(PROJECTS), False),
    ("CAD", True, ["a/draw", "a/snake", "a/solid", "a/parts", "a/arcade", "a/bloodcad"], False),
    ("computer-aided design", True, ["a/parts", "a/draw", "a/snake", "a/solid"], False),
    ("computer aided design", True, ["a/parts", "a/draw", "a/snake", "a/solid"], False),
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
    ("zzz qqq www", True, [], False),
    ("?", True, list(PROJECTS), False),
    ("movies", True, ["a/film", "a/scenes"], False),
    ("boxes", True, ["a/scenes"], False),
    ("news", True, ["a/feed"], False),
    ("python cadquery cad", True, ["a/solid", "a/snake"], False),
    (".*", True, [], False),
    ("( [ \\", True, [], False),
    ("crypto wallet", True, ["a/coins", "a/sol"], False),
    ("crypto", True, ["a/coins", "a/sol", "a/seal"], False),
    ("bitcoin", True, ["a/coins"], False),
    ("the", True, ["a/arcade"], False),  # A small word counts when it's all there is
    ("webcam", True, ["a/cam", "a/info"], False),  # What it is comes before a detail, whatever the stars
    ("resume playback", True, [], False),  # One word of two is a guess, not a close match
    ("csv zebra giraffe", True, [], False),
]
NEAR = [True, "b/best", 1, 24, False]
RUN = """
const { projects, cases } = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const answers = cases.map(([text, near]) => { const { hits, close } = search(projects, text, near); return [hits.map(p => p.repo), close]; });
// Whatever has all the letters that were typed is still found, as it was before the search knew other names.
const said = [...new Set(projects.flatMap(p => p.words.split(/\\s+/)))], tries = [...said, ...said.map(word => word.slice(1, 4)), ...said.flatMap(a => said.map(b => a + ' ' + b))], lost = [];
for (const text of tries) {
  const { hits } = search(projects, text, true), words = text.split(/\\s+/).filter(Boolean);
  if (projects.some(p => words.every(word => p.words.includes(word)) && !hits.includes(p))) lost.push(text);
}
// Close matches: at most 24, those with more of the rarer words first, and not those with much less than the best.
const many = [...Array(30).keys()].map(n => ({ repo: 'b/' + n, words: 'red green' })), best = { repo: 'b/best', words: 'red green rare' }, part = { repo: 'b/part', words: 'rare greenish red' };
const one = search([...many, best], 'red green rare missing', true), two = search([...many, part], 'red green other missing', true);
const marks = ABOUT.map(([about, q]) => around(about, q));
console.log(JSON.stringify({ marks, answers, tried: tries.length, lost, near: [one.close, one.hits[0].repo, one.hits.length, two.hits.length, two.hits.includes(part)] }));
"""


# A description, a search, and what should be shown before, in and after the mark
MARKS = [("A fast parser.", "parser", ["A fast ", "parser", "."]), ("Parsers for AT&T logs", "parser", ["", "Parsers", " for AT&T logs"]),
         ("It reads a very long line first, and then a video", "video", ["\u2026and then a ", "video", ""]), ("\u0130\u0130 parser", "parser", ["\u0130\u0130 parser", "", ""]), ("Nothing here", "parser", ["Nothing here", "", ""])]


def main():
    projects = [{"repo": repo, "words": f"{repo} {about}".lower()} for repo, about in PROJECTS.items()]
    done = subprocess.run(["node", "-e", SEARCH_SCRIPT + RUN.replace("ABOUT", json.dumps([m[:2] for m in MARKS]))], input=json.dumps({"projects": projects, "cases": CASES}), capture_output=True, text=True, encoding="utf-8")
    assert done.returncode == 0, done.stderr
    said = json.loads(done.stdout)
    failed = 0
    for (text, near, names, close), answer in zip(CASES, said["answers"], strict=True):
        if answer != [names, close]:
            failed += 1
            print(f"{text!r}, descriptions {near}: wanted {[names, close]}, got {answer}")
    print(f"{len(CASES) - failed} of {len(CASES)} searches are right")
    print(f"{len(said['lost'])} of {said['tried']} searches lost a project that has all the words {said['lost'][:5]}")
    assert said["marks"] == [m[2] for m in MARKS], said["marks"]
    assert said["near"] == NEAR, said["near"]
    return 1 if failed or said["lost"] else 0


if __name__ == "__main__":
    sys.exit(main())
