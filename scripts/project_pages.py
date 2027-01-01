"""A page and an RSS feed for each project with a tube on the home page, and one shared page that shows any other project of the map.

build_readme.py calls pages(). A popular project that we tried on any release keeps its page, so links and feeds go on working when
it loses a star. A feed is made from the newest records, so a result that changes and then changes back leaves no trace in it. Names and descriptions come from strangers. everything.py has escaped the descriptions already, and the feeds and the
compiler's errors are told in our own words only.
"""
import csv
import datetime
import email.utils
import html
import json
import re

import breaks
import everything
import popular
import release_report

REPOSITORY = "https://github.com/conorbronsdon/awesome-blood/blob/main/"
SHARED = "projects/any/"
NOTE = "The check reads the code for type and ownership errors. It says nothing about security or quality, and we may not have run the project."
# Folders that GitHub Pages leaves out, or that Windows can't make, so nobody there could clone this repository
AWKWARD = re.compile(r"(^|/)[._]|\.$|(^|/)(con|prn|aux|nul|com\d|lpt\d)(\.|/|$)", re.I)
SAYS = {"pass": "passes", "update": "passes after an update", "older": "doesn't pass"}
WHY = {"fork": "It's a fork, and we only try the original.", "list": "It's a list of projects, not a Blood program.", "no-package": "We found no <code>package.blood</code> file in it."}

STYLE = """.facts { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 8.5rem), 1fr)); gap: 1rem 1.5rem; margin: 0; }
.facts dt { color: var(--soft); font-size: .95rem; }
.facts dd { margin: 0; font-weight: 750; font-size: 1.15rem; overflow-wrap: anywhere; }"""

# The shared page. Everything it shows comes from strangers, so it goes in as text and never as HTML.
SCRIPT = """const $ = id => document.getElementById(id), own = new Map(%OWN%.map(name => [name.toLowerCase(), name]));
// The results of the few projects whose names can't be folders
const results = new Map(%RESULTS%), untried = [$('tube').innerHTML, $('answer').textContent, $('why').textContent];
const regions = %REGIONS%, number = n => Number(n).toLocaleString('en-US'), count = (n, one) => `${number(n)} ${one}${Number(n) === 1 ? '' : 's'}`;
const get = name => fetch('../../map/' + name).then(r => r.ok ? r.text() : Promise.reject(r.status)).then(text => text.split('\\n').slice(0, -1));
const files = {}, load = name => files[name] ??= get(name).catch(error => { delete files[name]; throw error; });
let turn = 0;
function say(title, text) { document.title = title + ' | Awesome Blood'; $('name').textContent = title; $('about').textContent = text; $('found').hidden = true; }
async function show() {
  const now = ++turn, repo = location.hash.slice(1), key = repo.toLowerCase();
  if (!/^[a-z0-9-]{1,39}\\/[\\w.-]{1,100}$/i.test(repo)) return say('Any Blood project', 'Search for a project on the home page, then open its name.');
  if (own.has(key)) return location.replace(`../${own.get(key)}/`);
  say(repo.split('/')[1], 'Looking it up\\u2026');
  try {
    const [most, partly] = await Promise.all([load('projects.txt'), load('partly.txt')]);
    const find = lines => lines.findIndex(line => line.split('\\t')[3].toLowerCase() === key), at = find(most), row = (at < 0 ? partly[find(partly)] : most[at])?.split('\\t');
    if (now !== turn) return;
    if (!row) return say(repo.split('/')[1], `We don't have ${repo} on the map. It may be new, private, renamed or not written in Blood. The map is updated every Monday.`);
    const [region, , stars, name] = row;
    say(name.split('/')[1], row[5] || '');
    $('github').href = 'https://github.com/' + name; $('github').textContent = name + ' on GitHub';
    const [tube, answer, why] = results.get(key) || untried;
    $('tube').innerHTML = tube; $('answer').textContent = answer; $('why').textContent = why;
    $('map').hidden = at < 0; $('map').href = '../../map/#' + name;
    const facts = [['Stars', number(stars)], ['Kind', regions[region]]];
    if (row[4]) facts.splice(1, 0, ['Blood', row[4] + '% of the code']);
    const fill = () => $('facts').replaceChildren(...facts.map(([what, value]) => { const box = document.createElement('div'), dt = document.createElement('dt'), dd = document.createElement('dd'); dt.textContent = what; dd.textContent = value; box.append(dt, dd); return box; }));
    fill();
    $('found').hidden = false;
    if (at < 0) return;
    // The rest is nice to have. The page is complete without it.
    load('about.txt').then(lines => { if (now === turn && lines.length === most.length + 1) $('about').textContent = lines[at + 1]; }).catch(() => {});
    load('details.tsv').then(lines => {
      const more = lines.slice(1).find(line => line.split('\\t')[0].toLowerCase() === key)?.split('\\t');
      if (now !== turn || !more) return;
      const [, files, lines_, forks, pushed, , share] = more;
      if (share) facts.splice(1, 0, ['Blood', share + '% of the code']);
      if (files && lines_) facts.push(['Size', `${count(files, 'file')}, ${count(lines_, 'line')}`]);
      if (forks) facts.push(['Forks', number(forks)]);
      if (/^\\d{4}-\\d\\d-\\d\\d$/.test(pushed)) facts.push(['Last push', new Date(pushed + 'T00:00Z').toLocaleDateString('en-GB', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' })]);
      fill();
    }).catch(() => {});
  } catch { if (now === turn) say(repo.split('/')[1], "The map's data didn't load. Try again in a moment."); }
}
addEventListener('hashchange', show);
show();"""


