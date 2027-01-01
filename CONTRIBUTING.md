# Contributing

We'd rather have a short list that works than a long one. A project fits if it:

- is written in Blood, or helps people write it
- is public, has a license and a README that says how to use it
- does something you can try today

You can add your own project. Say so in the pull request.

## Add a project

First, star this list from the account you'll use. The check needs it before it merges anything.

Then open a pull request that adds **one line to `projects.tsv`** and changes nothing else. Put tabs between the columns:

| Column | What to write |
| --- | --- |
| section | One of the existing sections |
| repo | `owner/name` |
| package | Folder holding the main `package.blood`, or `.` for the top folder |
| status | `untested` |
| commit | `-` |
| description | One plain sentence on what it does, ending in a full stop. No links, and no speed claims, since we don't measure them |

A few times a day [a workflow](.github/workflows/submission.yml) looks for new pull requests and runs `blood check` on the project. If that and the rules in [scripts/submission.py](scripts/submission.py) pass, it merges your pull request, fills in the result and rebuilds the README.

If something doesn't pass, a comment says what. Push a fix and it's checked again. If only the star is missing, just add it: you don't need to push. A maintainer handles whatever a script shouldn't decide:

- projects that don't pass `blood check`, such as those for another Blood release or system
- tools and guides without a Blood package (put `-` as the package)
- new sections, forks, and changes to existing lines or other files

We remove projects that disappear, change purpose or turn out to be unsafe.

## Add a badge

Every Blood program on the list has a badge that changes when its result does. Replace `OWNER/NAME` with your repository, spelled as in [projects.tsv](projects.tsv):

```markdown
[![Blood check](https://raw.githubusercontent.com/conorbronsdon/awesome-blood/main/badges/OWNER/NAME.svg)](https://conorbronsdon.github.io/awesome-blood/projects/OWNER/NAME/)
```

It looks like this: ![Blood check](badges/conorbronsdon/blood-cut-clock.svg)

It links to your project's page, which explains the result and has this snippet ready to copy. See [all the results](https://conorbronsdon.github.io/awesome-blood/projects/).

It says whether the project passes `blood check` on the release shown. It says nothing about security or quality.

You can also link straight to your project on [the live map](https://conorbronsdon.github.io/awesome-blood/map/). It updates every Monday, and usually has the projects on this list by then:

```markdown
[See it on the Blood ecosystem map](https://conorbronsdon.github.io/awesome-blood/map/#OWNER/NAME)
```

## For maintainers

- The `no-auto-merge` label keeps a pull request open. Take it off to let the next run decide. To have one judged again, delete the workflow's comment.
- Every Monday, and within hours of a new Blood release, [a workflow](.github/workflows/weekly.yml) runs `scripts/check.sh` with the newest Blood release and publishes what changed. If more than a quarter of the passing projects stop passing, it opens a pull request from `weekly-check` for someone to look at. That branch is rewritten each time.
- The same workflow tries the most popular projects, with five or more stars on [the map](https://conorbronsdon.github.io/awesome-blood/map/) that are at least 10% Blood and aren't on the list, in separate jobs, and writes what it found to `popular.json` and, for each release, to `popular/releases`. Nobody vetted those: they get no badge, their pages say they aren't on the list, and stars don't put a project on the list. `errors/VERSION.json` has the start of the compiler's message for each project that doesn't pass.
- The same workflow keeps `releases/VERSION.json`: what each project did on a Blood release and on the one before. `scripts/release_report.py` makes a page from it, linked from [all the results](https://conorbronsdon.github.io/awesome-blood/projects/).
- After editing the list by hand, run `python3 scripts/build_readme.py`.
- `scripts/check.sh` compiles other people's code. Run it in a container.
