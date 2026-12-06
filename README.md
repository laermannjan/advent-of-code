# [🎅 Advent of Code 💻](http://adventofcode.com)

## Quick start

```bash
aoc bs           # set up the next step: input, puzzle, examples, solution file
aoc run          # check the newest solution against its examples
aoc run input    # run it on your input
aoc submit       # submit; the accepted answer is recorded
aoc bs           # part b: copies a, adds the new examples
aoc check 2024/  # rerun a year against its accepted answers
```

`aoc` is a mise shell alias for `mise run`. Put your session cookie in `mise.local.toml` (gitignored):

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

`aoc extract` fills the example lines and the `input` line's parameters (via `claude`), `aoc load` adds the accepted answer once the part is solved. `?` as answer means run without comparing.

## Commands

| Command | Does |
|---|---|
| `aoc bs [target]` | `load`, `extract`, `new` for the next step |
| `aoc load [target]` | fetch input, puzzle and accepted answers |
| `aoc extract [target]` | write example inputs and answers from the puzzle |
| `aoc new [target]` | create a solution from `template.*` (part b copies a); the first in a year and language also sets up the year's project |
| `aoc run [target] [input]` | run against all examples, one input (`input`, `example2`), or stdin |
| `aoc submit [target]` | run on the input, confirm, submit |
| `aoc check [target]` | compare solutions with accepted answers; never fetches |

A target is `[YEAR/][DAY][PART][.LANG]` or a file path: `12a`, `2022/5`, `3.rs`, `2024/day12/a.py`. Missing pieces come from the current directory, then the newest solution. Every command prints what it picked.

Parameters for your own input go in front: `blinks=25 aoc run 11a < custom.txt`.

Design and rationale: [docs/design.md](docs/design.md).
