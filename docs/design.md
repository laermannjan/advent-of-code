# Repo design

Status: agreed 2026-10-07, reviewed, implementation in progress on branch `tooling`.

## Requirements

1. Fast December loop: set up, check examples, run input, submit. One key from nvim.
2. Polyglot: pick language per year or day. New language in minutes.
3. Idiomatic code: LSP, formatter, deps work without hacks.
4. Archive guaranteed: any solution reruns years later and verifies itself.
5. Print-debug freely; answer never polluted.
6. Global helpers only for stable, correct primitives (input reading, iterators, gcd, dbg). Evolving helpers (Grid) stay per year: old code never constrains new code.
7. Minimal glue, no env vars to configure (except the cookie), no flags.

## Truths

- Key: (year, day, part). Last day is 25 until 2024, 12 from 2025; it has one part.
- One input per (year, day, account), shared by both parts. Answers are short strings without whitespace.
- Examples carry an expected answer per part, sometimes settings the input does not encode (grid size, steps). The same example can need different settings per part, or several within one part (2023/11, 2023/21).
- Part 2 text appears only after part 1 is solved. A solved part's page shows "Your puzzle answer was X".
- An accepted answer is ground truth forever.
- Only universal interface across languages: the process.

## Layout

Unchanged: `YEAR/dayDD/` holds data and solutions; `YEAR/` holds each language's project (`pyproject.toml`, `Cargo.toml`, `go.mod`) and `mise.toml` pins.

```
2023/day11/
  puzzle.html    puzzle article(s) as served; gitignored         load
  input.txt      personal input                                  load
  example.txt    example input, copied verbatim from the page    extract
  example2.txt   any name works (larger.txt, edge.txt)           extract
  a.ans          expected answers for a.*                        extract, load
  b.ans          expected answers for b.*                        extract, load
  a.py  b.py     solutions; only [ab].<ext> counts               new
```

Every `*.txt` is an input, named by its stem. `<part>.ans` holds one line per run: input name, optional `key=value` settings, expected answer last. Columns are separated by any whitespace (align freely), `#` starts a comment, blank lines are ignored.

```
# a.ans
example  374
input    <accepted answer>

# b.ans
example  factor=10   1030
example  factor=100  8410
input    <accepted answer>
```

- An input runs for a part only if that part's `.ans` lists it. Shared examples appear in both files; nothing in the file name encodes the part.
- The same input may appear on several lines with different settings.
- Answer `?`: run, don't compare (ASCII-art answers, examples without a known answer).
- The `input` line comes from the puzzle page, never typed.
- Existing `puzzle.md` files stay tracked; new puzzle files are gitignored.

Rejected: year-first (`YEAR/py/`) and split (`data/` + `lang/YEAR/`) layouts, which only remove the Rust `[[bin]]` glue at the cost of moving every file. Per-example sidecars (`.a`, `.b`, `.env`), which multiply files and cannot vary settings per part. Settings in stdin or argv: stdin must stay the puzzle text, and argv needs a parser per language.

## Solution contract

- stdin: input, exactly the puzzle text.
- env: settings, by name, with the real-input value as default: `factor = int(os.environ.get("factor", 1_000_000))`. No parsing in any language.
- stdout: answer. stderr: anything (Python: `dbg()` from `utils`).
- exit code != 0: failure.
- Parts a and b are separate programs; b starts as a copy of a.
- By hand: `factor=10 python b.py < example.txt`.
- Legacy: old solutions print the answer as the last stderr line or the last stdout line among debug output. A check passes if the expected answer equals the trimmed stdout, the last stdout line, or the last stderr line; the output says which matched. Old solutions need no edit and no config.

## Targets

One positional token, every piece optional: `[YEAR/][DAY][PART][.LANG]`, or a real path.

```
12a              day 12 part a
12a.rs           fake filename: extension picks the language
3.rs             day 3, Rust
2022/12a         explicit year
2024/day12/a.rs  real path (nvim passes %)
```

A first word that is a bare name (letters, digits, `-`, `_`; not `a` or `b`) is not a target but an input name (`aoc run input`).

Inference, first match wins; every task prints what it resolved:

