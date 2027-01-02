"""What a Blood release changed for the projects on the list: releases/VERSION.json, and a page for each release.

apply_results.py calls record() with results it has already validated. build_readme.py calls pages().

popular.py calls record() too, for projects that aren't on the list. Its first report has no release before it.

A release is only compared with the one before it on the same commit of a project. Then the code is the same, and Blood is
what we changed. A project we first check later in a release has nothing to compare with. Each project in the JSON has:
  package  the folder we check
  before   [result, commit] on the release before, or null if there was none
  first    [result, commit] of the first answer on this release. If the same commit fails and later passes, it is
           the pass
  now      [result, commit] of the newest answer on this release
  same     the newest result on this release for the commit in "before"
  silent   [reason, commit, date] of the latest check, if it gave no answer
"""
import datetime
import email.utils
import html
import json
import re
import sys

FOUND = {"pass", "update", "older"}
PASSING = {"pass", "update"}
REASONS = {"timed-out": "the check ran out of time", "update-failed": "<code>blood pkg update</code> failed or ran out of time",
           "clone-failed": "we couldn't download it", "no-such-package": "the folder we check wasn't there"}
# Buttons that copy the text of another element. Without JavaScript they stay hidden.
COPY = """for (const b of document.querySelectorAll('.copy')) {
  if (!navigator.clipboard) break;
  const was = b.textContent;
  b.hidden = false;
  b.addEventListener('click', async () => {
    try { await navigator.clipboard.writeText(document.getElementById(b.dataset.from).textContent); b.textContent = 'Copied'; } catch { b.textContent = "Couldn't copy"; }
    setTimeout(() => { b.textContent = was; }, 2000);
  });
}"""
STYLE = """.names { columns: 2 20rem; column-gap: 3rem; margin: 0; padding: 0; list-style: none; }
.names li { padding-block: .45rem; border-bottom: 1px solid var(--line); break-inside: avoid; }
.names a:first-child { font-weight: 700; }
.share > * { display: grid; gap: .8rem; align-content: start; justify-items: start; margin-bottom: 1.2rem; }
.share pre { width: 100%; }
.share img { display: block; width: 100%; height: auto; border-radius: .5rem; }"""
PICTURE = re.compile(r"\d+-\d+-\d+\.png")
PAST = """.past { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 24rem), 1fr)); gap: 2.5rem 3rem; margin-top: 2rem; padding: 0; list-style: none; }
.past li { display: grid; gap: .5rem; align-content: start; }
.past img { display: block; width: 100%; height: auto; margin-bottom: .9rem; border-radius: .5rem; }
.past a { color: inherit; text-decoration: none; }
.past h2 { font-size: 2.2rem; }
.past a:hover h2, .past a:focus-visible h2 { text-decoration: underline 3px var(--hot); text-underline-offset: .2em; }"""
KIT = "https://github.com/conorbronsdon/awesome-blood/blob/main/update-kit/README.md"


def record(root, version, date, lines, info, results):
    """Add one run, and say if it told us anything new. LINES and INFO are the list and checked.json from before it, RESULTS
    is repo to (commit, result)."""
    path = root / "releases" / f"{version}.json"
    listed = {r[1]: r for r in lines[1:]}
    was = None
    if path.exists():  # Also when a newer release was withdrawn and this one is the newest again.
        report = json.loads(path.read_text(encoding="utf-8"))
        was = json.dumps(report["projects"])
    elif info["blood"] != version:
        report = {"blood": version, "before": info["blood"], "started": date, "projects": {}}
        last = next((r["projects"] for r in reports(root) if r["blood"] == info["blood"]), {})
        for repo in results:
            _, _, package, status, commit, _ = listed[repo]
            # The list keeps its result when someone edits the folder, so that result can be about the old folder. If the
            # last report doesn't have the project, we can't tell. Before the first report there was nothing to ask.
            same_folder = not last or last.get(repo, {}).get("package") == package
            known = status in FOUND and same_folder and repo not in info.get("unanswered", [])
            report["projects"][repo] = {"package": package, "before": [status, commit] if known else None}
    else:
        return False
    for repo, (commit, status) in results.items():
        p = report["projects"].get(repo)
        # Not there: added after the first check of this release. Another folder: not the same thing any more.
        if not p or p["package"] != listed[repo][2]:
            p = report["projects"][repo] = {"package": listed[repo][2], "before": None}
        if status in FOUND:
            if status in PASSING and p.get("first") == ["older", commit]:
                p["first"] = [status, commit]
            p.setdefault("first", [status, commit])
            p["now"] = [status, commit]
            p.pop("silent", None)
            if p["before"] and p["before"][1] == commit:
                p["same"] = status
        else:
            p["silent"] = [status, commit, date]
    if json.dumps(report["projects"]) == was:
        return False
    report["updated"] = date
    path.parent.mkdir(parents=True, exist_ok=True)
    # One project on each line, so a change is easy to read.
    projects = ",\n".join(f"  {json.dumps(repo)}: {json.dumps(p)}" for repo, p in sorted(report.pop("projects").items()))
    path.write_text(json.dumps(report)[:-1] + ', "projects": {\n' + projects + "\n}}\n", encoding="utf-8")
    return True


