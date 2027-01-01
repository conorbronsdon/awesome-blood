#!/usr/bin/env bash
# Type-check listed projects with the `blood` on PATH. Prints repo, commit and result; changes nothing in this repo.
# It downloads and compiles other people's code, so run it in a container or a spare machine.
# Usage: scripts/check.sh [owner/repo ...]   (default: every project with a package folder)
# LIST is another file with the columns of projects.tsv. A ? as the package means: find it, and print it after the result.
# ERRORS is a folder for the compiler's messages about projects that don't pass. After DEADLINE seconds no other project is started.
set -u
export BLOOD_TOOLCHAIN=local GIT_TERMINAL_PROMPT=0
root=$(cd "$(dirname "$0")/.." && pwd)
work=$(mktemp -d)
echo "$(blood --version), clones in $work"

check() { # 0 pass, 1 refused, 2 timed out. A refusal is tried twice, in case a download failed.
    local code
    for _ in 1 2; do
        timeout "${LIMIT:-60}" blood check >"$1" 2>&1 </dev/null
        code=$?
        [ "$code" = 0 ] && return 0
        [ "$code" = 124 ] && return 2
        grep -q 'run blood pkg update' "$1" && return 1
    done
    return 1
}

while IFS=$'\t' read -r -u 3 _ repo package _ _ _; do
    [ "$repo" = repo ] && continue
    [ "$package" = - ] && continue
    [ -n "${DEADLINE:-}" ] && [ "$SECONDS" -gt "$DEADLINE" ] && { echo "out of time"; break; }
    if [ $# -gt 0 ]; then case " $* " in *" $repo "*) ;; *) continue ;; esac; fi
    dir="$work/${repo//\//__}"
    if ! timeout 120 git clone -q --depth 1 --filter=blob:limit=1m "https://github.com/$repo" "$dir"; then
        echo "$repo - clone-failed"
        continue
    fi
    commit=$(git -C "$dir" rev-parse --short=12 HEAD)
    place=
    if [ "$package" = "?" ]; then
        package=$(timeout 60 python3 "$root/scripts/popular.py" folder "$dir") || { echo "$repo $commit timed-out"; continue; }
        [ -n "$package" ] || { echo "$repo $commit no-package"; continue; }
        place=" $package"
    fi
    cd "$dir/$package" || { echo "$repo $commit no-such-package"; continue; }
    check "$dir.log"; code=$?
    if [ $code = 0 ]; then result=pass
    elif [ $code = 2 ]; then result=timed-out
    elif grep -q 'run blood pkg update' "$dir.log"; then
        # The project pins Blood's own packages to an older release. Move the pins, then look at the code itself.
        if timeout 60 blood pkg update >/dev/null 2>&1 </dev/null; then
            check "$dir.log"; code=$?
            case $code in 0) result=update ;; 2) result=timed-out ;; *) result=older ;; esac
        else result=update-failed; fi
    else result=older; fi
    [ -n "${ERRORS:-}" ] && [ "$result" = older ] && head -c 20000 "$dir.log" >"$ERRORS/${repo//\//__}.txt"
    echo "$repo $commit $result$place"
    cd "$root" || exit 1
done 3<"${LIST:-$root/projects.tsv}"
