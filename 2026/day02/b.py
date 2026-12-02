from collections import Counter
from utils import dbg, input


def main():
    program = input.lines()[0]
    counts = Counter(program)

    waypoints = "roygbv"

    total = 0

    cur = last = 0

    while counts.total() > 0:
        while counts[waypoints[cur]] == 0:
            cur -= 1  # walk backwards to get longest distance
        while counts[waypoints[cur]] > 0:
            total += len(waypoints) + (cur - last)
            counts[waypoints[cur]] -= 1
            last = cur

    print(total)  # the answer goes to stdout


if __name__ == "__main__":
    main()
