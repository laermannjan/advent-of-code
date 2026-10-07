# Shared by the tasks (not executable, so not a task); paths are relative to the repo root.
# Written for bash 3.2 (macOS /bin/bash).

die() {
    echo "$*" >&2
    exit 1
}

parse_day() {
    local raw_day="$1"
    if [[ "$raw_day" =~ ^[0-9]+$ ]] && ((10#$raw_day >= 1 && 10#$raw_day <= 25)); then
        printf "%02d" "$((10#$raw_day))"
    else
        die "Day must be between 1 and 25"
    fi
}

# Find latest day with an input file in $year (used by load until it is rewritten)
get_latest_input_day() {
    find "$year" -type f -name "input.txt" | sort -r | head -n1 | sed -E 's/.*day([0-9]+).*/\1/'
}

last_day() { if (($1 < 2025)); then echo 25; else echo 12; fi; }

# Solution extensions: one per exec:<lang> task in mise.toml.
LANGS=$(mise tasks ls --hidden --no-header | awk '$1 ~ /^exec:/ { sub(/^exec:/, "", $1); print $1 }')

# Existing solution files matching year, day, part, lang (empty = any).
solutions() {
    local l f
    for l in ${4:-$LANGS}; do
        for f in ${1:-20[0-9][0-9]}/day${2:-[0-9][0-9]}/${3:-[ab]}.$l; do
            [[ -f $f ]] && echo "$f"
        done
    done
}

# Most recently modified of the given files; ties go to the highest path.
newest() {
    (($# > 0)) && stat -f '%m %N' "$@" | sort -k1,1nr -k2,2r | head -1 | cut -d' ' -f2-
}

# Does answer file $1 have a line for input name $2?
has_line() { [[ -f $1 ]] && grep -qE "^[[:space:]]*$2([[:space:]]|$)" "$1"; }

# Resolve a target to an existing solution file. Sets year day part lang file.
# Target: [YEAR/][DAY][PART][.LANG] or a path ending in YEAR/dayDD/P.LANG; pieces
# not given come from the cwd (inside a year or day dir), then the newest solution.
resolve_solution() {
    local t=$1 cwd=${MISE_ORIGINAL_CWD#"$PWD"} y="" d="" p="" l="" hint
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
    if [[ -z $y ]]; then
        y=$(newest $(solutions))
        [[ -n $y ]] || die "No solutions found"
        y=${y%%/*}
    fi
    if [[ -n $d && -z $p ]]; then
        if [[ $((10#$d)) != $(last_day "$y") ]] && has_line "$y/day$d/a.ans" input; then p=b; else p=a; fi
    fi

    file=$(newest $(solutions "$y" "$d" "$p" "$l"))
    if [[ -z $file ]]; then
        hint="$y/${d:+day$d/}${p}${l:+.$l}"
        die "No solution for $hint; set one up with: aoc bs ${y}/${d#0}${p}${l:+.$l}"
    fi
    [[ $file =~ ^(20[0-9][0-9])/day([0-9][0-9])/([ab])\.([a-z]+)$ ]]
    year=${BASH_REMATCH[1]} day=${BASH_REMATCH[2]} part=${BASH_REMATCH[3]} lang=${BASH_REMATCH[4]}
}
