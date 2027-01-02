"""The how-to pages, from how-to/. Each folder there is a whole Blood program that we have run, and the page shows its files as they are."""
import datetime
import html
import json
import re

WHERE = "how-to/"
SOURCE = "https://github.com/conorbronsdon/awesome-blood/tree/main/how-to/"
STYLE = """code, pre { font-family: ui-monospace, Consolas, Menlo, monospace, monospace; }
pre.code { white-space: pre; overflow-x: auto; overflow-wrap: normal; line-height: 1.55; tab-size: 4; }
.file { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: .4rem 1rem; }
.step { font-weight: 650; }
.code b { color: #ff8d80; font-weight: 600; } .code i { color: #b79a92; font-style: normal; } .code .str { color: #f0cf85; }
#said { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }"""
COPY = """for (const button of document.querySelectorAll('button[data-copy]')) {
  button.hidden = !navigator.clipboard;
  button.onclick = async () => {
    const said = document.getElementById('said');
    try { await navigator.clipboard.writeText(document.getElementById(button.dataset.copy).textContent + '\\n'); button.textContent = said.textContent = 'Copied'; }
    catch { button.textContent = said.textContent = 'Select the code to copy it'; }
    setTimeout(() => { button.textContent = 'Copy'; said.textContent = ''; }, 2000);
  };
}"""
WORDS = "pub fn let for in if else while match return fail fails needs provide try catch test assert struct enum namespace true false is".split()
TOKEN = re.compile(r'(?P<i>//[^\n]*)|(?P<s>r(?P<hash>#+)".*?"(?P=hash)|"(?:\\.|[^"\\])*")|(?P<b>\b(?:' + "|".join(WORDS) + r')\b|@[\w.]+)')


def text(words):
    """Plain words as HTML. Only `code` and [words](https://...) mean anything."""
    words = re.sub(r"`([^`]+)`", r"<code>\1</code>", html.escape(words))
    return re.sub(r"\[([^\]]+)\]\((https://[^)\s]+)\)", r'<a href="\2">\1</a>', words)


def color(code):
    out, at = "", 0
    for m in TOKEN.finditer(code):
        tag = next(t for t in "isb" if m[t])
        if tag == "s":  # Not <s>, which means struck out
            out += html.escape(code[at:m.start()]) + f'<span class="str">{html.escape(m[0])}</span>'
        else:
            out += html.escape(code[at:m.start()]) + f"<{tag}>{html.escape(m[0])}</{tag}>"
        at = m.end()
    return out + html.escape(code[at:])


def block(name, code, number):
    return (f'<div class="file"><code>{html.escape(name)}</code><button data-copy="c{number}" aria-label="Copy {html.escape(name)}" hidden>Copy</button></div>\n'
            f'<pre class="code" id="c{number}" tabindex="0">{color(code)}</pre>\n')


def guides(root):
    path = root / "how-to/guides.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def pages(root, page):
    """The pages by path: one for each program, and one that lists them. They don't depend on our list, so a change there can't break them."""
    folder, every = root / "how-to", guides(root)
    if not (folder / "guides.json").exists():
        return {}
    tested = json.loads((folder / "tested.json").read_text(encoding="utf-8"))
    day = datetime.date.fromisoformat(tested["date"])
    ran = f"We ran this program and its tests on Blood {html.escape(tested['blood'])} on {day.day} {day:%B %Y}, on Linux."
    out = {}
    for g in every:
        def read(name):
            return (folder / g["folder"] / name).read_text(encoding="utf-8").rstrip("\n")
        body = f'<h1>{html.escape(g["title"])}</h1>\n<p>{text(g["intro"])}</p>\n<p class="soft">{ran}</p>\n<section class="card">\n<h2>The program</h2>\n'
        body += f'<p>{text(g["manifest"])}</p>\n' + block("package.blood", read("package.blood"), 1)
        body += block(g["file"], read(g["file"]), 2)
        body += f'<p><a href="{SOURCE}{html.escape(g["folder"])}">All the files on GitHub</a></p>\n</section>\n<section class="card">\n<h2>Run it</h2>\n<p>Run these in the folder that has <code>package.blood</code>.</p>\n'
        if "blood pkg lock" in g["manifest"]:  # Without the lock file, Blood stops with an error
            body += '<p>Do this once first. Blood needs the <code>package.lock</code> it writes:</p>\n<pre class="code" tabindex="0">blood pkg lock</pre>\n<p>Then:</p>\n'
        if "input" in g:
            body += f'<p>With this <code>{html.escape(g["input"])}</code>:</p>\n<pre class="code" tabindex="0">{html.escape(read(g["input"]))}</pre>\n'
        for command, answer in [(g["run"], g["output"]), *([g["extra"]] if "extra" in g else [])]:
            if "then" in g and command != g["run"]:
                body += f'<p>{text(g["then"])}</p>\n'
            body += f'<pre class="code" tabindex="0">{html.escape(command)}</pre>\n<p>{text(g["says"]) if "says" in g and command == g["run"] else "It prints:"}</p>\n<pre class="code" tabindex="0">{html.escape(answer)}</pre>\n'
        body += "</section>\n" if g["run"] == "blood test" else "<p><code>blood test</code> runs its tests.</p>\n</section>\n"
        body += '<section class="card">\n<h2>Good to know</h2>\n<ul>\n' + "".join(f"<li>{text(n)}</li>\n" for n in g["notes"]) + "</ul>\n</section>\n"
        body += f'<section class="card">\n<h2>See it in larger projects</h2>\n<p>{text(g["more"])}</p>\n<ul>\n'
        for repo, what in g["projects"]:
            body += f'<li><a href="https://github.com/{html.escape(repo)}">{html.escape(repo)}</a>: {text(what)}</li>\n'
        body += "</ul>\n</section>\n<p id=\"said\" role=\"status\"></p>\n"
        others = "".join(f'<li><a href="../{html.escape(o["folder"])}/">{html.escape(o["short"])}</a></li>\n' for o in every if o is not g)
        body += f'<section class="card">\n<h2>More how-tos</h2>\n<ul>\n{others}</ul>\n</section>\n'
        where = f"{WHERE}{g['folder']}/"
        out[root / where / "index.html"] = page(where, g["title"], g["about"], body, COPY, style=STYLE)
    rows = "".join(f'<section class="card">\n<h2><a href="{html.escape(g["folder"])}/">{html.escape(g["short"])}</a></h2>\n<p>{text(g["about"])}</p>\n</section>\n' for g in every)
    body = (f'<h1>How do I do that in Blood?</h1>\n<p>Short programs for common jobs. Copy one, run it, then change it.</p>\n'
            f'<p class="soft">We ran every program and its tests on Blood {html.escape(tested["blood"])} on {day.day} {day:%B %Y}, on Linux.</p>\n{rows}')
    out[root / WHERE / "index.html"] = page(WHERE, "How do I do that in Blood?", f"Short Blood programs for common jobs, each one run on Blood {tested['blood']}.", body)
    return out
