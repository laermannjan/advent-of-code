from collections import deque

from utils import dbg, input

type Cell = tuple[int, int]
type Direction = tuple[int, int]

DIRECTIONS = UP, RIGHT, DOWN, LEFT = (-1, 0), (0, 1), (1, 0), (0, -1)


def opposite(direction: Direction) -> Direction:
    dr, dc = direction
    return -dr, -dc


def step(cell: Cell, direction: Direction) -> Cell:
    r, c = cell
    dr, dc = direction
    return r + dr, c + dc


def neighbors(cell: Cell) -> list[Cell]:
    return [step(cell, d) for d in DIRECTIONS]


def shortest_path(
    region: dict[tuple[int, int], str], start: tuple[int, int], goal: tuple[int, int]
) -> int:
    q = deque([(start, 0)])
    seen = set()
    while q:
        # dbg(f"{len(q)=} {len(seen)=}")
        here, dist = q.popleft()
        if here in seen:
            continue
        if here == goal:
            return dist
        seen.add(here)
        q.extend(
            (n, dist + 1)
            for n in neighbors(here)
            if n not in seen and region.get(n, "#") not in "@#"
        )

    return 0


def coords(section: list[str]) -> dict[tuple[int, int], str]:
    return {(r, c): tile for r, row in enumerate(section) for c, tile in enumerate(row)}


def main():
    sections = input.sections()
    total = 1
    for section in sections:
        region = coords(section)
        robots = {pos for pos, val in region.items() if val == "@"}
        shelters = {pos for pos, val in region.items() if val == "S"}

        region_total = 0

        for robot in robots:
            # NOTE: there is always only 1 shelter reachable per robot
            # dbg(
            #     f"{robot=} {len([dist for shelter in shelters if (dist := shortest_path(region, robot, shelter)) >= 0])}"
            # )
            for shelter in shelters:
                dist = shortest_path(region, robot, shelter)
                if dist > 0:
                    region_total += dist
                    break
        total *= region_total

    print(total)  # the answer goes to stdout


if __name__ == "__main__":
    main()
