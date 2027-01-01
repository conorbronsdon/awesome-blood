#!/usr/bin/env python3
"""Write the results in README.md, a badge and a page for each Blood project, a page for each
release, the home page, the files for coding agents and sitemap.xml, from projects.tsv,
checked.json, popular.json, releases/ and the data in map/.

--check fails if they differ or a row is malformed.
"""
import csv
import datetime
import html
import json
import re
import sys
from pathlib import Path

import breaks
import how_to
import release_report
import site_pages

ROOT = Path(__file__).resolve().parent.parent
MARKS = {"pass": "✅", "update": "🔧", "older": "🕰️", "untested": "➖", "other": "➖"}
BADGES = {"pass": ("passes check", "#1a7f37"), "update": ("passes after update", "#1a7f37"), "older": ("doesn't pass", "#6e7781"), "untested": ("not checked", "#6e7781")}
START, END = "<!-- projects:start -->\n", "<!-- projects:end -->"
CHECKED = "<!-- checked:start -->\n", "<!-- checked:end -->"
SITE = "https://conorbronsdon.github.io/awesome-blood/"
# What a page says about each result: the short answer, then what it means.
ANSWERS = {
    "pass": ("Passes", "It passes <code>blood check</code> as published."),
    "update": ("Passes after an update", "It passes <code>blood check</code> after <code>blood pkg update</code>, which moves the project to this release's packages."),
    "older": ("Doesn't pass", "It doesn't pass <code>blood check</code> on this release on Linux. It may be fine on the release or system it was written for, so check its README."),
    "untested": ("Not checked", "We have no result for this release."),
}
# Stars change without a new result, so the page looks them up in the weekly map.
STARS = """fetch('../../../map/projects.txt').then(r => r.ok ? r.text() : '').then(text => {
  const name = document.body.dataset.repo.toLowerCase();
  const row = text.split('\\n').map(line => line.trim().split('\\t')).find(r => (r[3] || '').toLowerCase() === name);
  if (!row || !/^\\d+$/.test(row[2])) return;
  document.getElementById('stars').textContent = `${Number(row[2]).toLocaleString('en-US')} ${row[2] === '1' ? 'star' : 'stars'} at the last map update`;
  const link = document.getElementById('map');
  link.href = '../../../map/#' + row[3];
  link.textContent = 'Find it on the whale map';
}).catch(() => {});"""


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
        if r["status"] in BADGES and re.search(r"(^|/)[._]", r["repo"]):
            sys.exit(f"projects.tsv: GitHub Pages leaves out folders that start with a dot or underscore: {r['repo']}")
        seen.add(r["repo"].lower())
    return out


def tables(items):
    text, info = "", last_check()[0]
    for section in dict.fromkeys(r["section"] for r in items):
        text += f"## {section}\n\n| | Project | What it does |\n| :-: | --- | --- |\n"
        for r in items:
            if r["section"] == section:
                name = r["repo"].split("/")[1]
                mark = f"[{MARKS[result(r, info)]}]({SITE}projects/{r['repo']}/)" if r["status"] in BADGES else MARKS[r["status"]]
                text += f"| {mark} | [{name}](https://github.com/{r['repo']}) | {r['description']} |\n"
        text += "\n"
    return text


def last_check():
    info = json.loads((ROOT / "checked.json").read_text(encoding="utf-8"))
    day = datetime.date.fromisoformat(info["date"])
    if not re.fullmatch(r"\d+\.\d+\.\d+", info["blood"]):
        sys.exit("checked.json: bad Blood version")
    return info, f"{day.day} {day:%B %Y}"


def checked():
    info, day = last_check()
    return f"**Last full check: {day}, with Blood {info['blood']} on Linux.** Newer entries were checked when they were added, unless they have a ➖.\n"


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
            message, color = BADGES[result(r, info)]
            out[ROOT / "badges" / f"{r['repo']}.svg"] = badge(f"Blood {info['blood']}", message, color)
    return out


def result(r, info):
    """The result to show. A project that gave no answer on this release has none, whatever it had before."""
    return "untested" if r["repo"] in info.get("unanswered", []) else r["status"]


def prose(text):
    """A description from projects.tsv as HTML. Only *emphasis* and `code` mean anything."""
    text = html.escape(text)
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", re.sub(r"\*([^*]+)\*", r"<em>\1</em>", text))


