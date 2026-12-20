# 🎅 Advent of Code 💻

My [Advent of Code](https://adventofcode.com) solutions, with a convenient `aoc` CLI.

One file, such as `2026/day07/a.py`, solves one part of a puzzle. It is expected to read the input from `stdin` and additional parameters that differ between inputs, like `blinks` below, from environment variables. It should print the answer to `stdout` and debug output to `stderr`.

## Usage

Commands take arguments that you can omit individually, all together, or specify loosely, and the command will work out what you want.

```bash
aoc scaffold                # copy a template for part a, or part a's solution for part b
aoc run                     # file edited last, against its examples; downloads what is missing
aoc run input               # same, against the real input; offers to submit the answer
aoc run 7                   # all solutions for day 7 of this year
aoc run 7b.rs               # one part in one language
aoc run 2021 input          # all of 2021, against the real input
aoc run 2023/day07/a.go     # a path
aoc run 7 some/input.txt    # any input file
blinks=42 aoc run 2024/11   # your own parameter instead of the recorded one
```

`run` checks each answer against the `.ans` file next to the solution. `aoc` fills it in, and you can add your own:

```
# 2024/day11/a.ans
input     blinks=25  <accepted answer>
example   blinks=1   7
example2  blinks=6   22
```

## Getting started

On macOS, Linux or WSL, with [mise](https://mise.jdx.dev/getting-started.html) activated, clone the repo and run:

```bash
mise exec -- aoc setup
```

This installs everything the solutions need and walks you through setting up puzzle downloads, automatic extraction of examples and their parameters, and answer submission. Rerun it when your session cookie expires.

For more, see `aoc --help` or ask your agent.
