# [🎅 Advent of Code 💻](http://adventofcode.com)

## Quick start

```bash
aoc              # where you are: progress, and what get and run would pick
aoc get          # input, puzzle and examples of the current part
aoc scaffold     # its solution file (part b copies a)
aoc run          # run the solution edited last against its examples
aoc run input    # run it on your input; Enter submits, then the next part is set up
aoc run . input  # rerun everything below here against the accepted answers
```

`aoc` is `bin/aoc`, put on PATH inside the repo by mise; uv installs its dependencies on first use. Tab completion (commands, targets, input names): `aoc --install-completion`. Put your session cookie in `mise.local.toml` (gitignored):

```toml
[env]
AOC_COOKIE = "..."
```

Inputs, examples and puzzle text are encrypted with [git-crypt](https://github.com/AGWA/git-crypt), as AoC asks not to publish them. In a fresh clone, run `aoc unlock` once and paste the key from the password manager (export it with `git-crypt export-key - | base64`).

## Solutions

A solution is a program: input on stdin, answer on stdout, anything else on stderr (Python: `dbg()` from `utils`). Parts a and b are separate files, `YEAR/dayDD/{a,b}.{py,go,rs,zig,lua}`.

Some puzzles need a parameter besides the input that differs between examples and the real input (2024/11: 6 blinks in an example, 25 for real). Every run passes it as an env var, the real input too:

```python
blinks = int(os.environ["blinks"])
```

## Day folder

```
2024/day12/
  puzzle.html   puzzle text
  input.txt     your input
  example.txt   examples; any *.txt is an input
  a.ans         expected answers for a.*: input name, parameters, answer
  b.ans
  a.py  b.py
```

```
# a.ans
input     blinks=25  <accepted answer>
example   blinks=1   7
example2  blinks=6   22
example2  blinks=25  55312
```

`aoc extract` fills the example lines and the `input` line's parameters (via `claude`); `aoc submit` and `aoc fetch` add the accepted answer once the part is solved, and `submit` keeps rejected answers as `# wrong 1200 too high`. `?` as answer means run without comparing.

## Commands

Workflows decide what to do and show every step they take as a line; each step is a command of its own.

| Command | Does |
|---|---|
| `aoc` | progress of the year, what `get` and `run` would pick and why |
| `aoc get [target]` | `fetch` and `extract`; without a target, a part solved in the browser moves on to the next |
| `aoc run [target] [input]` | run every solution the target matches against its examples, one input (`input`, `example2`) or stdin; an unsolved input offers to submit, a correct answer gets and scaffolds the next part |
| `aoc fetch [target]` | input, puzzle text and accepted answers of a day |
| `aoc extract [target]` | example inputs, parameters and answers from the puzzle text |
| `aoc scaffold [target]` | a solution from `template.*` (part b copies a); the first in a year and language also sets up the year's project |
| `aoc submit [target] <answer>` | send an answer, record the verdict |
| `aoc unlock` | decrypt the puzzle data in a fresh clone |

A target is `[YEAR/][DAY][PART][.LANG]`, a year, `.` or a path: `12a`, `2022/5`, `3.rs`, `2024/`, `2024/day12/a.py`. `run` takes every solution a target matches, without one the solution edited last; the other commands take one part, without a target the current one. A default is printed with its reason (`edited last`, `5a solved`).

Every line is an action: `✓` correct, `✗` wrong, `!` broke, `?` no answer to compare, `·` a step. A solution's own output shows above its line while it runs, and stays when the run is not `✓`.

Parameters for your own input go in front: `blinks=25 aoc run 11a < custom.txt`.

Design and rationale: [docs/design.md](docs/design.md).
