from typing import Literal
from utils import dbg, input
from dataclasses import dataclass


@dataclass
class Button:
    action: Literal["app", "mul", "div", "rep", "oct", "bksp"]
    a: int | None = None
    b: int | None = None

    def press(self, num: int):
        ans = self._press(num)
        if len(str(ans)) > 4:
            return num
        return ans

    def _press(self, num: int):
        if self.action == "app":
            if num == 0:
                return self.a
            return int(str(num) + str(self.a))
        if self.action == "mul":
            return int(num * self.a)  # ty: ignore[unsupported-operator]
        if self.action == "div":
            return int(num / self.a)  # ty: ignore[unsupported-operator]
        if self.action == "rep":
            return int(str(num).replace(str(self.a), str(self.b)))
        if self.action == "oct":
            return int(oct(num)[2:])
        if self.action == "bksp":
            new = str(num)[:-1]
            if new == "":
                return 0
            return int(new)


def parse_button(pattern: str) -> Button:
    if not pattern[0] + pattern[-1] == "[]":
        raise ValueError("`pattern` not surrounded by [..]")
    pattern = pattern[1:-1]
    if pattern.startswith("*"):
        return Button(action="mul", a=int(pattern[1:]))
    if pattern.startswith("/"):
        return Button(action="div", a=int(pattern[1:]))
    if pattern == "oct":
        return Button(action="oct")
    if pattern == "bksp":
        return Button(action="bksp")
    if "->" in pattern:
        return Button(action="rep", a=int(pattern[0]), b=int(pattern[-1]))
    else:
        return Button(action="app", a=int(pattern))


def main():
    buttons = [
        parse_button(button) for button in input.stdin().readline().strip().split(" ")
    ]

    nums = set()
    stack = [(0, b) for b in buttons]

    while stack:
        num, button = stack.pop()
        new = button.press(num)
        if new not in nums:
            nums.add(new)
            stack.extend([(new, b) for b in buttons])
    print(sum(nums))  # the answer goes to stdout


if __name__ == "__main__":
    main()
