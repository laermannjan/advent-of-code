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

## Solutions

A solution is a program: input on stdin, answer on stdout, anything else on stderr (Python: `dbg()` from `utils`). Parts a and b are separate files, `YEAR/dayDD/{a,b}.{py,go,rs,zig,lua}`.

Examples that need a different setting than the real puzzle (grid size, steps) get it as an env var; read it with the real value as default:

```python
size = int(os.environ.get("size", 71))
```

## Day folder

```
2024/day12/
  puzzle.html   puzzle text (gitignored)
  input.txt     your input
  example.txt   examples; any *.txt is an input
  a.ans         expected answers for a.*: input name, settings, answer
  b.ans
  a.py  b.py
```

```
# b.ans
example   factor=10   1030
example   factor=100  8410
input     <accepted answer>
```

`aoc extract` fills the example lines (via `claude`), `aoc load` the `input` line once a part is solved. `?` as answer means run without comparing.

## Commands

| Command | Does |
|---|---|
| `aoc bs [target]` | `load`, `extract`, `new` for the next step |
| `aoc load [target]` | fetch input, puzzle and accepted answers |
| `aoc extract [target]` | write example inputs and answers from the puzzle |
| `aoc new [target]` | create a solution from `template.*` (part b copies a) |
| `aoc run [target] [input]` | run against all examples, one input (`input`, `example2`), or stdin |
| `aoc submit [target]` | run on the input, confirm, submit |
| `aoc check [target]` | compare solutions with accepted answers; never fetches |

A target is `[YEAR/][DAY][PART][.LANG]` or a file path: `12a`, `2022/5`, `3.rs`, `2024/day12/a.py`. Missing pieces come from the current directory, then the newest solution. Every command prints what it picked.

Settings for your own input go in front: `factor=100 aoc run 3b < custom.txt`.

Design and rationale: [docs/design.md](docs/design.md).