# The button to this repository, with the same mark as the map's. stats/index.html has it too.
STAR = ('<a class="star" href="https://github.com/conorbronsdon/awesome-blood" aria-label="Star Awesome Blood on GitHub">'
        '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27s1.36.09 2 .27c1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8z"/></svg>'
        'Star</a>')


def menu(where):
    """The links at the top of every page. stats/index.html has the same ones."""
    up = "../" * where.count("/")
    links = [("projects/", "Results"), ("map/", "Map"), ("stats/", "Stats"), ("agents/", "Agents")]
    return (f'<nav aria-label="Site"><a class="home" href="{up or "./"}" aria-label="Awesome Blood, home"{"" if where else " aria-current=page"}>Awesome Blood</a>{STAR}'
            + "".join(f'<a href="{up}{to}"{" aria-current=page" if to == where else ""}>{name}</a>' for to, name in links)
            + '<a href="https://github.com/conorbronsdon/awesome-blood/blob/main/CONTRIBUTING.md">Add yours</a></nav>')


def tube(state):
    """The small picture of a result. The words beside it say the same."""
    return f'<span class="t small {state}" aria-hidden="true"><i></i></span>'


def page(where, title, about, body, script="", repo="", style=""):
    up = "../" * where.count("/")
    title, about, link = html.escape(title), html.escape(about), html.escape(SITE + where)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; object-src 'none'; base-uri 'none'; form-action 'none'">
<title>{title}</title>
<meta name="description" content="{about}">
<link rel="canonical" href="{link}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{about}">
<meta property="og:type" content="website">
<meta property="og:url" content="{link}">
<meta property="og:image" content="{SITE}art/card.jpg">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{up}map/icon.svg">
<meta name="theme-color" content="#261016">
<link rel="preload" href="{up}site/archivo.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{up}site/site.css">
{f"<style>{chr(10)}{style}{chr(10)}</style>{chr(10)}" if style else ""}</head>
<body{f' data-repo="{html.escape(repo)}"' if repo else ""}>
{menu(where)}
<main>
{body}
</main>
{f"<script>{chr(10)}{script}{chr(10)}</script>{chr(10)}" if script else ""}</body>
</html>
"""


def pages(items):
    """The pages, by path: one for each Blood program on the list, one that lists them all, one for each release, the home page, the files for agents, and the sitemap."""
    info, day = last_check()
    blood, items = info["blood"], [r for r in items if r["status"] in BADGES]
    out = {}
    note = "The check reads the code for errors. It says nothing about security or quality, and we may not have run the project."
    for r in items:
        repo, name, state = html.escape(r["repo"]), r["repo"].split("/")[1], result(r, info)
        short, long = ANSWERS[state]
        commit = f'<a href="https://github.com/{repo}/tree/{r["commit"]}">commit {r["commit"][:7]}</a>'
        if state == "untested":
            commit = f" The package we check is in <code>{html.escape(r['package'])}</code>." if r["package"] not in (".", "-") else ""
        elif r["package"] == ".":
            commit = f" We checked {commit} on Linux."
        else:
            commit = f" We checked only the package in <code>{html.escape(r['package'])}</code>, at {commit} on Linux."
        near = [o for o in items if o["section"] == r["section"] and o is not r]
        others = "".join(f'<li><a href="../../{html.escape(o["repo"])}/">{html.escape(o["repo"].split("/")[1])}</a>: {ANSWERS[result(o, info)][0].lower()}</li>\n' for o in near)
        badge_text = f"[![Blood check](https://raw.githubusercontent.com/conorbronsdon/awesome-blood/main/badges/{r['repo']}.svg)]({SITE}projects/{r['repo']}/)"
        body = f"""<h1>{html.escape(name)}</h1>
