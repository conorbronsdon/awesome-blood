"""A page and an RSS feed for each project with a tube on the home page, and one shared page that shows any other project of the map.

build_readme.py calls pages(). A popular project that we tried on any release keeps its page, so links and feeds go on working when
it loses a star. A feed is made from the newest records, so a result that changes and then changes back leaves no trace in it. Names and descriptions come from strangers. everything.py has escaped the descriptions already, and the feeds and the
compiler's errors are told in our own words only.
"""
import csv
import html
import json
import re

import breaks
import everything
import popular
import release_report

REPOSITORY = "https://github.com/conorbronsdon/awesome-blood/blob/main/"
SHARED = "projects/any/"
MORE = 6  # Neighbours on the list that a page links to
NOTE = "The check reads the code for type and ownership errors. It says nothing about security or quality, and we may not have run the project."
# Folders that GitHub Pages leaves out, that Windows can't make, so nobody there could clone this repository, or that look like a page
AWKWARD = re.compile(r"(^|/)[._]|\.(/|$)|(^|/)(con|prn|aux|nul|com\d|lpt\d)(\.|/|$)|(^|/)(index\.html|feed\.xml)(/|$)", re.I)
SAYS = {"pass": "passes", "update": "passes after an update", "older": "doesn't pass"}
WHY = {"fork": "It's a fork, and we only try the original.", "list": "It's a list of projects, not a Blood program.", "no-package": "We found no <code>package.blood</code> file in it."}

STYLE = """.near { columns: 2 20rem; column-gap: 3rem; }
.near li { grid-template-columns: auto minmax(0, 1fr) auto; align-items: center; break-inside: avoid; border-top: 0; border-bottom: 1px solid var(--line); }
.near .t { --w: .9rem; --h: 2.2rem; margin: 0; }
.owner { margin-bottom: -.8rem; color: var(--soft); font-weight: 650; }
.verdict .answer { font-size: clamp(1.7rem, 5vw, 2.3rem); }
.check { display: grid; gap: .6rem; max-width: 46rem; margin-block: .6rem; }
.links { align-items: center; }
.facts { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 8.5rem), 1fr)); gap: 1rem 1.5rem; margin: 0; }
.facts dt { color: var(--soft); font-size: .95rem; }
.facts dd { margin: 0; font-weight: 750; font-size: 1.15rem; overflow-wrap: anywhere; }
.facts .soft { display: block; font-weight: 500; }
.past { margin: 0; padding: 0; list-style: none; }
.past li { display: grid; grid-template-columns: auto 4rem minmax(0, 1fr) auto; gap: 0 1rem; align-items: center; padding-block: .6rem; }
.past li + li { border-top: 1px solid var(--line); }
.badge { display: flex; flex-wrap: wrap; align-items: center; gap: .8rem 1.2rem; }
@media (max-width: 30rem) {
  .past li { grid-template-columns: auto minmax(0, 1fr) auto; }
  .past .t { grid-row: 1 / 3; }
  .past a { grid-area: 1 / 3; }
  .past span:not([class]) { grid-area: 2 / 2 / auto / -1; }
}"""

LIST_STYLE = """.tools { position: sticky; z-index: 2; top: 0; display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 15rem); gap: .6rem; margin-inline: -.5rem; padding: .8rem .5rem; background: var(--bg); }
.tools input { width: 100%; height: 3rem; padding-inline: 1rem; border: 0; background: var(--ink); color: #240d12; color-scheme: light; font-weight: 600; }
.tools input::placeholder { color: #7a5550; }
.tools select { width: 100%; height: 3rem; padding-inline: .7rem; }
html { scroll-padding-top: 5rem; }
.part { scroll-margin-top: .5rem; }
.tools + .part { margin-top: .4rem; border-top: 0; }
.head { display: flex; flex-wrap: wrap; align-items: baseline; gap: .2rem 1rem; }
@media (max-width: 44rem) { .tools { grid-template-columns: minmax(0, 3fr) minmax(0, 2fr); } }"""

