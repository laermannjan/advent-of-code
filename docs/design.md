# Repo design

Status: agreed 2026-10-07, extraction reworked 2026-10-08, merged into `main` 2026-12-02.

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
- Examples carry an expected answer per part, sometimes parameters the input does not encode (steps, a row, a threshold). The same example can need several values within one part (2023/11, 2023/21).
- Part 2 text appears only after part 1 is solved. A solved part's page shows "Your puzzle answer was X".
- An accepted answer is ground truth forever.
- Only universal interface across languages: the process.

## Layout

Unchanged: `YEAR/dayDD/` holds data and solutions; `YEAR/` holds each language's project (`pyproject.toml`, `Cargo.toml`, `go.mod`) and `mise.toml` pins.

```
2023/day11/
  puzzle.html    puzzle article(s) as served                     load
  input.txt      personal input                                  load
  example.txt    example input, copied verbatim from the page    extract
  example2.txt   any name works (larger.txt, edge.txt)           extract
  a.ans          expected answers for a.*                        extract, load
  b.ans          expected answers for b.*                        extract, load
  a.py  b.py     solutions; only [ab].<ext> counts               new
```

Every `*.txt` is an input, named by its stem. `<part>.ans` holds one line per run: input name, the part's parameters as `key=value`, expected answer last (none yet on an unsolved `input` line). Columns are separated by any whitespace (align freely), `#` starts a comment, blank lines are ignored.

```
# a.ans
example  374
input    <accepted answer>

# b.ans
input    expansion_factor=1000000  <accepted answer>
example  expansion_factor=10       1030
example  expansion_factor=100      8410
```

- An input runs for a part only if that part's `.ans` lists it. Shared examples appear in both files; nothing in the file name encodes the part.
- The same input may appear on several lines with different parameter values.
- Every line of a part lists all of its parameters, the `input` line too (with the real values), so each line says fully what it runs.
- Answer `?`: run, don't compare (ASCII-art answers, examples a solution cannot solve).
- The `input` line's parameters come from `extract`, its answer from the puzzle page (`load`); never typed.
- A part is solved when its `input` line has an answer.
- `input.txt`, `example*.txt` and `puzzle.*` are git-crypt encrypted (`.gitattributes`). Every task but `unlock` refuses to run while the clone is locked: it would read ciphertext, and new files would be committed in plaintext.

Rejected: year-first (`YEAR/py/`) and split (`data/` + `lang/YEAR/`) layouts, which only remove the Rust `[[bin]]` glue at the cost of moving every file. Per-example sidecars (`.a`, `.b`, `.env`), which multiply files and cannot vary parameters per part. Parameters in stdin or argv: stdin must stay the puzzle text, and argv needs a parser per language.

## Parameters

A part's solution is a function: input → answer, with every rule of the part's text built in. A parameter is a value it needs besides the input that is not the same for every example and the real input of the part, and that the input does not determine.

- Not a parameter: a value fixed within the part, even if part 2 changes it (a rule: 2024/20's cheat length 2, then 20); a value the input determines (2024/14's grid size, spanned by the robots' positions); what the question asks for (2024/18b's byte).
- Name: the text's word for it (`blinks`, `row`, `connections`, `steps`); else a terse descriptive name (`expansion_factor`).
- Answer: the result the text states for an example, to the part's own question; never derived. 2024/20 lists cheats saving exactly X picoseconds while the question asks for at least 100, so it has no examples.

## Solution contract

- stdin: input, exactly the puzzle text.
- env: parameters, by name. Every run passes them, the input line too, so read them without a default and a missing one fails loudly: `blinks = int(os.environ["blinks"])` (older solutions default to the real value). No parsing in any language.
- stdout: answer. stderr: anything (Python: `dbg()` from `utils`).
- exit code != 0: failure.
- Parts a and b are separate programs; b starts as a copy of a.
- By hand: `blinks=6 python a.py < example2.txt`.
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
- Part: explicit, then newest solution; with only a day known: b if part a is solved (and the day is not the last), else a.
- Lang: `.lang`, then existing file (newest if several), then the year's newest solution language.
- Newest = most recently modified `[ab].<ext>` (extensions of the `exec:*` tasks); ties go to the highest path. No state file.
- `bs` next step: part b of the newest day if part a is solved, b is missing and the day is not the last; else the day after the newest day with an `input.txt`, never past `last_day(year)`.

## Tasks

Tasks never overwrite user content (solutions, examples, `.ans` lines; `load` only adds the answer to an `input` line); reruns are no-ops apart from refreshing `puzzle.html`.