def kind(p):
    """The one group a project is counted in."""
    if "now" not in p:
        return "silent"
    if not p["before"]:
        return "new"
    if "same" not in p:
        return "changed"
    if p["before"][0] in PASSING:
        return {"pass": "kept", "update": "update", "older": "stopped"}[p["same"]]
    return "started" if p["same"] in PASSING else "neither"


def compared(projects):
    """How many pass as published, pass after an update and stopped passing, of those we could compare."""
    kinds = [kind(p) for p in projects.values()]
    return tuple(kinds.count(k) for k in ("kept", "update", "stopped"))


def picture(report):
    """The picture of a release, from the top of the repository. Its name has the numbers, so a page never shows it with others.
    The weekly job draws it, and until then there's none."""
    return f"releases/{report['blood']}/{'-'.join(map(str, compared(report['projects'])))}.png"


def post(report, link):
    """A few lines to share."""
    kept, update, stopped = compared(report["projects"])
    passes = lambda n: f"{n} {'passes' if n == 1 else 'pass'}"
    return (f"We ran blood check on the same commits of {count(kept + update + stopped, 'Blood project', 'Blood projects')} that passed on {report['before']}, now with Blood {report['blood']}:\n\n"
            f"{passes(kept)} with no changes\n{passes(update)} after an update\n{stopped} stopped passing\n\n{link}")


def fixed(p):
    """It passes on this release, at another commit than the one that didn't pass on the release before, when we first tried this
    one, or that passed before and doesn't on this one.

    A commit that failed and then passed on this release wasn't fixed by a later one, and neither was a project that went back to
    the commit from before. A project with no result on the release
    before is never called fixed."""
    if not p["before"] or "now" not in p or p["now"][0] not in PASSING or p["now"][1] == p["before"][1]:
        return False
    failed = [p["first"], p["before"] if p.get("same") not in PASSING else None, ["older", p["before"][1]] if p.get("same") == "older" else None]
    return any(old and old[0] == "older" and old[1] != p["now"][1] for old in failed)


def day(date):
    date = datetime.date.fromisoformat(date)
    return f"{date.day} {date:%B %Y}"


def count(n, one, many):
    return f"{n} {one if n == 1 else many}"


def sound(report, name):
    """Whether every value is one that record() writes, because they end up in a page."""
    def pair(found, words, commit="[0-9a-f]{12}"):
        return found is None or (found[0] in words and re.fullmatch(commit, found[1]))

    for date in (report["started"], report["updated"], *(p["silent"][2] for p in report["projects"].values() if "silent" in p)):
        datetime.date.fromisoformat(date)
    return report["blood"] == name and (report["before"] is None or re.fullmatch(r"\d+\.\d+\.\d+", report["before"])) and all(
        all(pair(p.get(key), FOUND) for key in ("before", "first", "now")) and p.get("same", "pass") in FOUND
        and pair(p.get("silent"), REASONS, "[0-9a-f]{12}|-") for p in report["projects"].values())


def reports(root):
    """Every report, newest release first."""
    found = []
    for path in (root / "releases").glob("*.json"):
        found.append(json.loads(path.read_text(encoding="utf-8")))
        if not re.fullmatch(r"\d+\.\d+\.\d+", path.stem) or not sound(found[-1], path.stem):
            sys.exit(f"releases/{path.name}: a value that release_report.py doesn't write")
    return sorted(found, key=order, reverse=True)