def read(path, empty):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else empty


def chosen(root, world):
    """The projects that get a page: every one with a tube, and those we tried once that are still on the map."""
    rows = {p["repo"].lower(): p for p in world["rows"]}
    tried = {repo.lower() for report in release_report.reports(root / "popular") for repo in report["projects"]}
    return [p for p in world["all"] if (p["repo"].lower() in rows or p["repo"].lower() in tried) and not AWKWARD.search(p["repo"])]


def address(repo, own):
    """Where a project's page is, from the top of the site. OWN has the lowercase names that have one of their own."""
    return f"projects/{html.escape(repo)}/" if repo.lower() in own else f"{SHARED}#{html.escape(repo)}"


def history(repo, package, reports):
    """What we found on each release, newest first, as (version, record), and what the oldest record says about the release before it."""
    found, earlier = [], None
    for report in reports:
        p = report["projects"].get(repo)
        if p and p["package"] == package and report["blood"] not in (version for version, _, _ in found):
            found.append((report["blood"], p, report["started"]))
            earlier = (report["before"], p["before"]) if p["before"] and report["before"] else None
    return found, earlier


def feed(repo, where, past, site):
    """An RSS feed with a line for each release, and one more if the result changed since we first tried it there."""
    name, items = repo.split("/")[1], ""
    for version, p, started in past:
        news = [(p["now"][0], "now")] if "now" in p and p["now"][0] != p["first"][0] else []
        for result, when in news + ([(p["first"][0], "first")] if "first" in p else []):
            # Only the projects that had a result before were tried on the report's first day
            date = email.utils.format_datetime(datetime.datetime.fromisoformat(started + "T00:00:00+00:00")) if when == "first" and p["before"] else ""
            text = f"{repo} {SAYS[result]} blood check on Blood {version}, on Linux." if result != "update" else f"{repo} passes blood check on Blood {version} after blood pkg update, on Linux."
            title = f"{name} {'now ' if when == 'now' else ''}{SAYS[result]} on Blood {version}"
            items += (f"<item><title>{html.escape(title)}</title><link>{html.escape(site + where)}</link><guid isPermaLink=\"false\">{html.escape(f'{repo}@{version}/{when}/{result}')}</guid>"
                      f"<description>{html.escape(text)}</description>{f'<pubDate>{date}</pubDate>' if date else ''}</item>\n")
    return (f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel>\n<title>{html.escape(name)} on Blood</title>\n<link>{html.escape(site + where)}</link>\n'
            f"<description>Whether {html.escape(repo)} passes blood check on each Blood release.</description>\n{items}</channel></rss>\n")


