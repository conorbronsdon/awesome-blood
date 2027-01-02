"""What breaks Blood code on a release: errors/VERSION.json, grouped into causes.

The messages quote other people's code. We only count them and show our own text, so no message, repo or commit
reaches the page.
"""
import html
import json
import re
from collections import namedtuple
from pathlib import Path

import release_report

Cause = namedtuple("Cause", "key pattern title error since why diff guide")

WHERE = "releases/what-breaks/"  # The weekly jobs already save every page in releases/.
KIT = "https://github.com/conorbronsdon/awesome-blood/blob/main/update-kit/"

CAUSES = (
    Cause(
        "grant_source",
        re.compile(r"(?m)^(?:error:|\[check\] rejected)[^\n]*Grant needs a field 'source'"),
        "A Grant doesn't say where its package comes from",
        "Grant needs a field 'source'",
        "0.0.27",
        "Each <code>Grant</code> in <code>package.blood</code> or <code>workspace.blood</code> must say where its package comes from. For Blood's own packages that's <code>.Blood</code>. Blood 0.0.26 refuses <code>source</code>, so change your project's Blood version in the same commit.",
        '-Grant { via: ["http", "schedule"], caps: [.Clock] }\n+Grant { source: .Blood, via: ["http", "schedule"], caps: [.Clock] }',
        "0.0.28.md#a-grant-needs-a-source",
    ),
    Cause(
        "std_os_libc",
        re.compile(r"(?m)^(?:error:|\[check\] rejected)[^\n]*this call needs `std\.os\.Libc`"),
        "A call needs permission to use std.os.Libc",
        "this call needs `std.os.Libc`",
        "0.0.29",
        "Most often it's a call to <code>std.os.from_raw</code>, which now needs <code>std.os.Libc</code>. In a layer, add it to the layer's <code>needs</code>, as below. In an ordinary function, every caller up to <code>main</code> has to state the need too. Wrapping the call in <code>provide { std.os.Libc }</code> gives the same error.",
        '-pub layer Files(...): std.sys.Fs needs { std.sys.Fs, std.sys.Clock } {\n+pub layer Files(...): std.sys.Fs needs { std.sys.Fs, std.sys.Clock, std.os.Libc } {',
        "0.0.29.md#using-a-raw-file-number",
    ),
    Cause(
        "unbound_name",
        re.compile(r"(?m)^\[[a-z]+\] rejected unbound_name:"),
        "Blood doesn't know a name",
        "rejected unbound_name",
        None,
        "Often a release moved, renamed or removed it, and the error usually gives the new name. It can also be a spelling mistake.",
        "",
        "0.0.28.md#a-name-moved-or-was-removed",
    ),
    Cause(
        "undeclared_dep",
        re.compile(r"(?m)^\[[a-z]+\] rejected undeclared_dep:"),
        "A package isn't listed",
        "rejected undeclared_dep",
        "0.0.26",
        "A package you use isn't listed in your <code>package.blood</code>.",
        "",
        "0.0.28.md#a-package-you-use-isnt-listed",
    ),
    Cause(
        "view_escapes",
        re.compile(r"(?m)^\[[a-z]+\] rejected view_escapes:"),
        "A view outlives what it looks at",
        "rejected view_escapes",
        None,
        "A function returns or keeps a view of something that's gone when it ends. The guide covers one case, a view of a local <code>buf</code>. For any other, follow the hint in the error.",
        "",
        "0.0.30.md#a-view-of-a-local-buf",
    ),
)


def classify(message):
    """The causes a compiler message hits. A project can hit several."""
    return {c.key for c in CAUSES if c.pattern.search(message)}


def count(n, one, many):
    return f"{n} {one if n == 1 else many}"


STYLE = """.change { display: grid; gap: .3rem; }
.change p { color: var(--soft); font-size: .95rem; font-weight: 650; }
.change pre + p { margin-top: .5rem; }"""