LIST_SCRIPT = """const $ = id => document.getElementById(id), lines = [...document.querySelectorAll('.rows li')], parts = [...document.querySelectorAll('.kind')], counts = [...document.querySelectorAll('.key button')];
const text = lines.map(li => (li.dataset.repo + ' ' + li.textContent).toLowerCase());
let want = '';
function show() {
  const words = $('q').value.toLowerCase().split(/\\s+/).filter(Boolean);
  let n = 0;
  lines.forEach((li, i) => { li.hidden = !((!want || li.dataset.result === want) && words.every(word => text[i].includes(word))); n += !li.hidden; });
  for (const part of parts) part.hidden = !part.querySelector('li:not([hidden])');
  for (const b of counts) b.setAttribute('aria-pressed', b.value === want);
  $('none').hidden = n > 0;
  $('told').textContent = n === 1 ? '1 project' : n + ' projects';
}
for (const b of counts) { b.disabled = false; b.addEventListener('click', () => { want = want === b.value ? '' : b.value; show(); }); }
$('q').addEventListener('input', show);
// The arrow keys change a closed menu on Windows, so it keeps its choice until the reader leaves it. Tab then goes into that part.
$('jump').addEventListener('change', () => {
  const part = $($('jump').value);
  if (!part) return;
  if (part.hidden) { want = $('q').value = ''; show(); }
  part.scrollIntoView();
});
$('jump').addEventListener('keydown', e => { if (e.key === 'Tab' && !e.shiftKey && $('jump').value) $($('jump').value).querySelector('h2').focus({ preventScroll: true }); });
for (const leave of ['blur', 'pointerdown']) $('jump').addEventListener(leave, () => { $('jump').value = ''; });
$('tools').hidden = $('only').hidden = false;
if ($('q').value) show(); // The browser can bring back a search"""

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
    $('github').href = 'https://github.com/' + name;
    const [tube, answer, why] = results.get(key) || untried;
    $('tube').innerHTML = tube; $('answer').textContent = answer; $('why').textContent = why;
    $('map').hidden = at < 0; $('map').href = '../../map/#' + name;
    const facts = [['Stars', number(stars)], ['Kind', regions[region]]];
    if (row[4]) facts.splice(1, 0, ['Blood', row[4] + '% of the code']);
    const fill = () => $('facts').replaceChildren(...facts.filter(([what], i) => facts.findIndex(f => f[0] === what) === i).map(([what, value]) => { const box = document.createElement('div'), dt = document.createElement('dt'), dd = document.createElement('dd'); dt.textContent = what; dd.textContent = value; box.append(dt, dd); return box; }));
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


def slug(section):
    return "in-" + re.sub("[^a-z0-9]+", "-", section.lower()).strip("-")


def called(r, items):
    """Its name on the list, with the owner if another project there has the same name."""
    name = r["repo"].split("/")[1]
    return html.escape(r["repo"] if sum(o["repo"].split("/")[1].lower() == name.lower() for o in items) > 1 else name)


def date(text):
    """A day from the map, which has it from others. A bad one isn't worth a failed build."""
    try:
        return release_report.day(text or "")
    except ValueError:
        return ""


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
        if p and p["package"] == package and report["blood"] not in (version for version, _ in found):
            found.append((report["blood"], p))
            earlier = (report["before"], p["before"]) if p["before"] and report["before"] else None
    return found, earlier


