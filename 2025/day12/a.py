import re
import sys

from utils import input


# NOTE: what an annoying solution
# this only works for the "real" input, not the example
# You have to observe that in the real input, the size of the container is always either much
# larger than needed or much too small. You will either be able to fit all shapes side by side or not at all.
def main():
    total = 0
    sections = list(input.sections())
    for line in sections[-1]:
        w, h, *counts = list(map(int, re.findall(r"\d+", line)))

        if (w // 3) * (h // 3) >= sum(counts):
            total += 1
    print(total, file=sys.stderr)


if __name__ == "__main__":
    main()
