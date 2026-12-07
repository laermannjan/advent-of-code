import os
import sys
from collections import deque
from collections.abc import Iterable
from functools import cache
from math import sqrt

from utils import dbg, input

Grid = dict[str, set[str]]
Label = str
Coord = tuple[int, int]


def steps(g: Grid, start: Label, goal: Label) -> int:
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
    raise RuntimeError(f"no path between {start} and {goal}")


def distance(a: Coord, b: Coord) -> int:
    (x1, y1), (x2, y2) = a, b
    return abs(x1 - x2) + abs(y1 - y2)


def get_candidates(coord: Coord, dist: int) -> set[Coord]:
    """Returns all coords that have a manhattan distance of `dist` to `coord`"""
    x, y = coord
    return {
        (x + dx, y + dy)
        for dx in range(-dist, dist + 1)
        for dy in range(-dist, dist + 1)
        if abs(dx) + abs(dy) == dist
    }


def find_corners(g: Grid) -> list[Label]:
    return [node for node in g if len(g[node]) == 2]


def find_center(g: Grid) -> Label:
    corners = find_corners(g)
    seen = set()
    stack = [c for c in g]
    while stack:
        node = stack.pop()
        if node in seen:
            continue
        seen.add(node)

        if len(g[node]) != 4:
            continue

        dists = {steps(g, node, corner) for corner in corners}

        if max(dists) - min(dists) == 0:
            return node

        # more than 1 diagnoal step away from center
        elif max(dists) - min(dists) > 4:
            seen |= g[node]

        # center must be in neighbors (if dense)
        else:
            stack.extend(g[node])


def main():
    goal: Label = os.environ["target_light"]
    lights: dict[Label, Coord] = {  # ty: ignore[invalid-assignment]
        l: tuple(map(int, os.environ[f"light_{l}_position"].split(","))) for l in "123"
    }

    G: Grid = {}
    for line in input.lines():
        origin, connection = line.split("-")
        connection = connection.split(",")
        if origin not in G:
            G[origin] = set()
        for c in connection:
            if c not in G:
                G[c] = set()
            G[origin].add(c)
            G[c].add(origin)

    center = find_center(G)
    # center = "1282"
    size = int(sqrt(len(G)))
    corners = find_corners(G)

    # each candidates distance to a given light is the same as the steps between center label and light label
    # only coords that satisfy this condition for all lights survive
    center_candidates = set.intersection(
        *(get_candidates(lights[l], steps(G, l, center)) for l in "123")
    )

    dbg(f"{center_candidates=}")

    # move center coords to the corners (we know the gird is square and its size)
    # again, each coord's distance to a light is the same as the number of steps between light label and one of the corner labels survives
    # and only those that satify this condition for all lights survive
    corner_candidates = {
        (dx, dy): set.intersection(
            *(
                {
                    candidate
                    for cx, cy in center_candidates
                    for corner in corners
                    if distance(
                        light,
                        (
                            candidate := (
                                cx + dx * (size - 1) // 2,
                                cy + dy * (size - 1) // 2,
                            )
                        ),
                    )
                    == steps(G, l, corner)
                }
                for l, light in lights.items()
            )
        )
        for dx, dy in [(1, 1), (-1, -1), (-1, 1), (1, -1)]
    }

    for k, v in corner_candidates.items():
        dbg(f"{k}: {v}")

    # some corners MUST have only a single candidate, those are known
    # if another corner's candidate can be moved to a known corner candidate (again, we know the size of the square grid, thus delta = size-1)
    # we know this to also be the corner's coordinate
    known_corners = {
        direction: {
            (x, y)
            for x, y in candidates
            for dx, dy in [
                (1, 0),
                (-1, 0),
                (0, 1),
                (0, -1),
                (-1, -1),
                (-1, 1),
                (1, 1),
                (1, -1),
            ]
            if (x + dx * (size - 1), y + dy * (size - 1))
            in set.union(*(v for v in corner_candidates.values() if len(v) == 1))
        }
        for direction, candidates in corner_candidates.items()
    }
    corner_coords = set.union(*known_corners.values())

    (xmax, ymax), (xmin, ymin) = max(corner_coords), min(corner_coords)
    center_coord = (xmax + xmin) // 2, (ymax + ymin) // 2

    dbg(f"{center_coord=}")

    goal_candidates = set.intersection(
        *(get_candidates(lights[l], steps(G, l, goal)) for l in "123")
    )

    # same again, the goal candidate that has the same distance to each corner's distance as the goal label has steps towards the corner's label must be the solution
    goal_coords = {
        candidate
        for candidate in goal_candidates
        if {distance(candidate, c) for c in corner_coords}
        == {steps(G, goal, c) for c in corners}
    }

    if not len(goal_coords) == 1:
        raise RuntimeError("should be exactly one coordinate pair")
    ((X, Y),) = goal_coords  # get single element from set and unpack

    print(f"{X},{Y}")


if __name__ == "__main__":
    main()
