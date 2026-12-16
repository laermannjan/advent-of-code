import sys
from collections.abc import Iterator
from itertools import groupby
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
    section = []
    for is_empty, group in groupby(lines(), lambda line: line == ""):
        group = list(group)
        if not is_empty or len(group) < gap:
            section += group
        else:
            yield section
            section = []
    yield section
