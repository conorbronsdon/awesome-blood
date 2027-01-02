#!/usr/bin/env python3
"""Run every how-to program the way its page says to, with the `blood` on PATH, and compare what it prints with the page.
The commands go through a shell, like a reader's would. They come from our own guides.json.

Usage: check_how_to.py [FOLDER ...]                (default: all of them; each runs in a copy, so nothing here changes)
       check_how_to.py passed VERSION DATE BEFORE  (they all passed: say so on the pages, unless how-to/ changed since the commit BEFORE)

"check" in guides.json says what to do when the answer isn't the same every time:
  tests   only its tests, because the program needs someone else's server
  any     it has to print something, and the second command, if there is one, has to match
  server  leave it running while the second command asks it something
"extra_exit" is the exit code of a second command that has to fail. Its error message is compared.
"starter" is the name of a project that `blood new` has to make with the same files as the page shows.
"""
import contextlib
import datetime
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOW = ROOT / "how-to"


class Failed(Exception):
    pass


def run(command, folder, limit=300, code=0):
    """What the command printed. If it should stop with another exit code, that's its error message."""
    try:
        done = subprocess.run(["bash", "-c", command], cwd=folder, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=limit)
    except subprocess.TimeoutExpired:
        raise Failed(f"{command}: no end after {limit} seconds") from None
    if done.returncode != code:
        raise Failed(f"{command}: exit code {done.returncode}\n{(done.stdout + done.stderr)[-3000:]}")
    return (done.stderr if code else done.stdout).strip("\n")


def same(command, printed, page):
    if printed != page:
        raise Failed(f"{command}: it printed\n{printed}\nbut the page says\n{page}")


def server(guide, folder):
    command, answer = guide["extra"]
    log = folder / "server.log"
    with log.open("w") as out:
        running = subprocess.Popen(["bash", "-c", guide["run"]], cwd=folder, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT, start_new_session=True)
    try:
        for left in range(60, -1, -1):
            if running.poll() is not None:
                raise Failed(f"{guide['run']}: it stopped\n{log.read_text(encoding='utf-8', errors='replace')[-3000:]}")
            try:
                same(command, run(command, folder, 10), answer)
                break
            except Failed:
                if not left:
                    raise
            time.sleep(1)
        if guide["output"] not in log.read_text(encoding="utf-8", errors="replace"):
            raise Failed(f"{guide['run']}: it didn't print {guide['output']!r}")
    finally:
        with contextlib.suppress(ProcessLookupError):  # `blood run` starts the server as another process, so stop them all
            os.killpg(running.pid, signal.SIGKILL)
        running.wait()


def check(guide, work):
    """What went wrong, or None."""
    try:
        follow(guide, Path(work) / guide["folder"])
    except Failed as why:
        return str(why)
    except (OSError, KeyError) as why:  # Such as a command that isn't installed
        return repr(why)


def follow(guide, folder):
    shutil.copytree(HOW / guide["folder"], folder)
    if "starter" in guide:
        command = f"blood new {guide['starter']}"
        run(command, folder.parent)
        for name in ("package.blood", guide["file"]):
            same(f"{command}, {name}", (folder.parent / guide["starter"] / name).read_text(encoding="utf-8"), (folder / name).read_text(encoding="utf-8"))
    if "blood pkg lock" in guide["manifest"]:
        try:
            run("blood pkg lock", folder)
        except Failed:  # Perhaps a download failed
            time.sleep(5)
            run("blood pkg lock", folder)
    run("blood check", folder)
    run("blood test", folder)
    how = guide.get("check", "same")
    if how == "server":
        server(guide, folder)
    elif how == "any":
        if not run(guide["run"], folder):
            raise Failed(f"{guide['run']}: it printed nothing")
    elif how == "same":
        same(guide["run"], run(guide["run"], folder), guide["output"])
    elif how != "tests":
        raise Failed(f"guides.json: unknown check {how!r}")
    if how in ("any", "same") and "extra" in guide:
        command, answer = guide["extra"]
        same(command, run(command, folder, code=guide.get("extra_exit", 0)), answer)


def passed(version, date, before):
    """Prints a line for the commit message, or nothing if the pages say this release already."""
    datetime.date.fromisoformat(date)
    if not re.fullmatch(r"\d{1,4}\.\d{1,4}\.\d{1,4}", version) or not re.fullmatch(r"[0-9a-f]{40}", before):
        sys.exit("bad version or commit")
    told = HOW / "tested.json"
    if json.loads(told.read_text(encoding="utf-8"))["blood"] == version:
        return
    if subprocess.run(["git", "diff", "--quiet", before, "--", "how-to"], cwd=ROOT).returncode:
        print("::warning::how-to/ changed during the check, so its pages keep their old version.", file=sys.stderr)
        return
    told.write_text(json.dumps({"blood": version, "date": date}) + "\n", encoding="utf-8")
    print(f"\nEvery how-to program passes on Blood {version}.")


def main():
    if sys.argv[1:2] == ["passed"]:
        return passed(*sys.argv[2:])
    guides = json.loads((HOW / "guides.json").read_text(encoding="utf-8"))
    wanted = set(sys.argv[1:]) or {g["folder"] for g in guides}
    if unknown := wanted - {g["folder"] for g in guides}:
        sys.exit(f"no such how-to: {', '.join(sorted(unknown))}")
    guides, failed = [g for g in guides if g["folder"] in wanted], 0
    with tempfile.TemporaryDirectory() as work, ThreadPoolExecutor(4) as pool:
        for guide, why in zip(guides, pool.map(lambda g: check(g, work), guides)):
            failed += why is not None
            print(f"pass {guide['folder']}" if why is None else f"FAIL {guide['folder']}: {why}", flush=True)
    if failed:
        sys.exit(f"{failed} how-to programs don't do what their page says")


if __name__ == "__main__":
    main()
