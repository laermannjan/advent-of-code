# Shared by the tasks (not executable, so not a task); paths are relative to the repo root.
# Written for bash 3.2 (macOS /bin/bash).

die() {
    echo "$*" >&2
    exit 1
}

# Inputs, examples and puzzle text are git-crypt encrypted. Locked, tasks would read
# ciphertext and new files would be committed in plaintext.
git config --get filter.git-crypt.smudge >/dev/null || die "Puzzle data is encrypted: run 'aoc unlock' first"

# The `aoc` call that started this task has installed the repo's tools, so nested
# `mise run` calls skip that check (0.15s each). A year's own pins: install_year_tools.
export MISE_TASK_RUN_AUTO_INSTALL=false
install_year_tools() { mise -C "$year" install -q; }

parse_day() {
    local raw_day="$1"
    if [[ "$raw_day" =~ ^[0-9]+$ ]] && ((10#$raw_day >= 1 && 10#$raw_day <= 25)); then
        printf "%02d" "$((10#$raw_day))"
    else
        die "Day must be between 1 and 25"
    fi
}

last_day() { if (($1 < 2025)); then echo 25; else echo 12; fi; }

# Solution extensions: one per exec:<lang> task in mise.toml.
LANGS=$(mise tasks ls --hidden --no-header | awk '$1 ~ /^exec:/ { sub(/^exec:/, "", $1); print $1 }')

# Existing solution files matching year, day, part, lang (empty = any).
solutions() {
    local l f
    for l in ${4:-$LANGS}; do
        for f in ${1:-20[0-9][0-9]}/day${2:-[0-9][0-9]}/${3:-[ab]}.$l; do
            if [[ -f $f ]]; then echo "$f"; fi
        done
    done
}

# Most recently modified of the given files; ties go to the highest path.
newest() {
    if (($# > 0)); then stat -f '%m %N' "$@" | sort -k1,1nr -k2,2r | head -1 | cut -d' ' -f2-; fi
}

# Is answer file $1 solved: an `input` line with an answer (a last field that is not key=value)?
solved() { [[ -f $1 ]] && awk '$1 == "input" && NF > 1 && $NF !~ /=/ { f = 1 } END { exit !f }' "$1"; }

# Does answer file $1 list examples (any line but `input`, including `# no examples`)?
has_examples() { [[ -f $1 ]] && grep -qvE '^[[:space:]]*(input([[:space:]]|$)|$)' "$1"; }

# Part when only the day is known: b once a is solved (never on the last day), else a.
default_part() {
    if ((10#$2 != $(last_day "$1"))) && solved "$1/day$2/a.ans"; then echo b; else echo a; fi
}

# Parse a target into y d p l (empty when not given), then fill year and day from the
# cwd (inside a year or day dir). Target: [YEAR/][DAY][PART][.LANG] or a path ending
# in YEAR/dayDD/P.LANG.
parse_target() {
    local t=$1 cwd=${MISE_ORIGINAL_CWD#"$PWD"}
    y="" d="" p="" l=""
    if [[ $t =~ (20[0-9][0-9])/day([0-9][0-9])/([ab])\.([a-z]+)$ ]]; then
        y=${BASH_REMATCH[1]} d=${BASH_REMATCH[2]} p=${BASH_REMATCH[3]} l=${BASH_REMATCH[4]}
    elif [[ $t =~ ^((20[0-9][0-9])/)?([0-9]{1,2})?([ab])?(\.([a-z]+))?$ ]]; then
        y=${BASH_REMATCH[2]} d=${BASH_REMATCH[3]} p=${BASH_REMATCH[4]} l=${BASH_REMATCH[6]}
        [[ -n $d ]] && d=$(parse_day "$d")
    else
        die "Bad target '$t'. Expected e.g. 12a, 2022/12a, 12a.rs or a path"
    fi
    if [[ -z $y && $cwd =~ ^/(20[0-9][0-9])(/day([0-9][0-9]))? ]]; then
        y=${BASH_REMATCH[1]}
        [[ -z $d ]] && d=${BASH_REMATCH[3]}
    fi
    [[ -z $d ]] || ((10#$d <= $(last_day "${y:-2025}"))) || die "Day $((10#$d)) is past the last day of ${y:-the year}"
    [[ -z $d || $p != b ]] || ((10#$d != $(last_day "${y:-2025}"))) || die "Day $((10#$d)) has only one part"
}

set_result() { year=$y day=$d part=$p lang=$l file=$y/day$d/$p.$l; }

# Resolve a target to an existing solution file (run, submit). Sets year day part lang file.
# Missing pieces come from the cwd, then the newest solution.
resolve_solution() {
    parse_target "$1"
    if [[ -z $y ]]; then
        y=$(newest $(solutions))
        [[ -n $y ]] || die "No solutions found"
        y=${y%%/*}
    fi
    [[ -n $d && -z $p ]] && p=$(default_part "$y" "$d")

    local f
    f=$(newest $(solutions "$y" "$d" "$p" "$l"))
    [[ -n $f ]] || die "No solution for $y/${d:+day$d/}$p${l:+.$l}; set one up with: aoc bs $y/${d#0}$p${l:+.$l}"
    [[ $f =~ ^(20[0-9][0-9])/day([0-9][0-9])/([ab])\.([a-z]+)$ ]]
    y=${BASH_REMATCH[1]} d=${BASH_REMATCH[2]} p=${BASH_REMATCH[3]} l=${BASH_REMATCH[4]}
    set_result
}

# Resolve a target to the next step (bs, load, extract, new); the file may not exist yet.
# Year: target, cwd, current year in December, newest solution's year.
# Day/part: target, cwd, else part b of the newest day once its a is solved,
# else the day after the last loaded day (one with input.txt).
# Lang: target, existing file, part a's file for part b, newest solution's lang, py.
resolve_next() {
    parse_target "$1"
    local s last
    if [[ -z $y ]]; then
        if [[ $(date +%m) == 12 ]]; then
            y=$(date +%Y)
        else
            s=$(newest $(solutions))
            y=${s%%/*}
            [[ -n $y ]] || y=$(date +%Y)
        fi
    fi
    last=$(last_day "$y")
    if [[ -z $d ]]; then
        s=$(newest $(solutions "$y"))
        if [[ $s =~ day([0-9][0-9])/a\. ]] && ((10#${BASH_REMATCH[1]} != last)) &&
            solved "$y/day${BASH_REMATCH[1]}/a.ans" && [[ -z $(solutions "$y" "${BASH_REMATCH[1]}" b) ]]; then
            d=${BASH_REMATCH[1]}
        else
            for s in "$y"/day[0-9][0-9]/input.txt; do
                if [[ -f $s ]]; then d=${s%/input.txt} d=${d##*day}; fi
            done
            d=$(printf %02d $((10#${d:-0} + 1)))
            ((10#$d <= last)) || die "$y is complete: all $last days are loaded"
        fi
    fi
    [[ -n $p ]] || p=$(default_part "$y" "$d")
    if [[ -z $l ]]; then
        s=$(newest $(solutions "$y" "$d" "$p"))
        [[ -n $s || $p != b ]] || s=$(newest $(solutions "$y" "$d" a))
        [[ -n $s ]] || s=$(newest $(solutions "$y"))
        [[ -n $s ]] || s=$(newest $(solutions))
        l=${s##*.}
        l=${l:-py}
    fi
    set_result
}
