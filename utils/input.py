import sys
from collections.abc import Iterator
from typing import TextIO


def stdin() -> TextIO:
    if sys.stdin.isatty():
        raise RuntimeError("no stdin")
    return sys.stdin


def lines() -> list[str]:
    return stdin().read().splitlines()


def coords() -> Iterator[tuple[tuple[int, int], str]]:
    for r, row in enumerate(lines()):
        for c, ele in enumerate(row):
            yield (r, c), ele


def sections(gap: int = 1) -> Iterator[list[str]]:
    empty_lines = 0
    section = []
    for line in lines():
        if line == "":
            empty_lines += 1
            if empty_lines == gap:
                yield section
                empty_lines = 0
                section = []
        else:
            section.extend("" for _ in range(empty_lines))
            empty_lines = 0
            section.append(line)
    yield section
