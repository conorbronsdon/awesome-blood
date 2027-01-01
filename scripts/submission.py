#!/usr/bin/env python3
"""Decide whether a pull request that adds one project can merge itself, and merge it.

    submission.py find              list the open pull requests that haven't been judged at their current commit
    submission.py inspect PR SHA    check the pull request, then add its line to the local projects.tsv
    submission.py finish PR SHA     check it again, merge that exact commit and publish the result

`finish` reads the output of check.sh from RESULT. Both run the copy of this file on main and read the pull
request as text through git and the API: nothing from it is ever checked out. When a rule fails, the pull request
stays open with a comment that says why. The approach is adapted from Sagargupta16/awesome-skills and
thedaviddias/llms-txt-hub.
"""
import datetime
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TABLE = ROOT / "projects.tsv"
REPO = os.environ.get("GITHUB_REPOSITORY", "")
MARK = "<!-- submission-check"
LIMIT = 10  # pull requests in one run
STALE_DAYS, NEW_ACCOUNT_DAYS = 180, 30
DESCRIPTION = re.compile(r"[A-Za-z0-9][A-Za-z0-9 ,.:;'()+/&-]{13,157}\.")
CLAIMS = re.compile(r"\b(fast|faster|fastest|quick|quicker|quickest|blazing\w*|\d+x)\b", re.I)


class Hold(Exception):
    """A reason to leave the pull request for a person. Only fixed text, never the contributor's."""


class NoStar(Hold):
    """Everything else is fine, but the contributor hasn't starred the list. Starring it is enough to be checked again."""


class Skip(Exception):
    """Nothing to decide here."""


def run(*args, check=True):
    done = subprocess.run(args, cwd=ROOT, capture_output=True)
    # Decoded by hand: text=True would turn a carriage return hidden in a line into a line break.
    done.stdout, done.stderr = done.stdout.decode("utf-8"), done.stderr.decode("utf-8", "replace")
    if check and done.returncode:
        raise RuntimeError(f"{' '.join(args[:4])}: {done.stderr.strip()[:500]}")
    return done


def git(*args):
    return run("git", *args).stdout


def api(path, *args):
    return json.loads(run("gh", "api", path, *args).stdout or "null")


def days_since(stamp):
    then = datetime.datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    return (datetime.datetime.now(datetime.timezone.utc) - then).days


def added_line(base, head):
    """The one line that head adds to projects.tsv since it left base."""
    fork = git("merge-base", base, head).strip()
    raw = git("diff", "--raw", "--no-renames", fork, head).splitlines()
    paths = [line.split("\t", 1)[1] for line in raw]
    if "projects.tsv" not in paths:
        raise Skip("the list didn't change")
    if len(raw) != 1:
        raise Hold("It changes files other than `projects.tsv`. The README is rebuilt after the merge, so leave it out.")
    if not re.match(r":100644 100644 \S+ \S+ M\t", raw[0]):
        raise Hold("It changes what kind of file `projects.tsv` is.")
    diff = git("diff", "--no-ext-diff", "--no-textconv", "--text", "-U0", fork, head, "--", "projects.tsv")
    body = [line for line in diff.split("\n@@", 1)[1].split("\n")[1:-1] if line != "\\ No newline at end of file"]
    if len(body) != 1 or not body[0].startswith("+"):
        raise Hold("It has to add exactly one line to `projects.tsv` and change nothing else there.")
    return body[0][1:]


def check_line(line, table):
    """The columns of a new line, if they're safe to publish without anyone reading them first."""
    row = line.split("\t")
    if len(row) != 6 or not all(row):
        raise Hold("The new line needs six columns with tabs between them.")
    section, repo, package, _, _, text = row
    current = [r.split("\t") for r in table.splitlines()[1:]]
    if section not in {r[0] for r in current}:
        raise Hold("The section isn't one of the existing ones.")
    if not re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+", repo):
        raise Hold("The repo column has to be `owner/name`.")
    if re.search(r"/[._]", repo):
        raise Hold("The project's name starts with a dot or underscore, so its page can't be published. Someone has to look at it.")
    if repo.lower() in {r[1].lower() for r in current}:
        raise Hold("This project is already on the list.")
    if package == "-":
        raise Hold("There's no package folder to check, so someone has to look at it.")
    if not re.fullmatch(r"\.|[A-Za-z0-9_][A-Za-z0-9_.-]*(/[A-Za-z0-9_][A-Za-z0-9_.-]*)*", package):
        raise Hold("The package column has to be a folder in the project, or `.` for the top one.")
    if not DESCRIPTION.fullmatch(text) or "//" in text or "www." in text.lower():
        raise Hold("The description has to be one plain sentence of 15 to 159 characters that ends in a full stop, with no links or formatting.")
    if CLAIMS.search(text):
        raise Hold("The description seems to make a speed claim, which we don't measure.")
    return section, repo, package, text