def tried_again(compared, still, before, where):
    """What happened to those we could compare. Others that passed on BEFORE have changed or gave no answer, so this doesn't speak for them."""
    lost = compared - still
    if compared == 1:
        return f"We tried one project{where} that passed on {before} again, at the same commit. It {'still passes' if still else 'no longer passes'}."
    some = "All still pass" if not lost else "None still pass" if not still else f"{still} still {'passes' if still == 1 else 'pass'} and {lost} {'does' if lost == 1 else 'do'}n't"
    return f"We tried {compared} projects{where} that passed on {before} again, at the same commit. {some}."


def order(report):
    return [int(n) for n in report["blood"].split(".")]


def said(report):
    """The numbers in words, as the picture has them."""
    kept, update, stopped = compared(report["projects"])
    return f"{count(kept + update + stopped, 'project', 'projects')}, {report['before']} to {report['blood']}: {kept} pass with no changes, {update} pass after an update, {stopped} stopped passing"


def body(report, others, root, site):
    blood, before, projects = report["blood"], report["before"], report["projects"]
    groups = {k: {repo: p for repo, p in projects.items() if kind(p) == k} for k in ("kept", "update", "stopped", "started", "neither", "changed", "silent", "new")}
    size = {k: len(g) for k, g in groups.items()}
    again = size["kept"] + size["update"] + size["stopped"]
    already = {repo: p for repo, p in groups["update"].items() if p["before"][0] == "update"}
    newly = {repo: p for repo, p in groups["update"].items() if repo not in already}
    repaired = {repo: p for repo, p in projects.items() if fixed(p)}

    def unsure(p):
        """What to add when the answer we show isn't from the latest check."""
        return f". Our latest check, on {day(p['silent'][2])}, gave no answer: {REASONS[p['silent'][0]]}" if "now" in p and "silent" in p else ""

    def items(group, say):
        out = ""
        for repo, p in sorted(group.items(), key=lambda item: item[0].lower()):
            name = html.escape(repo)
            out += f'<li><a href="../../projects/{name}/">{name}</a>{say(repo, p)}{unsure(p)}</li>\n'
        return f'<ul class="names">\n{out}</ul>\n'

    def commit(repo, sha):
        return f'<a href="https://github.com/{html.escape(repo)}/tree/{sha}">{sha[:7]}</a>'

    def stopped(repo, p):
        late = f". Another commit passes: {commit(repo, p['now'][1])}" if fixed(p) else ""
        return f" at {commit(repo, p['before'][1])}" + (f". On {before} it needed <code>blood pkg update</code>" if p["before"][0] == "update" else "") + late

    def update(repo, p):
        return f" at {commit(repo, p['before'][1])}"

    now = [p["now"][0] for p in groups["changed"].values()]
    lost = sum(p["before"][0] in PASSING and p["now"][0] == "older" for p in groups["changed"].values())
    passes = lambda n: f"{n} {'passes' if n == 1 else 'pass'}"
    quiet = [p["silent"][0] for p in groups["silent"].values()]
    late = {repo: p for repo, p in projects.items() if "now" in p and "silent" in p}
    dates = f"First tried on {day(report['started'])}" + (f", last changed on {day(report['updated'])}" if report["updated"] != report["started"] else "")
    older = next((r["blood"] for r in others if order(r) < order(report)), None)
    links = (f'<a href="../{others[0]["blood"]}/">The newest: Blood {others[0]["blood"]}</a>' if others and order(others[0]) > order(report) else "") + (f'<a href="../{older}/">The one before: Blood {older}</a>' if older else "") + '<a href="../">Every release</a>'
    shown = picture(report)
    share = f"""<section class="part" id="share">
<h2>Share this</h2>
<div class="two share"><div>
<pre id="post">{html.escape(post(report, f"{site}releases/{blood}/"))}</pre>
<button class="copy" type="button" data-from="post" aria-live="polite" hidden>Copy the text</button></div>
{f'<p><a href="{shown.split("/")[-1]}" download="blood-{blood}.png"><img src="{shown.split("/")[-1]}" width="1280" height="720" alt="{said(report)}" loading="lazy"></a><a href="{shown.split("/")[-1]}" download="blood-{blood}.png">Download the picture</a></p>{chr(10)}' if (root / shown).exists() else ""}</div>
</section>
""" if again else ""
    still = size["kept"] + size["update"]
    lead = tried_again(again, still, before, "")
    if not again:
        lead = f"We have no project yet that passed on {before} and that we could try again at the same commit."
    if groups["update"]:
        lead += f" {size['update']} {'needs' if size['update'] == 1 else 'need'} <code>blood pkg update</code>" + (", as before." if not newly else f", including {len(newly)} that didn't before." if already else ".")

    def cell(state, n, label, to=""):
        inside = f'<span class="t small {state}" aria-hidden="true"><i></i></span><span><strong>{n}</strong> <span{" class=go" if to and n else ""}>{label}</span></span>'
        return f'<a href="#{to}">{inside}</a>\n' if to and n else f"<div>{inside}</div>\n"

    strip = (cell("pass", size["kept"], "Pass as published") + cell("update", size["update"], "Pass after an update", "update")
             + cell("older", size["stopped"], "Stopped passing", "stopped"))
    asked = size["update"] + size["stopped"]
    enough = f"Of the {count(asked, 'project', 'projects')} that passed on {before} and {'does' if asked == 1 else 'do'}n't pass as published at the same commit, {size['update']} {'passes' if size['update'] == 1 else 'pass'} after <code>blood pkg update</code>. " if asked else ""
    gone = f"""<section class="part" id="stopped">
<h2>Stopped passing: {size["stopped"]}</h2>
<p class="soft">These passed on {before}. The same commit doesn't pass on {blood}, even after <code>blood pkg update</code> if Blood asked for it. A dependency that couldn't be downloaded would look the same to us, and Blood may not be the reason every time.</p>
{items(groups["stopped"], stopped)}</section>
""" if size["stopped"] else ""
    need = f"<h2>New on {blood}: {len(newly)} {'needs' if len(newly) == 1 else 'need'} an update</h2>\n{items(newly, update)}" if newly else f"<h2>Nothing new needs an update</h2>\n"
    if already:
        need += f"<details><summary>{count(len(already), 'project', 'projects')} already needed it on {before}</summary>\n{items(already, update)}</details>\n"
    mended = f"""<section class="part" id="fixed">
<h2>Fixed: {len(repaired)}</h2>
<p class="soft">An older commit of these didn't pass on {before}, on {blood} or on both. Another commit passes on {blood}.</p>
{items(repaired, lambda repo, p: f" at {commit(repo, p['now'][1])}")}</section>
""" if repaired else ""
    return f"""<h1>What changed with Blood {blood}?</h1>
<p>{lead}</p>
<div class="key">
{strip}</div>
<p class="soft">Only projects on our list that passed on {before} and that we tried again at the same commit count here. Passing means <code>blood check</code>. {dates}, all on Linux. A result here says nothing about a project's quality.</p>
{f'<p><a href="#fixed">{count(len(repaired), "project", "projects")}</a> {"was" if len(repaired) == 1 else "were"} fixed by a new commit.</p>{chr(10)}' if repaired else ""}<p class="links">{links}{'<a href="#share">Share this</a>' if again else ''}</p>
{gone}<div class="two">
<section class="part" id="update">
{need}</section>
<section class="part">
<h2>Update your project</h2>
<p>Run this in your package's folder:</p>
<pre id="commands">export BLOOD_TOOLCHAIN=local
blood pkg update
blood check --all-errors</pre>
<button class="copy" type="button" data-from="commands" aria-live="polite" hidden>Copy the commands</button>
<p class="soft">{enough}If errors are left, read the <a href="https://github.com/anomalyco/blood/releases/tag/v{blood}">release notes for {blood}</a> and the <a href="{KIT}">update kit</a>.</p>
</section>
</div>
{mended}{share}<section class="part">
<details><summary>Not in the counts above, and why</summary>
<p>These hadn't passed, had changed or gave no answer. We use the last answer we got:</p>
<ul>
<li>{count(size["changed"], "project was", "projects were")} at another commit by the time we tried {blood}. {passes(now.count("pass"))}, {passes(now.count("update"))} after an update and {now.count("older")} {"doesn't" if now.count("older") == 1 else "don't"} pass. {lost} that passed on {before} {"doesn't" if lost == 1 else "don't"} now, and either the release or the project's own changes could be why.</li>
<li>{count(size["neither"], "project doesn't", "projects don't")} pass on either release, at the same commit.</li>
{f'<li>{count(size["started"], "project", "projects")} passed on {blood} but not on {before}, at the same commit.</li>{chr(10)}' if size["started"] else ""}<li>{count(size["new"], "project", "projects")} had no result on {before} that we can compare, or joined this report after our first check of {blood}.</li>
<li>{count(len(quiet), "project hasn't", "projects haven't")} given an answer on {blood} yet: {quiet.count("timed-out")} ran out of time, {quiet.count("clone-failed")} couldn't be downloaded, and {len(quiet) - quiet.count("timed-out") - quiet.count("clone-failed")} had another problem.</li>
{f'<li>{count(len(late), "project", "projects")} on this page answered before, but not in our latest check. The last answer still counts.</li>{chr(10)}' if late else ""}</ul>
{"<p>No answer yet:</p>" + chr(10) + items(groups["silent"], lambda repo, p: f": {REASONS[p['silent'][0]]}, on {day(p['silent'][2])}") if quiet else ""}{"<p>No answer in our latest check:</p>" + chr(10) + items(late, lambda repo, p: "") if late else ""}</details>
</section>"""