| Task | Job |
|---|---|
| `load <day>` | `input.txt` if missing; `puzzle.html` unless it already shows every answer; the accepted answer from "Your puzzle answer was", added to the part's `input` line (or as a new `input` line) |
| `extract <day>` | for each part shown in `puzzle.html` whose `.ans` has no example line and no `# no examples`: Claude returns the part's question, its parameters with their real values, and one run per stated answer (quote, block or inline example, parameter values, answer), so a series like 2024/11 ("after 1 blink", "after 6", "after 25") yields one line per step; the task drops parameters that do not vary, copies the blocks verbatim (tags stripped, entities unescaped) to free names, skips inputs already present by content, writes the `input` line with the parameters and appends the runs |
| `new <solution>` | copy template (part b copies a); for Rust also add the `[[bin]]` entry; the first solution of a language in a year creates the year's project (see Toolchain versions) |
| `exec:<lang> <file>` | run one file, stdin to stdout, in the year dir (hidden) |
| `bs [target]` | `load`, `extract`, `new`; without a target it first refreshes the newest day's answers, so a part a solved in the browser leads to part b |
| `run [target] [input]` | see below |
| `submit [target]` | run input; take stdout if it is one line, else ask; confirm y/N; post; `load` to record the accepted answer |
| `unlock` | prompt for the base64 git-crypt key and unlock the clone (once per clone) |
| `check [target]` | compare every solution against its `input` line (with its parameters); all years without target; lists parts without an answer; never fetches |

Target resolution is a `lib.sh` function, not a task.

`run`:

1. Solution missing: abort with a hint (`aoc bs 3b`).
2. Input piped or redirected (`[[ -p /dev/stdin || -f /dev/stdin ]]`): run once on it; no compare, no fetch.
3. Data missing: `load` for `input.txt`; `extract` when `<part>.ans` has no example line.
4. Selection: the lines of `<part>.ans` for the given input name (default: every line except `input`). No example lines: run `example*.txt` unchecked, unless the file says `# no examples`.
5. Per line: unset every parameter named in the file, export the line's parameters, `exec`, compare; `?` or no answer only prints.

`submit` runs with the `input` line's parameters. Parameters for own runs come from the shell: `blinks=25 aoc run 11a < custom.txt`.

## Wiring

- `[shell_alias] aoc = "mise run"`. Tasks are bash files in `mise-tasks/` with `#USAGE` args; shared code (target resolution, `last_day`, `.ans` helpers) in `mise-tasks/lib.sh`. `extract` hands HTML and JSON to `mise-tasks/extract.py` (stdlib only). Helpers are not executable, so mise does not list them as tasks. All bash targets 3.2 (macOS `/bin/bash`).
- Global `PYTHONPATH` stays in root `mise.toml`: pyright needs it when its root is a year dir.
- Language adapters in root `mise.toml`; a year overrides one by defining the same task in its own `mise.toml`. Parameters pass through as env, so adapters forward nothing:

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
- `extract` prompt: the page goes first in `<puzzle>` tags, then the task, the definitions above, five contrasting cases and the steps (copy the question, list the parameters, quote each stated answer, check each run). The JSON schema orders the fields the way the model should reason: question, parameters, then per run quote before answer. Built from Anthropic's prompting guide: long document first, explain why instead of listing rules, quotes before answers, 3-5 diverse examples, positive definitions, a final check.
- `extract` call: `claude -p --model opus --effort xhigh --tools "" --setting-sources "" --strict-mcp-config --system-prompt ...` in a neutral cwd. Without the system prompt, setting sources, MCP and cwd isolation, every call also got the user's CLAUDE.md, memory, hooks and MCP instructions.
- Extraction history: Haiku (first full run) took part 2 drawings of an example (2021/15 tiled, 2023/12 unfolded, 2024/15 widened), display-wrapped lines (2021/08, 2021/20) and the account's own answer (2022/10b). Sonnet with a rule-list prompt drifted on names and answered a different question on 2024/20 in every run. With the current prompt on all 94 days (2026-10-08, every extracted line checked by running the repo's solutions): Sonnet $2.49, 4 errors (wrapped blocks in 2021/08, a stack drawing without moves as 2022/05b's input, 2024/18's grid size as a parameter); Opus $4.69, no errors, more single-line examples, and it drops every display-wrapped block (2021/08, 2021/20, 2025/02 keep hand-unwrapped examples). Both found the `steps` parameter of 2021/11a that the old data missed. Wrong lines surface as failing examples in `run`; fix them by hand. AoC HTML quirks handled in code: `<` and `>` unescaped inside code blocks (2023/19), a block closed as `</pre></code>` (2022/03).
- curl sends a User-Agent with the repo URL (AoC automation rules); backfill loops are throttled.
- nvim keybinds pass `%`.

Verified in scratch dirs (mise 2026.10.3, fish): root task overridden by year `mise.toml`; `dir = "{{cwd}}"` runs in the `-C` dir with year pins applied; stdout captured clean, stderr to terminal; `MISE_ORIGINAL_CWD`; env parameters reach the solution through `mise run` and fish's `key=value cmd` prefix; `claude -p --json-schema` extraction (8 s, $0.03).

## Toolchain versions

Old solutions must keep running. A language is pinned only where new versions break old code, in the file its own tooling reads; everything else runs on the newest toolchain, and `aoc check` catches breakage.