def check_project(repo):
    done = run("gh", "api", f"repos/{repo}", check=False)
    if done.returncode:
        if "HTTP 404" in done.stderr:
            raise Hold("GitHub has no public project with that name.")
        raise RuntimeError(done.stderr.strip()[:500])
    info = json.loads(done.stdout)
    if info["full_name"].lower() != repo.lower():
        raise Hold("The project has moved. Use its current name.")
    if info["private"] or info["archived"] or info["disabled"]:
        raise Hold("The project is private, archived or disabled.")
    if info["fork"]:
        raise Hold("The project is a fork, so someone has to compare it with the original.")
    if not info["license"]:
        raise Hold("GitHub doesn't find a license in the project.")
    if days_since(info["pushed_at"]) > STALE_DAYS:
        raise Hold(f"The project hasn't changed in {STALE_DAYS} days.")
    if run("gh", "api", f"repos/{repo}/readme", check=False).returncode:
        raise Hold("GitHub doesn't find a README in the project.")


def starred(login):
    """Whether this account has starred the list. GitHub only shows a list's stargazers to a token that can write to
    it, which the jobs that ask here shouldn't have. So this reads the account's own public stars, newest first."""
    for page in range(1, 51):
        done = run("gh", "api", f"users/{login}/starred?per_page=100&page={page}", check=False)
        if done.returncode:
            if "HTTP 404" in done.stderr:
                return False
            raise RuntimeError(done.stderr.strip()[:500])
        stars = json.loads(done.stdout)
        if REPO.lower() in {repo["full_name"].lower() for repo in stars}:
            return True
        if len(stars) < 100:
            return False
    return False


def inspect(number, sha):
    pull = api(f"repos/{REPO}/pulls/{number}")
    if pull["state"] != "open" or pull["draft"] or pull["head"]["sha"] != sha or pull["base"]["ref"] != "main":
        raise Skip("the pull request is closed, a draft, for another branch or has a newer commit")
    if "no-auto-merge" in {label["name"] for label in pull["labels"]}:
        raise Skip("it has the no-auto-merge label")
    git("fetch", "-q", "origin", "+refs/heads/main:refs/remotes/origin/main", f"+refs/pull/{number}/head:refs/submission")
    if git("rev-parse", "refs/submission").strip() != sha:
        raise Skip("a newer commit arrived")
    line = added_line("origin/main", sha)
    row = check_line(line, git("show", "origin/main:projects.tsv"))
    check_project(row[1])
    if days_since(api(f"users/{pull['user']['login']}")["created_at"]) < NEW_ACCOUNT_DAYS:
        raise Hold(f"The account that opened this is less than {NEW_ACCOUNT_DAYS} days old.")
    if not starred(pull["user"]["login"]):
        raise NoStar("Please star this list from the account that opened the pull request.")
    return row


def read_result(text, repo):
    match = re.fullmatch(re.escape(repo) + r" ([0-9a-f]{12}|-) ([a-z-]+)", text.strip())
    if not match or match[2] in {"timed-out", "clone-failed", "update-failed"}:
        raise Hold("The compile check gave no answer. Push again to retry, or a maintainer can delete this comment.")
    if match[2] == "no-such-package":
        raise Hold("The project has no folder with the name in the package column.")
    if match[2] not in {"pass", "update"} or match[1] == "-":
        raise Hold("The project doesn't pass `blood check` with the Blood release this list uses.")
    return match[1], match[2]


def publish(number, repo, commit, status):
    """Record the result and rebuild the README on main. Tries again if main moved."""
    for _ in range(5):
        git("fetch", "-q", "origin", "main")
        git("reset", "-q", "--hard", "origin/main")
        rows = [r.split("\t") for r in TABLE.read_text(encoding="utf-8").splitlines()]
        for r in rows:
            if r[1] == repo:
                r[3], r[4] = status, commit
        TABLE.write_text("".join("\t".join(r) + "\n" for r in rows), encoding="utf-8")
        # The weekly check may have moved the list to a newer release since we tried this one. Then it has no result yet.
        info = json.loads((ROOT / "checked.json").read_text(encoding="utf-8"))
        if info["blood"] != os.environ["TESTED"]:
            info["unanswered"] = sorted({*info.get("unanswered", []), repo})
            (ROOT / "checked.json").write_text(json.dumps(info) + "\n", encoding="utf-8")
        run(sys.executable, "scripts/build_readme.py")
        git("add", "README.md", "projects.tsv", "checked.json", "badges", "projects", "index.html", "agents", "llms.txt", "sitemap.xml", *["releases"] * (ROOT / "releases").is_dir())
        if not git("diff", "--cached", "--name-only"):
            return
        git("commit", "-q", "-m", f"Publish {repo} (#{number})")
        if run("git", "push", "-q", "origin", "HEAD:main", check=False).returncode == 0:
            return
    raise RuntimeError("merged, but the README couldn't be pushed. Set the result and rebuild it by hand")


