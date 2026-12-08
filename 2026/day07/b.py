from __future__ import annotations

from fractions import Fraction

from utils import input

CONST = "const"  # key of the constant term; location names are upper case, so no clash


class Expr(dict[str, Fraction]):
    """A sum of names times factors, plus a constant: {"B": 1, "A": -1, CONST: -17} is B - A - 17."""

    def __add__(self, other: Expr) -> Expr:
        total = Expr(self)
        for name, factor in other.items():
            total[name] = total.get(name, 0) + factor
        return Expr({name: factor for name, factor in total.items() if factor})

    def __mul__(self, k: Fraction | int) -> Expr:
        return Expr({name: factor * k for name, factor in self.items()})

    __rmul__ = __mul__

    def __neg__(self) -> Expr:
        return -1 * self

    def __sub__(self, other: Expr) -> Expr:
        return self + -other

    def __truediv__(self, k: Fraction) -> Expr:
        return self * (1 / Fraction(k))

    def __repr__(self) -> str:
        terms = (f"{f:+}" if n == CONST else f"{f:+}*{n}" for n, f in self.items())
        return " ".join(terms) or "0"

    def unknowns(self) -> list[str]:
        return [name for name in self if name != CONST]

    def without(self, name: str) -> Expr:
        return Expr({n: f for n, f in self.items() if n != name})

    def substitute(self, name: str, value: Expr) -> Expr:
        """Replace name by value."""
        if name not in self:
            return self
        return self.without(name) + self[name] * value

    def solve_for(self, name: str) -> Expr:
        """Read self as `self == 0` and rearrange it to `name == result`."""
        return -self.without(name) / self[name]


def var(name: str) -> Expr:
    return Expr({name: Fraction(1)})


def num(value: int) -> Expr:
    return Expr({CONST: Fraction(value)})


type Equation = Expr  # an expression that must equal 0


def parse(line: str, axis: int) -> Equation:
    """One coordinate (0 = x, 1 = y) of one instruction."""
    match line.split():
        case [node, "is", "at", coords]:
            return var(node) - num(int(coords.split(",")[axis]))
        case [node, "is", delta, "from", ref]:
            return var(node) - var(ref) - num(int(delta.split(",")[axis]))
        case [node, "is", "between", a, "and", b]:
            return 2 * var(node) - var(a) - var(b)
    raise ValueError(line)


def solve(equations: list[Equation], target: str) -> Expr:
    solved: dict[str, Expr] = {}  # name -> its value, in names that are not solved yet
    for eq in equations:
        for name, value in solved.items():
            eq = eq.substitute(name, value)
        if not eq.unknowns():
            continue  # 0 == 0: the line adds nothing new
        name = eq.unknowns()[0]
        value = eq.solve_for(name)
        solved = {n: e.substitute(name, value) for n, e in solved.items()}
        solved[name] = value
        if target in solved and not solved[target].unknowns():
            return solved[target]
    raise ValueError(f"{target} is not pinned down: {solved.get(target)}")


def main():
    lines = input.lines()
    x, y = (solve([parse(line, axis) for line in lines], "X") for axis in (0, 1))
    print(f"{x.get(CONST, 0)},{y.get(CONST, 0)}")  # the answer goes to stdout


if __name__ == "__main__":
    main()