<p>{prose(r["description"])}</p>
<p class="links"><a href="https://github.com/{repo}">{repo} on GitHub</a><a id="map" href="../../../map/">The whale map</a><span id="stars" class="soft"></span></p>
<section class="card">
<h2>Does it pass on Blood {blood}?</h2>
<div class="verdict">{tube(state)}<p class="answer">{short}</p></div>
<p>{long}{commit}</p>
<p class="soft">{note} Every project with a result is tried again each week. The last full check was on {day}, and newer entries were checked when they were added.</p>
</section>
<section class="card">
<h2>Is this yours? Add the badge</h2>
<p><img src="../../../badges/{repo}.svg" alt="Blood {blood}: {BADGES[state][0]}" height="20"></p>
<p>It follows the newest result and links to this page.</p>
<pre>{html.escape(badge_text)}</pre>
<p class="soft">Did a Blood release break it? The <a href="https://github.com/conorbronsdon/awesome-blood/blob/main/update-kit/README.md">update kit</a> can help.</p>
</section>
"""
        if others:
            body += f'<section class="card">\n<h2>More in {html.escape(r["section"])}</h2>\n<ul>\n{others}</ul>\n</section>\n'
        where = f"projects/{r['repo']}/"
        about = f"{re.sub('[*`]', '', r['description'])} Blood {blood}: {BADGES[state][0]}."
        out[ROOT / where / "index.html"] = page(where, f"{name}: does it pass on Blood {blood}?", about, body, STARS, r["repo"])

    releases = release_report.pages(ROOT, {r["repo"]: r["package"] for r in items}, page)
    out |= releases
    report = ROOT / f"releases/{blood}/index.html" in releases
    try:
        causes = breaks.pages(ROOT, blood, page)
    except ValueError as e:  # Nobody's submission should wait for this page.
        causes = {}
        print(f"Left out the page about errors: {e}", file=sys.stderr)
    releases |= causes
    out |= causes
    states = [result(r, info) for r in items]
    body = f"""<h1>Which Blood projects pass on {blood}?</h1>
<p>{states.count("pass")} of the {len(items)} Blood projects on our list pass <code>blood check</code> as published, and {states.count("update")} more pass after <code>blood pkg update</code>. {states.count("older")} don't pass on Linux, and {states.count("untested")} have no result.</p>
<p class="soft">Every project with a result is tried again each week. The last full check was on {day}, and newer entries were checked when they were added. The check reads the code for errors. It says nothing about security or quality, and we may not have run a project.</p>
"""
    if report:
        body += f'<p><a href="../releases/{blood}/">What changed with Blood {blood}</a>: the projects that stopped passing, the ones that only need an update, and the ones that were fixed.</p>\n'
    if causes:
        body += f'<p><a href="../{breaks.WHERE}">What breaks Blood code on {blood}</a>: the most common errors, and how to fix them.</p>\n'
    for section in dict.fromkeys(r["section"] for r in items):
        body += f'<section class="card">\n<h2>{html.escape(section)}</h2>\n<ul class="results">\n'
        for r in items:
            if r["section"] == section:
                body += f'<li>{tube(result(r, info))}<div><a href="{html.escape(r["repo"])}/">{html.escape(r["repo"].split("/")[1])}</a>: {ANSWERS[result(r, info)][0].lower()}. <span class="soft">{prose(r["description"])}</span></div></li>\n'
        body += "</ul>\n</section>\n"
    out[ROOT / "projects/index.html"] = page("projects/", f"Which Blood projects pass on {blood}?", f"What blood check says about {len(items)} projects written in the Blood programming language, tried again every week on the current release.", body)
    out |= site_pages.pages(ROOT, items, lambda r: result(r, info), info, day, next((r for r in release_report.reports(ROOT) if r["blood"] == blood), None), page, prose, ANSWERS, SITE)
    guides = how_to.pages(ROOT, page)
    out |= guides
    links = ["", "map/", "stats/", "projects/", "agents/", *(f"{p.parent.relative_to(ROOT).as_posix()}/" for p in [*releases, *guides]), *(f"projects/{r['repo']}/" for r in items)]
    out[ROOT / "sitemap.xml"] = ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                 + "".join(f"  <url><loc>{SITE}{link}</loc></url>\n" for link in links) + "</urlset>\n")
    return out


def put(text, marks, body):
    head, rest = text.split(marks[0])
    return head + marks[0] + body + marks[1] + rest.split(marks[1])[1]


def main():
    path = ROOT / "README.md"
    old = path.read_text(encoding="utf-8")
    new = put(put(old, CHECKED, checked()), (START, END), "\n" + tables(rows()))
    files = badges(rows()) | pages(rows())
    there = {p for kind in ("badges/*/*.svg", "projects/*/*/index.html", "projects/index.html", "releases/*/index.html", "how-to/index.html", "how-to/*/index.html", "index.html", "agents/*", "llms.txt", "sitemap.xml") for p in ROOT.glob(kind)}
    if "--check" in sys.argv[1:]:
        if new != old or there != set(files) or any(p.read_text(encoding="utf-8") != text for p, text in files.items()):
            sys.exit("README.md, a badge or a page is out of date: run python3 scripts/build_readme.py")
        return
    for gone in there - set(files):
        gone.unlink()
    for p, text in files.items():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    path.write_text(new, encoding="utf-8")


if __name__ == "__main__":
    main()