def pages(root, items, world, info, day, causes, tools):
    """The files, by path. ITEMS are the rows of projects.tsv with a page, and CAUSES says if the page about errors exists.
    TOOLS is what build_readme.py shares: page, prose, tube, result, ANSWERS, BADGES and SITE."""
    page, prose, tube, state, answers, labels, site = tools
    blood, ours = info["blood"], {r["repo"].lower(): r for r in items}
    found = read(root / "popular.json", {"blood": None, "projects": []})
    others = {r["repo"].lower(): r for r in found["projects"]} if found["blood"] == blood else {}
    errors = {r["repo"].lower(): r for r in read(root / f"errors/{blood}.json", {"projects": []})["projects"]} if causes else {}
    records = [[r | {"projects": {repo.lower(): p for repo, p in r["projects"].items()}} for r in release_report.reports(root / folder)] for folder in ("", "popular")]
    records = sorted((r for kind in records for r in kind), key=lambda r: [int(n) for n in r["blood"].split(".")], reverse=True)  # Our list's come first for a release
    details = {r["name"].lower(): r for r in csv.DictReader(everything.read(root / "map/details.tsv"), delimiter="\t", quoting=csv.QUOTE_NONE)}
    drawn = {line.split("\t")[3].lower() for line in everything.read(root / "map/projects.txt")}
    number = lambda text: f"{int(text):,}" if re.fullmatch(r"\d+", text or "") else ""
    out, mine, tubes = {}, chosen(root, world), {p["repo"].lower() for p in world["rows"]}

    for p in mine:
        key, listed = p["repo"].lower(), ours.get(p["repo"].lower())
        repo, name, more = html.escape(p["repo"]), html.escape(p["repo"].split("/")[1]), details.get(key, {})
        where = f"projects/{p['repo']}/"
        got = {"result": p["result"], "commit": listed["commit"], "package": listed["package"]} if listed else others.get(key, {"result": None, "commit": None, "package": None})
        package = got["package"] or next((r["projects"][key]["package"] for r in records if key in r["projects"]), None)
        past, earlier = history(key, package, records)
        result, tried = p["result"], past[0][1] if past and past[0][0] == blood else {}
        left = not listed and key not in tubes and "now" in tried  # We have a result, but don't try it any more
        if left:
            result, got = tried["now"][0], {"result": tried["now"][0], "commit": tried["now"][1], "package": package}
        at = lambda commit: f'<a href="https://github.com/{repo}/tree/{commit}">commit {commit[:7]}</a>'
        folder = f"only the package in <code>{html.escape(package)}</code>, at " if package not in (None, ".", "-") else ""
        short, long = answers[result]
        quiet = tried.get("silent")
        if result != "untested":
            long += f" We checked {folder}{at(got['commit'])} on Linux."
            if left:
                long += " It's below our limits for popular projects now, so we don't try it any more."
            elif quiet:
                long += f" Our latest check, on {release_report.day(quiet[2])}, gave no answer: {release_report.REASONS[quiet[0]]}."
        elif got["result"] in WHY:
            long = WHY[got["result"]]
        elif package == "-":
            long = "We don't know of a package in it that we can check."
        elif quiet:
            long = f"We tried it on {release_report.day(quiet[2])}, but got no answer: {release_report.REASONS[quiet[0]]}."
        elif folder:
            long += f" The package we check is in <code>{html.escape(package)}</code>."
        about = prose(listed["description"]) if listed else p["about"]
        links = f'<a href="https://github.com/{repo}">{repo} on GitHub</a>' + (f'<a href="../../../map/#{repo}">Find it on the whale map</a>' if key in drawn else "") + '<a href="feed.xml">RSS feed of its results</a>'
        body = f'<h1>{name}</h1>\n<p>{about}</p>\n<p class="links">{links}</p>\n'
        if not listed:
            body += f'<p class="soft">This project isn\'t on <a href="../../">our list</a>. It has a page because it has, or had, {popular.STARS} or more stars. That isn\'t a recommendation, and nobody submitted or vetted it.</p>\n'
        again = "" if left else f" Every project with a result is tried again each week. The last full check was on {day}{', and newer entries were checked when they were added' if listed else ''}."
        error = errors.get(key)
        why = ""
        if result == "older" and error and error["commit"] == got["commit"]:
            kinds = breaks.classify(error["message"])
            why = "".join(f'<li><a href="../../../{breaks.WHERE}#{c.key.replace("_", "-")}">{html.escape(c.title)}</a></li>\n' for c in breaks.CAUSES if c.key in kinds)
            why = f"<p>The compiler's errors include:</p>\n<ul>\n{why}</ul>\n" if why else f'<p>The start of the compiler\'s message has none of <a href="../../../{breaks.WHERE}">the common errors</a> we explain.</p>\n'
        body += f"""<section class="card">
<h2>Does it pass on Blood {blood}?</h2>
<div class="verdict">{tube(result)}<p class="answer">{short}</p></div>
<p>{long}</p>
{why}<p class="soft">{NOTE}{again}</p>
</section>
"""
        lines = "".join(f'<li><div>{tube(r["now"][0] if "now" in r else "untested")}</div><div><strong>Blood {version}</strong>: {answers[r["now"][0]][0].lower() + ", at " + at(r["now"][1]) if "now" in r else "no answer"}</div></li>\n' for version, r, _ in past)
        if earlier:
            lines += f'<li><div>{tube(earlier[1][0])}</div><div><strong>Blood {earlier[0]}</strong>: {answers[earlier[1][0]][0].lower()}, at {at(earlier[1][1])}</div></li>\n'
        if lines.count("<li>") > 1 or result == "untested" and lines:  # One line would only repeat the answer above
            body += f'<section class="card">\n<h2>On each release</h2>\n<p class="soft">The last answer we got on each. The commits can differ, so a change isn\'t always because of Blood.</p>\n<ul class="results">\n{lines}</ul>\n</section>\n'
        size = f"{number(more['files'])} files, {number(more['lines'])} lines" if number(more.get("files")) and number(more.get("lines")) else ""
        share = more.get("share") or ("" if p["share"] is None else f"{p['share']:g}")
        before = world["before"]
        gained = f' <span class="soft">{p["gained"]:+,} since {before.day} {before:%B}</span>' if p["gained"] and before else ""
        pushed = release_report.day(more["pushed"]) if more.get("pushed") else ""
        facts = [("Stars", "" if p["stars"] is None else f"{p['stars']:,}{gained}"), ("Blood", share and f"{html.escape(share)}% of the code"), ("Kind", p["kind"]), ("Size", size), ("Forks", number(more.get("forks"))), ("Last push", pushed)]
        body += ('<section class="card">\n<h2>About the project</h2>\n<dl class="facts">\n' + "".join(f"<div><dt>{what}</dt><dd>{value}</dd></div>\n" for what, value in facts if value)
                 + '</dl>\n<p class="soft">Numbers from the last map update. The kind is often a guess from the name and description.</p>\n</section>\n')
        if listed:
            code = f"[![Blood check](https://raw.githubusercontent.com/conorbronsdon/awesome-blood/main/badges/{p['repo']}.svg)]({site}{where})"
            body += f"""<section class="card">
<h2>Is this yours? Add the badge</h2>
<p><img src="../../../badges/{repo}.svg" alt="Blood {blood}: {labels[result][0]}" height="20"></p>
<p>It follows the newest result and links to this page.</p>
<pre>{html.escape(code)}</pre>
<p class="soft">Did a Blood release break it? The <a href="{REPOSITORY}update-kit/README.md">update kit</a> can help.</p>
</section>
"""
            near = "".join(f'<li><a href="../../{html.escape(o["repo"])}/">{html.escape(o["repo"].split("/")[1])}</a>: {answers[state(o)][0].lower()}</li>\n' for o in items if o["section"] == listed["section"] and o is not listed)
            if near:
                body += f'<section class="card">\n<h2>More in {html.escape(listed["section"])}</h2>\n<ul>\n{near}</ul>\n</section>\n'
        else:
            body += f"""<section class="card">
<h2>Is this yours?</h2>
<p><a href="{REPOSITORY}CONTRIBUTING.md">Add it to our list</a> with one line, and it gets a badge. If a Blood release broke it, the <a href="{REPOSITORY}update-kit/README.md">update kit</a> can help.</p>
</section>
"""
        plain = re.sub("[*`]", "", listed["description"]) if listed else html.unescape(p["about"])
        out[root / where / "index.html"] = page(where, f"{p['repo'].split('/')[1]}: does it pass on Blood {blood}?", f"{plain} Blood {blood}: {labels[result][0]}.".strip(), body, style=STYLE)
        out[root / where / "feed.xml"] = feed(p["repo"], where, past, site)

    own = {p["repo"].lower() for p in mine}
    results = [[p["repo"].lower(), [tube(p["result"]), answers[p["result"]][0], f"This is our newest result on Blood {blood}. The project's name can't be a folder here, so it has no page of its own."]] for p in world["rows"] if p["repo"].lower() not in own and p["result"] != "untested"]
    values = {"OWN": [p["repo"] for p in mine], "RESULTS": results, "REGIONS": everything.REGIONS}
    script = re.sub("%([A-Z]+)%", lambda m: json.dumps(values[m[1]]).replace("<", "\\u003c"), SCRIPT)  # In one go, because a name can hold anything
    body = f"""<h1 id="name">Any Blood project</h1>
<p id="about">This page needs JavaScript. Without it, use the <a href="../">list of results</a>.</p>
<div id="found" hidden>
<p class="links"><a id="github" href="https://github.com/">GitHub</a><a id="map" href="../../map/">Find it on the whale map</a></p>
<section class="card">
<h2>Does it pass on Blood {blood}?</h2>
<div class="verdict"><span id="tube">{tube("untested")}</span><p id="answer" class="answer">{answers["untested"][0]}</p></div>
<p id="why">We check the projects on our list, and popular ones with {popular.STARS} or more stars that are at least {popular.LEAST}% Blood. We haven't tried this one.</p>
</section>
<section class="card">
<h2>About the project</h2>
<dl id="facts" class="facts"></dl>
<p class="soft">Numbers from the last map update. The kind is often a guess from the name and description.</p>
</section>
<section class="card">
<h2>Is this yours?</h2>
<p><a href="{REPOSITORY}CONTRIBUTING.md">Add it to our list</a> with one line. We'll check it on each Blood release, and it gets a page and a badge of its own.</p>
</section>
</div>"""
    out[root / SHARED / "index.html"] = page(SHARED, "Any Blood project", "Look up any project on the map of the Blood programming language's ecosystem.", body, script, style=STYLE + "\n#found:not([hidden]) { display: grid; gap: 1rem; }")
    return out
