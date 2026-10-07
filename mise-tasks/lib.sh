# Shared by the load and run tasks (not executable, so not a task); paths are relative to the repo root.

year=$AOC_YEAR
lang=$AOC_LANG

parse_day() {
    local raw_day="$1"
    if [[ "$raw_day" =~ ^[0-9]+$ ]] && ((10#$raw_day >= 1 && 10#$raw_day <= 25)); then
        printf "%02d" "$((10#$raw_day))"
    else
        echo "Day must be between 1 and 25" >&2
        exit 1
    fi
}

# Parse day and part from format like "5a" -> "05 a"
parse_day_part() {
    if [[ "$1" =~ ^([0-9]+)([ab])$ ]]; then
        echo "$(parse_day "${BASH_REMATCH[1]}") ${BASH_REMATCH[2]}"
    else
        echo "Invalid format. Expected: <day><part> (e.g., 5a)" >&2
        exit 1
    fi
}

# Find latest day with an input file
get_latest_input_day() {
    find "$year" -type f -name "input.txt" | sort -r | head -n1 | sed -E 's/.*day([0-9]+).*/\1/'
}

get_latest_solution() {
    local solution_path
    solution_path=$(find "$year" -type f -name "[ab].$lang" | sort -r | head -n1)
    if [[ -z "$solution_path" ]]; then
        echo "No solution files found for language $lang in year $year" >&2
        exit 1
    fi
    local day part
    day=$(echo "$solution_path" | sed -E 's/.*day([0-9]{2}).*/\1/')
    part=$(echo "$solution_path" | sed -E 's/.*\/([ab])\.[^.]+/\1/')
    echo "$day $part"
}
