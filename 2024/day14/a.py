import re
import sys

from utils import input

LINES = input.lines()
WIDTH = max(int(re.findall(r"-?\d+", line)[0]) for line in LINES) + 1
HEIGHT = max(int(re.findall(r"-?\d+", line)[1]) for line in LINES) + 1

WMID = WIDTH // 2
HMID = HEIGHT // 2


def main():
    seconds = 100
    q = [0, 0, 0, 0]
    for line in LINES:
        px, py, vx, vy = map(int, re.findall(r"\-?\d+", line))

        x = (px + seconds * vx) % WIDTH
        y = (py + seconds * vy) % HEIGHT

        if x < WMID and y < HMID:
            q[0] += 1
            print(x, y, "q0")
        elif x > WMID and y < HMID:
            q[1] += 1
            print(x, y, "q1")
        elif x < WMID and y > HMID:
            q[2] += 1
            print(x, y, "q2")
        elif x > WMID and y > HMID:
            q[3] += 1
            print(x, y, "q3")
        else:
            print(x, y, "on edge")

    print(f"{q}")
    safety = 1
    for v in q:
        safety *= v
    print(safety, file=sys.stderr)


if __name__ == "__main__":
    main()