def _cause(c, n):
    esc = html.escape
    since = f", since Blood {esc(c.since)}" if c.since else ""
    side = lambda sign: esc("\n".join(line[1:] for line in c.diff.splitlines() if line[:1] in (sign, " ")))
    diff = f'<div class="change"><p>Before</p>\n<pre>{side("-")}</pre>\n<p>After</p>\n<pre>{side("+")}</pre></div>\n' if c.diff else ""
    return f"""<section class="part" id="{esc(c.key.replace('_', '-'))}">
<h2>{esc(c.title)}</h2>
<p><strong>{count(n, 'project', 'projects')}</strong>{since}. The error says <code>{esc(c.error)}</code>.</p>
<p>{c.why}</p>
{diff}<p><a href="{KIT}{esc(c.guide)}">How to fix it</a></p>
</section>"""


def _body(version, projects):
    counts = {c.key: 0 for c in CAUSES}
    hit = 0
    for p in projects:
        keys = classify(p["message"])
        if keys:
            hit += 1
        for key in keys:
            counts[key] += 1
    none = len(projects) - hit
    listed = [c for c in CAUSES if counts[c.key]]
    listed.sort(key=lambda c: -counts[c.key])  # Stable, so ties stay in CAUSES order.
    v = html.escape(str(version))
    parts = [
        f"<h1>What breaks Blood code on {v}?</h1>",
        f"<p>We read the compiler's errors from {count(len(projects), 'project', 'projects')} that don't pass on Blood {v} on Linux. They include popular projects that aren't on our list. {hit} had at least one of the errors on this page, and {none} had none of them.</p>",
        "<p class=\"soft\">A project can have more than one of them. We only keep the start of each message, so the counts can be low. Blood may not be the reason every time, and a result here says nothing about a project's quality.</p>",
        """<section class="part">
<h2>Try this first</h2>
<p>In your package's folder, run this. For some projects it's enough:</p>
<pre id="commands">export BLOOD_TOOLCHAIN=local
blood pkg update
blood check --all-errors</pre>
<button class="copy" type="button" data-from="commands" aria-live="polite" hidden>Copy the commands</button>
</section>""",
    ]
    parts.extend(_cause(c, counts[c.key]) for c in listed)
    return "\n".join(parts)


def _load(root, version):
    path = root / "errors" / f"{version}.json"
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        raise ValueError(f"errors/{version}.json: {e}") from e
    if not isinstance(data, dict):
        raise ValueError(f"errors/{version}.json: expected an object")
    if "blood" not in data or not isinstance(data["blood"], str):
        raise ValueError(f"errors/{version}.json: blood must be a string")
    if data["blood"] != version:
        return None
    if "projects" not in data or not isinstance(data["projects"], list):
        raise ValueError(f"errors/{version}.json: projects must be a list")
    if "note" in data and not isinstance(data["note"], str):
        raise ValueError(f"errors/{version}.json: note must be a string")
    projects = data["projects"]
    if not projects:
        return None
    for i, p in enumerate(projects):
        where = f"errors/{version}.json: projects[{i}]"
        if not isinstance(p, dict):
            raise ValueError(f"{where} must be an object")
        for key in ("repo", "commit", "message"):
            if key not in p:
                raise ValueError(f"{where}.{key} is missing")
            if not isinstance(p[key], str):
                raise ValueError(f"{where}.{key} must be a string")
    return projects


def pages(root, version, page):
    """The breaks page for VERSION, or {} when there is nothing to show."""
    root = Path(root)
    projects = _load(root, version)
    if projects is None:
        return {}
    body = _body(version, projects)
    title = f"What breaks Blood code on {version}?"
    about = f"The most common errors in Blood projects that don't pass on {version}, how many have each one, and how to fix them."
    return {root / WHERE / "index.html": page(WHERE, title, about, body, release_report.COPY, STYLE)}
