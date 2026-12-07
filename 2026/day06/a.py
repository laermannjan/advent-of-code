from collections import deque
from collections.abc import Iterable

from utils import input


def dist(g: dict, start: str, goal: str) -> int:
    q = deque([(start, 0)])
    seen = set()
    while q:
        node, d = q.popleft()
        if node == goal:
            return d
        if node in seen:
            continue
        seen.add(node)
        for n in g[node]:
            q.append((n, d + 1))
    return -1


def main():
    g: dict[str, set[str]] = {}
    for line in input.lines():
        origin, connection = line.split("-")
        connection = connection.split(",")
        if origin not in g:
            g[origin] = set()
        for c in connection:
            if c not in g:
                g[c] = set()
            g[origin].add(c)
            g[c].add(origin)

    corners = [node for node in g if len(g[node]) == 2]
    for node in g:  # ruff: ignore
        if len(g[node]) != 4:
            continue
        if len({dist(g, node, corner) for corner in corners}) == 1:
            print(node)


if __name__ == "__main__":
    main()
