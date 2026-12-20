# Repo design

Status: tooling agreed 2026-10-07, merged into `main` 2026-12-02. CLI redesign (commands, targets, run, output, wiring) agreed and built 2026-12-06 on branch `cli`. Open points: see Open.

## Requirements

1. Fast December loop: set up, check examples, run input, submit. One key from nvim.
2. Polyglot: pick language per year or day. New language in minutes.
3. Idiomatic code: LSP, formatter, deps work without hacks.
4. Archive guaranteed: any solution reruns years later and verifies itself.
5. Print-debug freely; answer never polluted.
6. Global helpers only for stable, correct primitives (input reading, iterators, gcd, dbg). Evolving helpers (Grid) stay per year: old code never constrains new code.
7. Minimal glue, no env vars to set by hand (`aoc setup` writes the cookie and the choice about Claude), no flags.
8. Do what I want, built from do what I say: workflows chain steps, and every step is a command of its own. Every guess is printed with its reason and every step a workflow takes is shown, so all of it can be learned from the command line.
9. Output readable at a glance: one meaning per style, each line useful on its own, the same text whether it goes to a terminal or a pipe.

## Truths

- Key: (year, day, part). Last day is 25 until 2024, 12 from 2025; it has one part.
- One input per (year, day, account), shared by both parts. Answers are short strings without whitespace.
- Examples carry an expected answer per part, sometimes parameters the input does not encode (steps, a row, a threshold). The same example can need several values within one part (2023/11, 2023/21).
- Part 2 text appears only after part 1 is solved. A solved part's page shows "Your puzzle answer was X".
- A day unlocks at midnight US Eastern (UTC-5).
- An accepted answer is ground truth forever.
- Only universal interface across languages: the process.

## Layout

Unchanged: `YEAR/dayDD/` holds data and solutions; `YEAR/` holds each language's project (`pyproject.toml`, `Cargo.toml`, `go.mod`) and `mise.toml` pins.

```
2023/day11/
  puzzle.html    puzzle article(s) as served                     get
  input.txt      personal input                                  get
  example.txt    example input, copied verbatim from the page    extract
  example2.txt   any name works (larger.txt, edge.txt)           extract
  a.ans          expected answers for a.*                        extract, get, submit
  b.ans          expected answers for b.*                        extract, get, submit
  a.py  b.py     solutions; only [ab].<ext> counts               scaffold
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
- The `input` line's parameters come from `extract`, its answer from the puzzle page (`get`) or from `submit`; never typed.
- Rejected answers are kept as comments, `# wrong 1200 too high` (`submit`), so they are never sent twice.
- A part is solved when its `input` line has an answer.
- `input.txt`, `example*.txt` and `puzzle.*` are git-crypt encrypted (`.gitattributes`). Every command but `setup` refuses to run while the clone is locked: it would read ciphertext, and new files would be committed in plaintext.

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
- By hand: `blinks=6 uv run python a.py < example2.txt`.
- Legacy: old solutions print the answer as the last stderr line or the last stdout line among debug output. A check passes if the expected answer equals the trimmed stdout, the last stdout line, or the last stderr line. Old solutions need no edit and no config.

## Commands

Two layers. Steps do what they are told: one thing to one target, never another step, and running one twice changes nothing the second time. Workflows decide what to do, then run steps and show each one as a line, so the steps are learned by watching. Every target is optional and as loose as you like: commands that prepare a part (`scaffold`, `get`, `extract`) take the current part, commands that need a solution (`run`, `submit`) the file edited last. `scaffold` only creates files, but every part starts with it, so it is listed with the workflows.