- Year: explicit, then cwd inside a year (`MISE_ORIGINAL_CWD`), then (`bs` in December) current year, then newest solution's year.
- Day: explicit, then cwd inside a day, then newest solution (`run`, `submit`) or next step (`bs`).
- Part: explicit, then newest solution; with only a day known: b if `a.ans` has an `input` line (and the day is not the last), else a.
- Lang: `.lang`, then existing file (newest if several), then the year's newest solution language.
- Newest = most recently modified `[ab].<ext>` (extensions of the `exec:*` tasks); ties go to the highest path. No state file.
- `bs` next step: part b of the newest day if `a.ans` has an `input` line, b is missing and the day is not the last; else the day after the newest day with an `input.txt`, never past `last_day(year)`.

## Tasks

Tasks never overwrite user content (solutions, examples, `.ans` lines); reruns are no-ops apart from refreshing `puzzle.html`.

| Task | Job |
|---|---|
| `load <day>` | `input.txt` if missing; `puzzle.html` unless it already shows every answer; append missing `input` lines to `<part>.ans` from "Your puzzle answer was" |
| `extract <day>` | for each part shown in `puzzle.html` whose `.ans` has no example line and no `# no examples`: Claude picks the example code blocks and, per block, a list of (part, settings, answer) entries, so a series like 2024/11 ("after 1..6 blinks", "after 25 blinks") yields one line per step; the task copies the blocks verbatim (tags stripped, entities unescaped) to free names, skips inputs already present by content, appends lines |
| `new <solution>` | copy template (part b copies a); for Rust also add the `[[bin]]` entry |
| `exec:<lang> <file>` | run one file, stdin to stdout, in the year dir (hidden) |
| `bs [target]` | `load`, `extract`, `new`; without a target it first refreshes the newest day's answers, so a part a solved in the browser leads to part b |
| `run [target] [input]` | see below |
| `submit [target]` | run input; take stdout if it is one line, else ask; confirm y/N; post; `load` to record the accepted answer |
| `check [target]` | compare every solution against its `input` line; all years without target; lists parts without an answer; never fetches |

Target resolution is a `lib.sh` function, not a task.

`run`:

1. Solution missing: abort with a hint (`aoc bs 3b`).
2. Input piped or redirected (`[[ -p /dev/stdin || -f /dev/stdin ]]`): run once on it; no compare, no fetch.
3. Data missing: `load` for `input.txt`; `extract` when `<part>.ans` has no example line.
4. Selection: the lines of `<part>.ans` for the given input name (default: every line except `input`). No example lines: run `example*.txt` unchecked, unless the file says `# no examples`.
5. Per line: unset every setting named in the file, export the line's settings, `exec`, compare; `?` only prints.

Settings for own runs come from the shell: `factor=100 aoc run 3b < custom.txt`.

## Wiring

- `[shell_alias] aoc = "mise run"`. Tasks are bash files in `mise-tasks/` with `#USAGE` args; shared code (target resolution, `last_day`, `.ans` helpers) in `mise-tasks/lib.sh`. `extract` hands HTML and JSON to `mise-tasks/extract.py` (stdlib only). Helpers are not executable, so mise does not list them as tasks. All bash targets 3.2 (macOS `/bin/bash`).
- Global `PYTHONPATH` stays in root `mise.toml`: pyright needs it when its root is a year dir.
- Language adapters in root `mise.toml`; a year overrides one by defining the same task in its own `mise.toml`. Settings pass through as env, so adapters forward nothing:

```toml
[tasks."exec:py"]
usage = 'arg "<file>"'
dir = "{{cwd}}"        # the year dir passed via `mise -C`
raw = true
hide = true
run = "uv run python {{usage.file}}"

[tasks."exec:rs"]
usage = 'arg "<file>"'
dir = "{{cwd}}"
raw = true
hide = true
run = 'cargo run -qr --bin "$(dirname {{usage.file}})-$(basename {{usage.file}} .rs)"'
```

