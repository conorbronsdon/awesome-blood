# Keep your Blood project up to date

Blood is young and changes fast: versions 0.0.26 to 0.0.30 came out within days of each other, and each changed something. This kit helps you update with less guesswork.

**Newest guide: [Update to Blood 0.0.30](0.0.30.md).** It lists the common errors, with a fix for each or a link to it.

Using a coding agent? Give it [AGENT.md](AGENT.md).

## How to update to any version

1. **Commit your work,** so you can undo the update.
2. **Note what fails today.** Run `blood check` and `blood test` on your current version.
3. **Read the notes.** Check the newest guide here and the [official release notes](https://github.com/anomalyco/blood/releases). Some changes have to be made by hand before the commands work.
4. **Install the new version and run these.** Replace `NEW` and `CURRENT` with version numbers, such as `0.0.30`:

   ```sh
   export BLOOD_TOOLCHAIN=local
   blood pkg update
   blood rewrite --to NEW --from CURRENT
   blood rewrite --to NEW --from CURRENT --apply --allow-dirty
   blood pkg update
   blood check --all-errors
   ```

   The first `rewrite` only shows its changes. The second makes them.
5. **Fix what's left,** then run `blood check --all-errors` again. Fixing one kind of error can reveal another.

`blood rewrite` mostly handles renames, so expect some work by hand. When we ran these commands on 62 projects that 0.0.26 broke, only one passed without more changes.

## Before you call it done

- Run `blood test` and `blood lint`, and build the project. `blood check` doesn't run anything.
- Change the version everywhere at once: `package.blood` or `workspace.blood`, `package.lock`, CI, your README and any script that records it. We missed one of those scripts ourselves.
- If you still support an older version, test it there too. One of our own first fixes passed on 0.0.26 and broke 0.0.25.
- Look hard at anything that adds a permission or picks encryption code. Those are your decisions, not cleanup.

## Make the next update easier

- **Say which version you use.** Set `toolchain` in `package.blood` or `workspace.blood`, and install that same version in CI. Then a new release can't break your build by surprise.
- **List every package you use.** If your code names it, put it in `deps`, even when another package already brings it in.
- **Say when you copy.** When you keep text you borrowed, write `.clone()`. Newer versions insist on it, and older ones accept it.
- **Keep `main` in its own package** if other packages depend on your code.
- **Prefer fixes that work on old and new versions.** You can merge them today and change the version later.
- **Test the newest version every week,** as below.

## Find out before your users do

This GitHub workflow tries your project on the newest Blood once a week. It runs separately from your normal checks, so a failure won't block your work. Save it as `.github/workflows/newest-blood.yml`:

```yaml
name: Newest Blood
on:
  schedule:
    - cron: "17 9 * * 2"
  workflow_dispatch:
permissions:
  contents: read
jobs:
  check:
    runs-on: ubuntu-24.04
    env:
      BLOOD_TOOLCHAIN: local
    steps:
      - uses: actions/checkout@v6
      - name: Install the newest Blood
        run: |
          curl -fsSLO --retry 3 https://raw.githubusercontent.com/anomalyco/blood/v0.0.30/tools/install/install.sh
          sh install.sh --version latest
          echo "$HOME/.blood/bin" >> "$GITHUB_PATH"
      - run: blood pkg update
      - run: blood check --all-errors
      - run: blood test
```

If your project needs extra setup, copy those steps from your own CI.

## All guides

| Version | Guide |
| --- | --- |
| 0.0.30 | [Update to 0.0.30](0.0.30.md), from 0.0.29 |
| 0.0.29 | [Update to 0.0.29](0.0.29.md), from 0.0.28 |
| 0.0.28 | [Update to 0.0.28](0.0.28.md), from 0.0.25 or later |

We check [our list](../README.md) against each new version, and add a guide when there's something to change. This page keeps the same address, so it's the one to bookmark and share.

Updated your project? [Add it to the list](../CONTRIBUTING.md) and [show its badge](../CONTRIBUTING.md#add-a-badge).