| Command | Kind | Does |
|---|---|---|
| `aoc` | workflow | status: the year's progress, what `scaffold` and `run` would pick and why, the commands |
| `aoc run [target] [input]` | workflow | run solutions and compare; gets missing data first; on an unsolved input, offer to submit (see Run) |
| `aoc get [target]` | step | a day's input, puzzle text and accepted answers |
| `aoc extract [target]` | step | a part's examples and parameters from the puzzle text (asks Claude, see Extraction) |
| `aoc scaffold [target]` | workflow | a solution file, and the year's language project if it is the first |
| `aoc submit [target] [answer]` | step | send an answer (without one, ask to send the solution's last line on the input), record AoC's verdict |
| `aoc setup` | setup | what a fresh clone needs: decrypt the puzzle data, save the AoC session, choose whether Claude extracts examples |
| `aoc completions <shell>` | setup | print the completion script for fish, zsh or bash |

Replaced: `bs` (by `scaffold` then `run`, and by `run`'s chain after a correct answer), `load` (`get`), `new` (`scaffold`), `check` (`aoc run . input`). The language adapters stay hidden `exec:<lang>` mise tasks (Wiring).

- `get`: `input.txt` if missing; `puzzle.html` until it shows every answer; the accepted answer from "Your puzzle answer was", added to the part's `input` line. Before the day unlocks it sends nothing and creates nothing (not even the day folder) and says when it unlocks.
- `extract`: for each part shown in `puzzle.html` whose `.ans` has no example line and no `# no examples` (see Extraction). When Claude is missing, fails or was turned off in `aoc setup`, a workflow skips the step, shows why (`· extract 2026/7  skipped  claude not found`) and goes on without examples; `aoc extract` itself fails. Later runs then don't download a puzzle text again that already shows the part.
- A new day: `aoc scaffold` (the current part's file), then `aoc run`, which gets and extracts the examples it is missing. A part solved in the browser: `aoc get` records its answer, and the current part moves on. A `get` workflow (`get` plus `extract`) was dropped 2026-12-06: two of the three setup steps, neither a step nor the whole job.
- `scaffold`: copies `template.<lang>`, or for part b the part a solution in the same language; for Rust adds the `[[bin]]` entry; the first solution of a language in a year creates the year's project (Toolchain versions). It writes code only, never data, and `get` writes data only, so the two work in either order.
- `submit`: posts the answer, then by verdict: correct, the answer is added to the part's `input` line; too high, too low or wrong, a `# wrong` comment in the `.ans`; too recent, says how long to wait. It refuses an answer of more than one word, one already rejected or outside a recorded too high/too low bound, and says why. Without an answer it runs the solution on its input and asks before sending its last stdout line, so it needs a terminal; unlike `run input`'s offer it also takes a solution that prints more than one line. The first argument is always the target, so a typed answer needs one (`aoc submit 12 4711`). Mostly `run input`'s offer submits. ASCII-art answers are typed: `aoc submit 2021/13b EFJKZLBL`.
- `setup`: three steps, each checked first and asked only if missing, so it can run again any time. A fresh clone starts it as `mise exec -- aoc setup`: `aoc` can't do mise's part itself, as it needs uv and its place on PATH from mise, but `mise exec` trusts the repo's config (for good) and installs the missing tools before it runs a command. Puzzle data: git-crypt itself, if it is missing, through `mise bootstrap packages apply`, where mise picks the package manager (an entry without one needs mise 2026.11.6, hence `min_version` in `mise.toml`); a plain `mise bootstrap` would also apply the packages, dotfiles and tasks of the user's global config and of parent directories, so `setup` hides those from it. Then the base64 git-crypt key (from the password manager, made with `git-crypt export-key - | base64`). AoC session: the cookie, checked against AoC's front page before it is saved. Examples: whether Claude extracts them, asked every time, since that is how to change it; after a no, `extract` never asks Claude. Cookie and choice go to `mise.local.toml` as `AOC_COOKIE` and `AOC_EXTRACT`.

No command overwrites user content (solutions, examples, `.ans` lines); `get` and `submit` only add an answer to an `input` line, `submit` a comment.

Exit code: 2 when `aoc` stops with an `aoc:` message (a bad target, locked data), 1 when a line ended in `!` or `✗`, else 0.

## Targets

One positional token, every piece optional: `[YEAR/][DAY][PART][.LANG]`, with or without a slash before the part (`2022/12/a.rs`), or a real path.

```
12a              day 12 part a
12a.rs           fake filename: extension picks the language
3.rs             day 3, Rust
2022/12a         explicit year
2024/day12/a.rs  real path (nvim passes %)
2024/            a year (run)
.                everything below the current directory (run)
```

A first word that is a bare name (letters, digits, `-`, `_`; not `a` or `b`) is not a target but an input name (`aoc run input`).

- `run`: a target selects every solution it matches: `12a` in each language it has, `12` both parts, `2024/` a year, `.` everything below the current directory. No target: the solution edited last below the current directory.
- Every other command works on one part. No target: for `submit` the solution edited last, for the others the current part, the latest part in the year with data or a solution, or the part after it once that one is solved (b, or the next day's a). Missing pieces of a given target are completed the same way.
- Year, when not given: the current directory, then the current year in December, then the newest solution's year.
- Lang, when not given: the part's existing solution (newest if several), part a's for part b, the year's newest solution's, the newest solution's, `py`.
- Newest = most recently modified `[ab].<ext>`; ties go to the highest path. No state file.
- A default is printed with its reason (`edited last`, `7b solved`). A target you typed gets exactly what it names and needs no reason.
- A default may pick the target and a command may offer the next step, but hidden state never changes what a command runs.

## Run

1. Input piped or redirected, and no input named: one run on it, no compare, no fetch. A named input wins over a pipe, so `aoc run . input` works from a git hook.
2. Selection, per solution: no input name, every line of `<part>.ans` but `input` (the examples); `input`, the input line; any other name, that input's lines; a path (anything but a bare name), that one file for every solution, like stdin: unchecked, parameters from the shell. A path to a file of the solution's own day that its `.ans` lists counts as its name. No example lines: `example*.txt` unchecked, unless the file says `# no examples`.
3. Missing data: with one solution, `run` takes the `get` step first, and `extract` too when it runs examples (shown like any step); with several, it never fetches, and a missing `input.txt` is `· run input none`, not a failure.
4. Per line: export the line's parameters, run, compare; `?` or no expected answer only shows the value. A parameter set in the shell wins over the line's, also if the line leaves out one that the file names elsewhere (`blinks=42 aoc run 11a`), and the line says so: `? run example2 blinks=42  …  overrides blinks=6 in a.ans`. It is unchecked, since the recorded answer belongs to the old value, and never offered or submitted. Lines that become the same run are run once; a line that has the value already keeps its answer.
5. `aoc run input` with one solution, on an unsolved part, from a terminal, exit code 0 and one stdout line: asks to submit. Enter submits (the `submit` step), any other key skips. After a correct answer: `get`, `extract` and `scaffold` for the next part (part b, or the next day's a, which before unlock only says when).
6. Conveniences are for one solution, typed by hand: fetching missing data, the offer to submit and setting up the next part. A run over several solutions only runs and compares. Installing a year's tools is not one of them: every run needs it.
7. Solutions run one after another, never in parallel. However many a target selects, the output follows the same rules (Output): `aoc run . input` is 208 groups and the usual summary.

Parameters for own runs come from the shell: `blinks=25 aoc run 11a < custom.txt`.

## Output

Agreed 2026-12-06 over ten terminal mocks:

```
2026/7a.py  edited last
  ✓ run example              42                                       0.04s
  ✗ run example2 blinks=6    21         want 22                       0.03s
  ✗ run example3 blinks=6    no output  want 5                        0.02s
      ┌ step 1
      │ …
      │ ZeroDivisionError: division by zero
  ! run example3 blinks=25   exit 1                                   12.8s

1 passed · 3 failed  12.9s
failed:
  - 2026/7a.py example2 blinks=6   21, want 22
  - 2026/7a.py example3 blinks=6   no output, want 5
  - 2026/7a.py example3 blinks=25  ZeroDivisionError: division by zero
```

```
2026/7a.py  edited last
  ? run input                1234                                     0.81s
  ✓ submit 1234              correct
      ~ 2026/day07/a.ans
  · get 2026/7
      ~ 2026/day07/puzzle.html
  · extract 2026/7               $0.05
      + 2026/day07/b.ans
      + 2026/day07/example4.txt
  · scaffold 2026/7b.py
      + 2026/day07/b.py
```

- Groups: everything a command does belongs to a part. A group starts with the part (`2026/7a.py`) and the reason of a default target; its actions are indented one level; groups are separated by a blank line. The steps for the next part (`get`, `extract`, `scaffold`) stay in the group of the part that led to them and name their target, so every line is a command you could type.
- Action line: icon, verb and object (`run example2 blinks=6`, `submit 1234`, `get 2026/7`), value, secondary information, time.
- Icons: `✓` correct, `✗` wrong, `!` broke (crash, error), `?` answer not known, `·` a step without a verdict, `⠸` busy.
- Placement: while an action is busy, its line is the last line and is updated in place; what it prints goes above it. What a finished action left behind goes below it.
- Drawing: two zones. Everything above the live zone is only appended to and never redrawn, so nothing off screen ever needs redrawing. The live zone, at most about 12 lines, holds the busy action and its last 10 output lines and is redrawn in place. When the action ends, the live zone is cleared and the action's final line is appended, with its output if that is kept; then the live zone holds the next action.
- No modes: the renderer gets the same events every time (group starts, action starts, output line, action ends, file changed) and applies the same rules, whether a target selects one solution or 208. It looks at two visible facts only: whether an input was named, and whether it writes to a terminal.
- A run's own output: above its line, `┌` then `│`. While busy, its last 10 lines (cut to the terminal width), and the line counts them (`2000 lines so far`). On `✓` they disappear; otherwise all of it is printed, at most the last 1000 lines with a note of how many came before. When it is the command's only run, the output stays on `✓` too (`aoc run example`, `aoc run input`), so many runs never print everything.
- Progress: when a command runs more than one thing, the busy line says which (`3 of 4`, `123 of 208`).
- Files: below a step, `+` created, `~` changed, found by comparing the day folder before and after the step.
- Submit: the question is the submit line itself (`? submit 1234  Enter to submit, any other key to skip`), then `✓ correct`, `✗ too high  wait 1 minute`, `· skipped` or `· not sent  1200 was too high`.
- Summary after the groups: counts and total time, then `failed:` with one `- <part> <input>  <value>, want <expected>` line per wrong or crashed run (a crash shows the last line of its output).
- Piped: the same text without colour and without the live zone, each line printed once in its final form. `NO_COLOR` drops colour too.
- ASCII-art answers are ordinary `?` lines; checking the letters is up to the reader.

Styles, loudest to quietest, one meaning each:

| Style | Means |
|---|---|
| bold | the part a group is about |
| colour | the verdict, on the whole action line: green `✓`, red `✗` `!`, yellow `?` `⠸`; `·` lines stay uncoloured |
| normal | steps without a verdict, files |
| italic | a value in secondary information: the `22` in `want 22` |
| faint italic | secondary information: `edited last`, `want`, `wait` |
| faint | time |
| grey, barred | the solution's own output |

Every piece of text comes from something generic: reasons from target resolution (one fixed phrase per rule), values and `want` from the process and the `.ans` file, AoC's verdict reduced to correct / too high / too low / wrong / wait, file lines from the folder comparison, and the unlock time.

## Wiring

- `bin/aoc`: a Python script run by uv (`#!/usr/bin/env -S uv run --script`), put on PATH inside the repo by mise (`[env] _.path`); it replaced `[shell_alias] aoc` and `mise-tasks/`. Its dependencies, cyclopts and rich, are declared in the script's header and pinned in `bin/aoc.lock` (`uv lock --script bin/aoc`); uv installs them on first use. Startup measured 2026-12-06: 24 ms standard library only, 36 ms with rich, 58 ms with cyclopts. Global mise tasks cannot show up, since `aoc` is not `mise run`.
- cyclopts: `aoc --help` with the commands in three panels (Workflows, Steps, Setup), and `aoc completions fish`, a script that asks `aoc` at tab time, so it completes years, days, parts, solutions and input names. fish loads it from `~/.config/fish/completions/aoc.fish` containing `aoc completions fish | source`: at the first tab, always matching the current `aoc`. The script gets one extra line, `complete -c aoc -n __fish_use_subcommand -f`, so `aoc <tab>` offers commands only. rich: the live zone (redraw in place, cut to the terminal width, cursor restored, nothing live and no colour when piped, `NO_COLOR`). The submit question's key is read with termios.
- One module, `bin/extract.py`, holds the extraction prompt; everything else is in `bin/aoc`. Workflows call steps as functions; only the `UI` class prints, from events (group, action start, output line, action end); file lines come from comparing the watched folders before and after a step.
- Solutions run with uv's environment for the script removed (`VIRTUAL_ENV`, its `PATH` entry): every Python solution's `uv run` would warn about the wrong virtualenv. Each runs in its own process group; Ctrl-C kills the group (mise, cargo, the solution) and ends the action as `! interrupted`.
- mise keeps: git-crypt, as a system package (`[bootstrap.packages]`, installed by `aoc setup`), since git calls it outside mise too and mise has it as a tool only through conda, with its own git and some 20 more packages; tool versions and year pins; the language adapters; `AOC_COOKIE` and `AOC_EXTRACT` in `mise.local.toml` (gitignored, written by `aoc setup`); `PYTHONPATH` in root `mise.toml` (pyright needs it when its root is a year dir).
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

- Runs: `mise -C YEAR install` once per command, then `mise -C YEAR run -q exec:<lang> <file>` per run with `MISE_TASK_RUN_AUTO_INSTALL=false`. Measured 2026-12-06: 0.08 s per run instead of 0.23 s, the rest was mise's tool check; year pins still install when missing.
- HTTP with `urllib`, the repo URL as User-Agent (AoC automation rules); one request per page, never in loops.
- Tests: `uv run --script bin/test_aoc.py` (pytest, in its own script header): targets, `.ans` parsing and recording, setup, rejected answers, AoC's replies, unlock times, the current part, answer matching, piped output.
- nvim (`.nvim.lua`): Ctrl-Enter `aoc run %`, Ctrl-Shift-Enter `aoc run % input`; the submit question appears in the terminal pane.

Rejected: bash 5 via mise (no data structures, no tests, weak date handling; bash 3.2 was only chosen for macOS `/bin/bash`); Go or Rust (a build step, more code for HTTP and HTML); nushell (pre-1.0, breaks scripts between releases); the standard library alone (rich covers the live zone's edge cases, cyclopts gives completion, uv makes both free to install); typer (since 0.29 it pulls in pydantic with compiled code; its completion script only via an option or a private function); fire (guesses types from values, weak help); a worktree for the redesign (git-crypt 0.8.0 cannot decrypt in a worktree unless its key is linked in by hand); an `aoc:` mise task namespace (a shell alias cannot turn `aoc get` into `aoc:get`); `task.disable_paths` with a `default` task (works, but unneeded once `aoc` is not `mise run`); icons only on screen and words when piped (output must not change when piped); debug output in a separate area from the results; a report style for targets of a year or more, folding parts that pass (a mode you would have to know about); running solutions in parallel.

Verified in scratch dirs (mise 2026.10.3, fish): root task overridden by year `mise.toml`; `dir = "{{cwd}}"` runs in the `-C` dir with year pins applied; env parameters reach the solution through `mise run` and fish's `key=value cmd` prefix; `claude -p --json-schema` extraction (8 s, $0.03).

## Extraction

- Prompt: the page goes first in `<puzzle>` tags, then the task, the definitions above, five contrasting cases and the steps (copy the question, list the parameters, quote each stated answer, check each run). The JSON schema orders the fields the way the model should reason: question, parameters, then per run quote before answer. Built from Anthropic's prompting guide: long document first, explain why instead of listing rules, quotes before answers, 3-5 diverse examples, positive definitions, a final check.
- Result: Claude returns the part's question, its parameters with their real values, and one run per stated answer (quote, block or inline example, parameter values, answer), so a series like 2024/11 ("after 1 blink", "after 6", "after 25") yields one line per step. The code drops parameters that do not vary, copies the blocks verbatim (tags stripped, entities unescaped) to free names, skips inputs already present by content, writes the `input` line with the parameters and appends the runs.
- Call: `claude -p --model opus --effort xhigh --tools "" --setting-sources "" --strict-mcp-config --system-prompt ...` in a neutral cwd. Without the system prompt, setting sources, MCP and cwd isolation, every call also got the user's CLAUDE.md, memory, hooks and MCP instructions.
- History: Haiku (first full run) took part 2 drawings of an example (2021/15 tiled, 2023/12 unfolded, 2024/15 widened), display-wrapped lines (2021/08, 2021/20) and the account's own answer (2022/10b). Sonnet with a rule-list prompt drifted on names and answered a different question on 2024/20 in every run. With the current prompt on all 94 days (2026-10-08, every extracted line checked by running the repo's solutions): Sonnet $2.49, 4 errors (wrapped blocks in 2021/08, a stack drawing without moves as 2022/05b's input, 2024/18's grid size as a parameter); Opus $4.69, no errors, more single-line examples, and it drops every display-wrapped block (2021/08, 2021/20, 2025/02 keep hand-unwrapped examples). Both found the `steps` parameter of 2021/11a that the old data missed. Wrong lines surface as failing examples in `run`; fix them by hand.
- AoC HTML quirks handled in code: `<` and `>` unescaped inside code blocks (2023/19), a block closed as `</pre></code>` (2022/03).

## Toolchain versions

Old solutions must keep running. A language is pinned only where new versions break old code, in the file its own tooling reads; everything else runs on the newest toolchain, and `aoc run . input` catches breakage.

- Python: `YEAR/.python-version` (minor version) and `uv.lock`. uv installs the interpreter itself, whatever mise provides. Minor versions remove things.
- Go: the `go` line in `go.mod`, run on the newest Go. Go promises compatibility, the `go` line keeps old behaviour (GODEBUG defaults), and `GOTOOLCHAIN=auto` fetches a newer Go if a module requires one.
- Rust: edition and `Cargo.lock`, run on the newest stable (2026-12-02: 2021 and 2022 give the same results on 1.100.1 as on 1.98.1). If a year breaks, pin it in `YEAR/mise.toml` (`rust = "1.98"`), not in `rust-toolchain.toml`: mise sets `RUSTUP_TOOLCHAIN`, which overrides that file.
- Zig: exact version in `YEAR/mise.toml` (2024: `0.17`); it breaks code with nearly every release and has no version file of its own. Lua: `5.4`, same file.
- Root `mise.toml`: `latest` for every tool, the default for a new year. No Python there and no root `.python-version`: uv provides Python per year, and a root pin would also apply to `bin/aoc` and to `requires-python` of new years. No `mise.lock` (removed 2026-12-02): it pinned only patch levels, froze `latest` at the day it was written, and printed a `lock rust@…` line on every run, because core:rust records no download URL and the entry never completes.
- `scaffold` writes the year's project when a language's first solution in it is created, with the language's own tools: Python `uv init --bare` and `uv python pin` with the current minor (`mise latest python`); Go `go mod init` (the `go` line is the current Go) with `lj/utils` replaced by `../utils`; Rust a `Cargo.toml` with edition 2024, `../utils/lib.rs` as its library and `itertools`. Zig and Lua have no template, so their pins are written by hand.
- Pins decay too: an old toolchain stops working on a newer OS (Zig 0.13 no longer links on current macOS). Then port the solution instead of keeping the toolchain alive, and move the pin (2024/01 went from 0.13 to 0.17 on 2026-12-02).
- Cached builds in `target/` hide a broken toolchain or linker (2026-12-02: an unaccepted Xcode license broke every fresh Rust build while `aoc check` passed). `cargo clean` before a full check when it matters.

## Build

Built in one go on branch `cli` (2026-12-06): the tool, then one commit switching `aoc` over (alias and `mise-tasks/` removed, `bin/` on PATH).

- `aoc run . input` gives the same verdict as the old `aoc check` for all 210 solutions (208 pass, 2 unknown), in 2m00s.
- Checked in a terminal emulator (pyte over a pseudo-terminal): the live zone mid-run, kept output, the submit question, Ctrl-C (no process left).
- Checked on real days: `get` and `extract` on a solved day (up to date, no request), before an unlock (`not yet`, nothing created); `scaffold` for py, go, rs and a language without a template, in throwaway years.
- The first version kept the output of every named input on `✓`; `aoc run . input` printed 61,000 lines. Now only a command's only run keeps it.
- After the review (2026-12-06): SIGHUP, SIGTERM and Ctrl-C mid-run leave no process behind (uv forwards each signal to `aoc` again, so it acts on the first and ignores the rest); `unlock` in a throwaway git-crypt clone with a right, a wrong and a malformed key; `aoc run . input` with stdin piped gives the same 210 verdicts.
- Not yet checked against AoC: a submit. The first real one is the next unsolved part.

The first redesign (2026-10-07 to 2026-12-02) replaced the `aoc` script with mise tasks, moved expected answers from `solution*.txt` into `.ans` files, backfilled accepted answers and extracted every day's examples; see this file's git history.

## Open

- The first line of an input as a short preview in run lines, with a maximum length; left out of the agreed output for now.

## TODO

- Deferred, not part of this work: purge inputs and `puzzle.md` from public history (`git filter-repo`), then keep them private. Until then tracked files stay as they are.
- Later, if missed: `watch` (`mise watch` + watchexec), `bench` (hyperfine).

## Archive state

2026-12-02, after backfill and the Opus extraction, every solution has its accepted answer. `aoc check`: 198 of 200 pass, 2 unchecked (the ASCII-art answers), none fail. Examples (counted 2026-10-08): 299 pass, 3 unchecked, 11 parts without examples; the 6 that failed then pass now. Fixed on the way: 2024/04 (read stdin twice), 2025/03b (left at the part a value), parameters read from env instead of hardcoded (2021/11a, 2022/15a, 2023/11b, 2024/18a, 2025/08a), grid sizes derived from the input (2024/14a, 2024/18), answers printed in a way checks cannot read (2021/08b, 2021/09a, 2021/17b, 2023/17, 2024/11b), 2024/10a crashing on the `.` tiles of the puzzle's small examples. On 2026-12-02 the former known failures: 2021/18b (computed part a's answer), 2025/06b (dropped the last problem), 2021/03 Rust (assumed 12 bits), 2024/01 Zig (ported from 0.13, which no longer links on current macOS, to 0.17), 2022/10b (`todo!()` after drawing the letters).

2026-12-06, with this December's days: `aoc run . input` 208 pass, 2 unknown, none fail, the same verdicts as the old `aoc check`.

Unchecked (`?`): ASCII-art answers (2021/13b, 2022/10b; the letters are kept as a comment), and examples that solutions written for the real input cannot solve (2024/17b, 2024/23b, 2025/12a; the stated answer is kept as a comment).