- Python: `YEAR/.python-version` (minor version) and `uv.lock`. uv installs the interpreter itself, whatever mise provides. Minor versions remove things.
- Go: the `go` line in `go.mod`, run on the newest Go. Go promises compatibility, the `go` line keeps old behaviour (GODEBUG defaults), and `GOTOOLCHAIN=auto` fetches a newer Go if a module requires one.
- Rust: edition and `Cargo.lock`, run on the newest stable (2026-12-02: 2021 and 2022 give the same results on 1.100.1 as on 1.98.1). If a year breaks, pin it in `YEAR/mise.toml` (`rust = "1.98"`), not in `rust-toolchain.toml`: mise sets `RUSTUP_TOOLCHAIN`, which overrides that file.
- Zig: exact version in `YEAR/mise.toml` (2024: `0.17`); it breaks code with nearly every release and has no version file of its own. Lua: `5.4`, same file.
- Root `mise.toml`: `latest` for every tool, the default for a new year. No `mise.lock` (removed 2026-12-02): it pinned only patch levels, froze `latest` at the day it was written, and printed a `lock rust@…` line on every run, because core:rust records no download URL and the entry never completes.
- `new` writes the year's project when a language's first solution in it is created, with the language's own tools: Python `uv init --bare` and `uv python pin` with the current minor (`mise latest python`); Go `go mod init` (the `go` line is the current Go) with `lj/utils` replaced by `../utils`; Rust a `Cargo.toml` with edition 2024, `../utils/lib.rs` as its library and `itertools`. Zig and Lua have no template, so their pins are written by hand.
- Pins decay too: an old toolchain stops working on a newer OS (Zig 0.13 no longer links on current macOS). Then port the solution instead of keeping the toolchain alive, and move the pin (2024/01 went from 0.13 to 0.17 on 2026-12-02).
- Cached builds in `target/` hide a broken toolchain or linker (2026-12-02: an unaccepted Xcode license broke every fresh Rust build while `aoc check` passed). `cargo clean` before a full check when it matters.

## Migration

- Restore `utils/misc.py` from `python/adventofcode/lib.py` at `28afd2f^` (7 files in 2021 import it; the old `utils/misc.py` was always empty).
- Delete strays: `2024/day0{1..6}/main.py` (import deleted `utils.execute`), `2023/day04/main.go` (uses missing `utils.Day`), `2023/day18/main.go` (two `main` functions), `2021/day0{2..5}/0N.rs` (not in Cargo.toml), empty `2025/day22/`.
- Turn the 16 `solution*.txt` into `.ans` lines and drop duplicate example inputs. Series become one line per step with parameters (2024/11: `example blinks=6 22`); an old solution that hardcodes the value fails those lines until it reads the parameter from env.
- Mark ASCII-art parts `?` (2021/13b, 2022/10b).
- Backfill `input` lines: `load` over every day with a solution, one request per second:
  `bash -c 'for d in 20*/day*; do ls $d/[ab].* >/dev/null 2>&1 || continue; mise run -q load ${d%%/*}/$((10#${d##*day})); sleep 1; done'`
- Templates: answer to stdout, `dbg` in Python (`utils/__init__.py`), Go compiles and carries `//go:build ignore`; same line added to 2023 Go files. Repair `2023/day17/b.go`, whose first line lost `pack` in 5237ccc.

## TODO

- Deferred, not part of this work: purge inputs and `puzzle.md` from public history (`git filter-repo`), then keep them private. Until then tracked files stay as they are.
- Later, if missed: `watch` (`mise watch` + watchexec), `bench` (hyperfine).

## Phases

A (done): `exec:*`, target resolution, `run`. B (done): migration of existing data, strays. C (done, tested offline with a fake AoC and a fake `claude`): `load`, `extract`, `new`, `bs`. D (done): `submit`, `check`, backfill and a full extract run. E (done): templates, nvim, README. Each phase is tested on real days and reviewed before the next.

## Archive state (2026-12-02)

After backfill and the Opus extraction, every solution has its accepted answer. `aoc check`: 198 of 200 pass, 2 unchecked (the ASCII-art answers), none fail. Examples (counted 2026-10-08): 299 pass, 3 unchecked, 11 parts without examples; the 6 that failed then pass now. Fixed on the way: 2024/04 (read stdin twice), 2025/03b (left at the part a value), parameters read from env instead of hardcoded (2021/11a, 2022/15a, 2023/11b, 2024/18a, 2025/08a), grid sizes derived from the input (2024/14a, 2024/18), answers printed in a way checks cannot read (2021/08b, 2021/09a, 2021/17b, 2023/17, 2024/11b), 2024/10a crashing on the `.` tiles of the puzzle's small examples. On 2026-12-02 the former known failures: 2021/18b (computed part a's answer), 2025/06b (dropped the last problem), 2021/03 Rust (assumed 12 bits), 2024/01 Zig (ported from 0.13, which no longer links on current macOS, to 0.17), 2022/10b (`todo!()` after drawing the letters).

Unchecked (`?`): ASCII-art answers (2021/13b, 2022/10b; the letters are kept as a comment), and examples that solutions written for the real input cannot solve (2024/17b, 2024/23b, 2025/12a; the stated answer is kept as a comment).