- Env: only `AOC_COOKIE`, in `mise.local.toml` (globally gitignored). `AOC_YEAR`, `AOC_LANG` removed.
- Setting names: the word the puzzle text uses (`blinks`, `row`, `width`, `connections`, `expansion` from "Cosmic Expansion"); if the text has none, a terse name whose value reads unambiguously (`max_coordinate=6` for "coordinates range from 0 to 6", not `size`). Settings equal to the real puzzle's value are left out, except inside a series (2021/06 `days=18`, `days=80`).
- `extract`: `claude -p --model sonnet --tools "" --output-format json --json-schema ...` on the numbered code blocks; it returns block indices, answers per part and only settings the input does not contain. The task writes all files. Traps the prompt names, all seen in the first full run (Haiku, 94 days): part 2 drawings of an example (2021/15 tiled, 2023/12 unfolded, 2024/15 widened), display-wrapped input lines (2021/08, 2021/20), the account's own answer taken for the example's (2022/10b). Sonnet re-run on all days (2026-10-07): names stable when the text has a word for the setting, drifting otherwise (2023/11: `times_larger`, `expansion`); selection on long series varies between runs (2024/11 once took the illustration block); it still picks display-wrapped blocks (2021/08, 2021/20) and keeps answering a different question on 2024/20 (set to `# no examples` by hand). Wrong lines surface as failing examples in `run`; fix them by hand. AoC HTML quirks handled in code: `<` and `>` unescaped inside code blocks (2023/19), a block closed as `</pre></code>` (2022/03).
- curl sends a User-Agent with the repo URL (AoC automation rules); backfill loops are throttled.
- nvim keybinds pass `%`.

Verified in scratch dirs (mise 2026.10.3, fish): root task overridden by year `mise.toml`; `dir = "{{cwd}}"` runs in the `-C` dir with year pins applied; stdout captured clean, stderr to terminal; `MISE_ORIGINAL_CWD`; env settings reach the solution through `mise run` and fish's `key=value cmd` prefix; `claude -p --json-schema` extraction (8 s, $0.03).

## Migration

- Restore `utils/misc.py` from `python/adventofcode/lib.py` at `28afd2f^` (7 files in 2021 import it; the old `utils/misc.py` was always empty).
- Delete strays: `2024/day0{1..6}/main.py` (import deleted `utils.execute`), `2023/day04/main.go` (uses missing `utils.Day`), `2023/day18/main.go` (two `main` functions), `2021/day0{2..5}/0N.rs` (not in Cargo.toml), empty `2025/day22/`.
- Turn the 16 `solution*.txt` into `.ans` lines and drop duplicate example inputs. Series become one line per step with settings (2024/11: `example blinks=6 22`, `example 55312`); an old solution that hardcodes the value fails those lines until it reads the setting from env.
- Mark ASCII-art parts `?` (2021/13b, 2022/10b).
- Backfill `input` lines: `load` over every day with a solution, one request per second:
  `bash -c 'for d in 20*/day*; do ls $d/[ab].* >/dev/null 2>&1 || continue; mise run -q load ${d%%/*}/$((10#${d##*day})); sleep 1; done'`
- Templates: answer to stdout, `dbg` in Python (`utils/__init__.py`), Go compiles and carries `//go:build ignore`; same line added to 2023 Go files. Repair `2023/day17/b.go`, whose first line lost `pack` in 5237ccc.

## TODO

- Deferred, not part of this work: purge inputs and `puzzle.md` from public history (`git filter-repo`), then keep them private. Until then tracked files stay as they are.
- Later, if missed: `watch` (`mise watch` + watchexec), `bench` (hyperfine).

## Phases

A (done): `exec:*`, target resolution, `run`. B (done): migration of existing data, strays. C (done, tested offline with a fake AoC and a fake `claude`): `load`, `extract`, `new`, `bs`. D (done): `submit`, `check`, backfill and a full extract run. E (done): templates, nvim, README. Each phase is tested on real days and reviewed before the next.

## Archive state (2026-10-07)

After backfill and a full extract, every solution has its accepted answer. `aoc check`: 194 of 200 pass, 1 unchecked (2021/13b), 5 known failures below. Examples (Sonnet extraction): 233 pass, 6 fail (the known ones), 3 unchecked, 11 parts without examples. Fixed on the way: 2024/04 (read stdin twice), 2025/03b (left at the part a value), settings read from env instead of hardcoded (2022/15a, 2023/11b, 2024/14a, 2024/18, 2025/08a), answers printed in a way checks cannot read (2021/08b, 2021/09a, 2021/17b, 2023/17, 2024/11b), 2024/10a crashing on the `.` tiles of the puzzle's small examples.

Known failures, left as they are:

- 2021/18b: prints 4469, accepted 4770; prints part a's value on the example.
- 2025/06b: wrong on example and input.
- 2021/03 Rust: assumes the real input's 12-bit width, fails the examples (the Python solutions pass).
- 2024/01 Zig: Zig 0.13 no longer links on current macOS; port to a current Zig.
- 2022/10b: `todo!()`.

Unchecked (`?`): ASCII-art answers (2021/13b, 2022/10b; the letters are kept as a comment), and examples that solutions written for the real input cannot solve (2024/17b, 2024/23b, 2025/12a).