def verdict(number):
    """Our comment on a pull request, or None. Its first line holds the commit it was about."""
    for old in api(f"repos/{REPO}/issues/{number}/comments?per_page=100"):
        if old["user"]["login"] == "github-actions[bot]" and old["body"].startswith(MARK):
            return old
    return None


def find():
    waiting = []
    for pull in api(f"repos/{REPO}/pulls?state=open&base=main&sort=created&direction=asc&per_page=100"):
        number, sha = pull["number"], pull["head"]["sha"]
        if pull["draft"] or "no-auto-merge" in {label["name"] for label in pull["labels"]}:
            continue
        if "projects.tsv" not in {f["filename"] for f in api(f"repos/{REPO}/pulls/{number}/files?per_page=100")}:
            continue
        old = verdict(number)
        # A star doesn't change the commit, so a pull request that only lacks one is looked at again once it's there.
        unseen = not old or not old["body"].startswith(f"{MARK} {sha} ")
        if unseen or (old["body"].startswith(f"{MARK} {sha} star ") and starred(pull["user"]["login"])):
            waiting.append({"pr": number, "sha": sha})
    return waiting[:LIMIT]


def comment(number, sha, text, state=""):
    body, old = f"{MARK} {sha} {state}-->\n{text}", verdict(number)
    if old:
        api(f"repos/{REPO}/issues/comments/{old['id']}", "-X", "PATCH", "-f", f"body={body}")
        return
    api(f"repos/{REPO}/issues/{number}/comments", "-f", f"body={body}")


def on_map(repo):
    """A link to the project on the live map, if the map has it already."""
    table = ROOT / "map/projects.txt"
    rows = table.read_text(encoding="utf-8").splitlines() if table.exists() else []
    if repo.lower() not in {row.split("\t")[3].strip().lower() for row in rows if row.count("\t") >= 3}:
        return ""
    return f" It's on the Blood ecosystem map too: https://conorbronsdon.github.io/awesome-blood/map/#{repo}"


def finish(number, sha):
    try:
        _, repo, _, _ = inspect(number, sha)
        commit, status = read_result(os.environ.get("RESULT", ""), repo)
        done = run("gh", "api", "-X", "PUT", f"repos/{REPO}/pulls/{number}/merge", "-f", f"sha={sha}",
                   "-f", "merge_method=squash", "-f", f"commit_title=Add {repo} (#{number})", "-f", "commit_message=", check=False)
        if done.returncode:
            print(done.stderr)
            raise Hold("GitHub couldn't merge it, usually because the list changed in the same place. Update your branch from `main`.")
    except NoStar as why:
        comment(number, sha, f"Thanks for the suggestion. One thing is left before it can be checked:\n\n- {why}\n\n"
                        "You don't need to push anything. It's checked again by itself after that, usually within a few hours.", "star ")
        return f"Left open: {why}"
    except Hold as why:
        comment(number, sha, f"Thanks for the suggestion. This one can't merge itself:\n\n- {why}\n\n"
                        "If that's something you can fix, push a change and it will be checked again. Otherwise a maintainer will take a look.")
        return f"Left open: {why}"
    publish(number, repo, commit, status)
    how = f"It passes `blood check` on Blood {os.environ['TESTED']}" + ("" if status == "pass" else " after `blood pkg update`")
    comment(number, sha, f"Added, thank you. {how}. The list tries every project again each week.\n\n"
            f"Your project's page has the result and a badge you can use: https://conorbronsdon.github.io/awesome-blood/projects/{repo}/{on_map(repo)}")
    return f"Merged {repo}: {status}"


def main():
    if sys.argv[1:] == ["find"]:
        print(json.dumps(find()))
        return
    mode, number, sha = sys.argv[1:]
    if not re.fullmatch(r"[1-9][0-9]*", number) or not re.fullmatch(r"[0-9a-f]{40}", sha):
        sys.exit("bad pull request number or commit")
    found = ""
    try:
        if mode == "inspect":
            section, found, package, text = inspect(number, sha)
            with TABLE.open("a", encoding="utf-8") as f:
                f.write("\t".join([section, found, package, "untested", "-", text]) + "\n")
            said = f"{found} can be checked"
        else:
            said = finish(number, sha)
    except Hold as why:
        said = f"Left open: {why}"
    except Skip as why:
        said = f"Nothing to do: {why}"
    print(said)
    if "GITHUB_STEP_SUMMARY" in os.environ:
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(said + "\n")
    if mode == "inspect" and "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write(f"repo={found}\n")


if __name__ == "__main__":
    main()