def archive(every, root, site):
    """All releases on one page, newest first, and a feed with one line for each."""
    parts = items = ""
    for report in every:
        blood, before = report["blood"], report["before"]
        if not any(compared(report["projects"])):
            continue
        shown, text = picture(report), said(report)
        kept, update, stopped = compared(report["projects"])
        parts += f"""<li><a href="{blood}/">{f'<img src="{shown[len("releases/"):]}" width="1280" height="720" alt="" loading="lazy">' if (root / shown).exists() else ""}<h2>Blood {blood}</h2></a>
<p>{tried_again(kept + update + stopped, kept + update, before, "")}{f" {update} {'needs' if update == 1 else 'need'} <code>blood pkg update</code>." if update else ""}</p><p class="soft">First tried on {day(report["started"])}.</p></li>
"""
        date = email.utils.format_datetime(datetime.datetime.combine(datetime.date.fromisoformat(report["started"]), datetime.time(), datetime.timezone.utc))
        items += f"<item><title>Blood {blood}: what still passes</title><link>{site}releases/{blood}/</link><guid>{site}releases/{blood}/</guid><pubDate>{date}</pubDate><description>{html.escape(text)}</description></item>\n"
    feed = (f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel>\n<title>What each Blood release changed</title>\n<link>{site}releases/</link>\n'
            f"<description>How many Blood projects on our list still pass blood check, for each new release.</description>\n{items}</channel></rss>\n")
    return f"""<h1>What each Blood release changed</h1>
<p>When a new Blood comes out, we run <code>blood check</code> again on the same commits of the projects on our list. Then Blood is the only thing we changed.</p>
<p class="links"><a href="feed.xml">Follow new releases by RSS</a><a href="../projects/">Our list</a></p>
<ul class="past">
{parts}</ul>""", feed


def pages(root, listed, page, site):
    """The page for each release, by path, one with all of them and a feed. LISTED is repo to package folder. A project that left
    the list, or that we now check in another folder, isn't counted or named."""
    out, every = {}, reports(root)
    for report in every:
        report["projects"] = {repo: p for repo, p in report["projects"].items() if listed.get(repo) == p["package"]}
    for report in every:
        blood = report["blood"]
        where = f"releases/{blood}/"
        about = f"Which Blood projects on our list stopped passing on {blood}, which only need blood pkg update, and which were fixed. The same commits, tried on {report['before']} and {blood}."
        image = (picture(report), said(report)) if (root / picture(report)).exists() else None
        out[root / where / "index.html"] = page(where, f"What changed with Blood {blood}?", about, body(report, [r for r in every if r is not report], root, site), COPY, STYLE, image)
    if every:
        text, out[root / "releases/feed.xml"] = archive(every, root, site)
        newest = next((r for r in every if (root / picture(r)).exists()), None)
        out[root / "releases/index.html"] = page("releases/", "What each Blood release changed", "How many Blood projects still pass blood check on each new release of the language, tried at the same commits.", text, "", PAST, newest and (picture(newest), said(newest)))
    return out
