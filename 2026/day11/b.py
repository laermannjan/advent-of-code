from collections.abc import Callable, Iterable, Iterator
from itertools import accumulate, pairwise
from typing import NamedTuple, Self

from utils import input

ITEM_NUMBER = 2026
INF = 10**100  # must be an int, since inf - 1 == inf

type Range = tuple[int, int]  # [lo, hi)


class Instruction(NamedTuple):
    func: Callable[[int], int]  # acc + X or X - acc
    affected: Range

    @classmethod
    def parse(cls, line: str) -> Self:
        func_text, _, condition_text = line.partition(" if ")
        match func_text.split():
            case ["acc", "=", "acc", "+", x]:
                func = lambda acc: acc + int(x)
            case ["acc", "=", x, "-", "acc"]:
                func = lambda acc: int(x) - acc
        match condition_text.split():
            case ["acc", "<", y]:
                affected = (-INF, int(y))
            case ["acc", ">", y]:
                affected = (int(y) + 1, INF)
            case _:
                affected = (-INF, INF)
        return cls(func, affected)

    def apply(self, accs: Range) -> Iterator[Range]:
        # affected cuts accs into intervals that are either fully affected or not at all
        # func is monotonic, so mapping both ends of an interval is enough
        lo, hi = accs
        bounds = [lo, *(bound for bound in self.affected if lo < bound < hi), hi]
        for lo, hi in pairwise(bounds):
            first, last = sorted((self.map(lo), self.map(hi - 1)))
            yield (first, last + 1)

    def map(self, acc: int) -> int:
        lo, hi = self.affected
        return self.func(acc) if lo <= acc < hi else acc


def merge(ranges: Iterable[tuple[Range, int]]) -> dict[Range, int]:
    # make overlapping ranges disjoint, adding up their origins_each
    changes = sorted(
        change
        for (lo, hi), origins_each in ranges
        for change in ((lo, origins_each), (hi, -origins_each))
    )
    bounds = [bound for bound, _ in changes]
    running_total = accumulate(delta for _, delta in changes)
    return {
        (lo, hi): origins_each
        for (lo, hi), origins_each in zip(pairwise(bounds), running_total)
        if lo < hi and origins_each
    }


def main():
    ranges = {(-INF, INF): 1}
    # after the instructions so far, each acc in a range is reached by origins_each location IDs
    for instruction in map(Instruction.parse, input.lines()):
        ranges = merge(
            (new_accs, origins_each)
            for accs, origins_each in ranges.items()
            for new_accs in instruction.apply(accs)
        )

    answer = sum(
        origins_each
        for (lo, hi), origins_each in ranges.items()
        if lo <= ITEM_NUMBER < hi
    )
    print(answer)  # the answer goes to stdout


if __name__ == "__main__":
    main()