def feed(repo, where, past, site):
    """An RSS feed with a line for each release, and one more if the result changed since we first tried it there. It has no dates,
    because the records don't say when we got each answer."""
    name, items = repo.split("/")[1], ""
    for version, p in past:
        news = [(p["now"][0], "now")] if "now" in p and p["now"][0] != p["first"][0] else []
        for result, when in news + ([(p["first"][0], "first")] if "first" in p else []):
            text = f"{repo} {SAYS[result]} blood check on Blood {version}, on Linux." if result != "update" else f"{repo} passes blood check on Blood {version} after blood pkg update, on Linux."
            title = f"{name} {'now ' if when == 'now' else ''}{SAYS[result]} on Blood {version}"
            items += (f"<item><title>{html.escape(title)}</title><link>{html.escape(site + where)}</link><guid isPermaLink=\"false\">{html.escape(f'{repo}@{version}/{when}/{result}')}</guid>"
                      f"<description>{html.escape(text)}</description></item>\n")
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
    records = [[r | {"projects": {repo.lower(): p for repo, p in r["projects"].items()}} for r in release_report.reports(root / folder)] for folder in ("", "popular")]  # Our list's, then the others'
    details = {r["name"].lower(): r for r in csv.DictReader(everything.read(root / "map/details.tsv"), delimiter="\t", quoting=csv.QUOTE_NONE)}
    drawn = {line.split("\t")[3].lower() for line in everything.read(root / "map/projects.txt")}
    number = lambda text: f"{int(text):,}" if re.fullmatch(r"\d+", text or "") else ""
    out, mine, tubes = {}, chosen(root, world), {p["repo"].lower() for p in world["rows"]}

    for p in mine:
        key, listed = p["repo"].lower(), ours.get(p["repo"].lower())
        repo, name, more = html.escape(p["repo"]), html.escape(p["repo"].split("/")[1]), details.get(key, {})
        where = f"projects/{p['repo']}/"
        got = {"result": p["result"], "commit": listed["commit"], "package": listed["package"]} if listed else others.get(key, {"result": None, "commit": None, "package": None})
        package = got["package"] or next((r["projects"][key]["package"] for r in records[1] if key in r["projects"]), None)
        past, earlier = history(key, package, records[not listed])
        result, tried = p["result"], past[0][1] if past and past[0][0] == blood else {}
        left = not listed and key not in tubes  # We tried it once, but don't any more
        if left and "now" in tried:
            result, got = tried["now"][0], {"result": tried["now"][0], "commit": tried["now"][1], "package": package}
        at = lambda commit: f'<a href="https://github.com/{repo}/tree/{commit}">commit {commit[:7]}</a>'
        folder = f"only the package in <code>{html.escape(package)}</code>, at " if package not in (None, ".", "-") else ""
        short, long = answers[result]
        quiet = tried.get("silent")
        if result != "untested":
            long += f" We checked {folder}{at(got['commit'])} on Linux."
            if quiet and not left:
                long += f" Our latest check, on {release_report.day(quiet[2])}, gave no answer: {release_report.REASONS[quiet[0]]}."
        elif got["result"] in WHY:
            long = WHY[got["result"]]
        elif package == "-":
            long = "We don't know of a package in it that we can check."
        elif quiet:
            long = f"We tried it on {release_report.day(quiet[2])}, but got no answer: {release_report.REASONS[quiet[0]]}."
        elif folder:
            long += f" The package we check is in <code>{html.escape(package)}</code>."
        if left:
            long += " It's below our limits for popular projects now, so we don't try it any more."
        about = prose(listed["description"]) if listed else p["about"]
        links = f'<a class="button" href="https://github.com/{repo}">See it on GitHub</a>' + (f'<a href="../../../map/#{repo}">Find it on the whale map</a>' if key in drawn else "") + '<a href="feed.xml">RSS feed of its results</a>'
        again = "" if left else f" Every project with a result is tried again each week. The last full check was on {day}{', and newer entries were checked when they were added' if listed else ''}."
        error = errors.get(key)
        why = ""
        if result == "older" and error and error["commit"] == got["commit"]:
            kinds = breaks.classify(error["message"])
            why = "".join(f'<li><a href="../../../{breaks.WHERE}#{c.key.replace("_", "-")}">{html.escape(c.title)}</a></li>\n' for c in breaks.CAUSES if c.key in kinds)
            why = f"<p>The compiler's errors include:</p>\n<ul>\n{why}</ul>\n" if why else f'<p>The start of the compiler\'s message has none of <a href="../../../{breaks.WHERE}">the common errors</a> we explain.</p>\n'
        body = f'''<p class="owner">{html.escape(p["repo"].split("/")[0])} /</p>
<h1>{name}</h1>
<p>{about}</p>
<div class="check">
<div class="verdict">{tube(result)}<p class="answer">{short} on Blood {blood}</p></div>
<p>{long}</p>
{why}<p class="links">{links}</p>
<p class="soft">{NOTE}{again}</p>
</div>
'''
        line = lambda version, result, commit: f'<li>{tube(result)}<strong>{version}</strong><span>{answers[result][0] if commit else "No answer"}</span>{at(commit) if commit else ""}</li>\n'
        lines = "".join(line(version, *r["now"]) if "now" in r else line(version, "untested", None) for version, r in past)
        if earlier:
            lines += line(earlier[0], *earlier[1])
        body += '<div class="two">\n'
        if lines.count("<li>") > 1 or lines and not tried:  # One line would only repeat the answer above
            body += f'<section class="part">\n<h2>On each release</h2>\n<ul class="past">\n{lines}</ul>\n<p class="soft">The last answer we got on each. The commits can differ, so a change isn\'t always because of Blood.</p>\n</section>\n'
        size = f'{number(more["files"])} files <span class="soft">{number(more["lines"])} lines</span>' if number(more.get("files")) and number(more.get("lines")) else ""
        share = more.get("share") or ("" if p["share"] is None else f"{p['share']:g}")
        before = world["before"]
        gained = f' <span class="soft">{p["gained"]:+,} since {before.day} {before:%B}</span>' if p["gained"] and before else ""
        pushed = date(more.get("pushed"))
        facts = [("Stars", "" if p["stars"] is None else f"{p['stars']:,}{gained}"), ("Blood", share and f'{html.escape(share)}% <span class="soft">of the code</span>'), ("Kind on the map", p["kind"]), ("Size", size), ("Forks", number(more.get("forks"))), ("Last push", pushed)]
        body += ('<section class="part">\n<h2>About the project</h2>\n<dl class="facts">\n' + "".join(f"<div><dt>{what}</dt><dd>{value}</dd></div>\n" for what, value in facts if value)
                 + '</dl>\n<p class="soft">Numbers from the last map update. The kind is often a guess from the name and description.</p>\n</section>\n</div>\n')
        if listed:
            code = f"[![Blood check](https://raw.githubusercontent.com/conorbronsdon/awesome-blood/main/badges/{p['repo']}.svg)]({site}{where})"
            body += f"""<section class="part">
<h2>Is this yours? Add the badge</h2>
<div class="badge"><img src="../../../badges/{repo}.svg" alt="Blood {blood}: {labels[result][0]}" height="20"><button class="copy" type="button" data-from="code" aria-live="polite" hidden>Copy the Markdown</button></div>
<details><summary>Show the Markdown</summary>
<pre id="code">{html.escape(code)}</pre>
</details>
<p class="soft">It follows the newest result and links to this page. Stopped passing? Try the <a href="{REPOSITORY}update-kit/README.md">update kit</a>.</p>
</section>
"""
            group = [o for o in items if o["section"] == listed["section"]]
            turn = group.index(listed) + 1
            near = "".join(f'<li>{tube(state(o))}<a href="../../{html.escape(o["repo"])}/">{called(o, items)}</a><span class="mark">{answers[state(o)][0]}</span></li>\n' for o in (group[turn:] + group[:turn - 1])[:MORE])
            if near:
                body += f'<section class="part">\n<h2>More in {html.escape(listed["section"])}</h2>\n<ul class="rows near">\n{near}</ul>\n<p><a href="../../#{slug(listed["section"])}">See all {len(group)}</a></p>\n</section>\n'
        else:
            body += f"""<section class="part">
<h2>Is this yours?</h2>
<p><a href="{REPOSITORY}CONTRIBUTING.md">Add it to our list</a> with one line, and it gets a badge. Stopped passing? Try the <a href="{REPOSITORY}update-kit/README.md">update kit</a>.</p>
<p class="soft">This project isn't on <a href="../../">our list</a>. It has a page because it has, or had, {popular.STARS} or more stars. That isn't a recommendation, and nobody submitted or vetted it.</p>
</section>
"""
        plain = (re.sub("[*`]", "", listed["description"]) if listed else html.unescape(p["about"])).strip()
        plain += "." if re.search(r"\w$", plain) else ""
        out[root / where / "index.html"] = page(where, f"{p['repo'].split('/')[1]}: does it pass on Blood {blood}?", f"{plain} Blood {blood}: {labels[result][0]}.".strip(), body, release_report.COPY if listed else "", STYLE)
        out[root / where / "feed.xml"] = feed(p["repo"], where, past, site)

    own = {p["repo"].lower() for p in mine}
    results = [[p["repo"].lower(), [tube(p["result"]), f"{answers[p['result']][0]} on Blood {blood}", f"This is our newest result on Blood {blood}. The project's name can't be a folder here, so it has no page of its own."]] for p in world["rows"] if p["repo"].lower() not in own and p["result"] != "untested"]
    values = {"OWN": [p["repo"] for p in mine], "RESULTS": results, "REGIONS": everything.REGIONS}
    script = re.sub("%([A-Z]+)%", lambda m: json.dumps(values[m[1]]).replace("<", "\\u003c"), SCRIPT)  # In one go, because a name can hold anything
    body = f"""<h1 id="name">Any Blood project</h1>
<p id="about" role="status">This page needs JavaScript. Without it, use the <a href="../">list of results</a>.</p>
<div id="found" hidden>
<div class="check">
<div class="verdict"><span id="tube">{tube("untested")}</span><p id="answer" class="answer">{answers["untested"][0]} on Blood {blood}</p></div>
<p id="why">We check the projects on our list, and popular ones with {popular.STARS} or more stars that are at least {popular.LEAST}% Blood. This page has no result for this one.</p>
</div>
<p class="links"><a id="github" class="button" href="https://github.com/">See it on GitHub</a><a id="map" href="../../map/">Find it on the whale map</a></p>
<section class="part">
<h2>About the project</h2>
<dl id="facts" class="facts"></dl>
<p class="soft">Numbers from the last map update. The kind is often a guess from the name and description.</p>
</section>
<section class="part">
<h2>Is this yours?</h2>
<p><a href="{REPOSITORY}CONTRIBUTING.md">Add it to our list</a> with one line. We'll check it on each Blood release, and it gets a page and a badge of its own.</p>
</section>
</div>"""
    out[root / SHARED / "index.html"] = page(SHARED, "Any Blood project", "Look up any project on the map of the Blood programming language's ecosystem.", body, script, style=STYLE + "\n#found:not([hidden]) { display: grid; gap: 1rem; }")
    return out


def listing(items, state, blood, day, links, tools):
    """The page with all of our list, as (title, about, body, script, style). LINKS are (address, text) of other pages."""
    prose, tube, answers = tools
    states = [state(r) for r in items]
    sections = dict.fromkeys(r["section"] for r in items)
    strip = "".join(f'<button type="button" value="{s}" aria-pressed="false" disabled>{tube(s)}<span><strong>{states.count(s)}</strong> <span class="go">{answers[s][0]}</span></span></button>\n' for s in ("pass", "update", "older", "untested"))
    body = f"""<h1>Our {len(items)} Blood projects</h1>
<p>{states.count("pass")} pass <code>blood check</code> on Blood {blood} as published, and {states.count("update")} more pass after <code>blood pkg update</code>.</p>
<p id="only" class="soft" hidden>Press a result to see only those projects. Press it again to see all.</p>
<div class="key" role="group" aria-labelledby="only">
{strip}</div>
<div id="tools" class="tools" hidden><input id="q" type="search" placeholder="Search our list" aria-label="Search our list" autocomplete="off" spellcheck="false"><select id="jump" aria-label="Jump to a kind"><option value="">Jump to\u2026</option>
{"".join(f'<option value="{slug(s)}">{html.escape(s)}</option>' for s in sections)}</select></div>
<span id="told" class="seen" role="status"></span>
<p id="none" hidden>No project on our list matches. <a href="../explore/">Search all Blood projects</a>.</p>
"""
    for section in sections:
        group = [r for r in items if r["section"] == section]
        body += f'<section class="part kind" id="{slug(section)}">\n<div class="head"><h2 tabindex="-1">{html.escape(section)}</h2><span class="soft">{sum(state(r) == "pass" for r in group)} of {len(group)} pass as published</span></div>\n<ul class="rows">\n'
        for r in group:
            body += (f'<li data-repo="{html.escape(r["repo"])}" data-result="{state(r)}">{tube(state(r))}<a href="{html.escape(r["repo"])}/">{called(r, items)}</a><span class="mark">{answers[state(r)][0]}</span>'
                     f'<p class="soft">{prose(r["description"])}</p></li>\n')
        body += "</ul>\n</section>\n"
    body += f"""<section class="part">
<h2>How we check</h2>
<p class="soft">Every project with a result is tried again each week, on Linux. The last full check was on {day}, and newer entries were checked when they were added. The check reads the code for type and ownership errors. It says nothing about security or quality, and we may not have run a project.</p>
<p class="links">{"".join(f'<a href="{to}">{text}</a>' for to, text in links)}</p>
</section>
"""
    return (f"Our {len(items)} Blood projects and what passes on {blood}", f"What blood check says about {len(items)} projects written in the Blood programming language, tried again every week on the current release.", body, LIST_SCRIPT, LIST_STYLE)
