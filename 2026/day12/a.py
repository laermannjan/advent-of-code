import os
from heapq import heappop, heappush
from itertools import permutations

from utils import dbg, input

WALL = "#"
FREE = "."

DIRECTIONS = UP, RIGHT, DOWN, LEFT = (-1, 0), (0, 1), (1, 0), (0, -1)

type Cell = tuple[int, int]
type Direction = tuple[int, int]
type Diagram = dict[Cell, str]  # the tile in each cell: wall or floor, or a room name

# Fewest steps through each tile, from the side you came from to the side you go to,
# counting the step onto it.
type Steps = dict[str, dict[tuple[Direction, Direction], int]]

BLOCKED = 10**100  # steps through a wall: more than any real path takes

TILE_STEPS: Steps = {
    FREE: {sides: 1 for sides in permutations(DIRECTIONS, 2)},
    WALL: {sides: BLOCKED for sides in permutations(DIRECTIONS, 2)},
}


def opposite(direction: Direction) -> Direction:
    dr, dc = direction
    return -dr, -dc


def step(cell: Cell, direction: Direction) -> Cell:
    r, c = cell
    dr, dc = direction
    return r + dr, c + dc


def fewest_steps(
    diagram: Diagram, entry: Direction, exit: Direction, steps: Steps
) -> int:
    """Walk tile by tile from a diagram's entry side out through its exit side."""
    # start on every cell of the entry side
    pq = [(0, cell, entry) for cell in diagram if step(cell, entry) not in diagram]
    seen = set()

    while pq:
        steps_so_far, here, came_from = heappop(pq)
        if here not in diagram:  # stepped out through the exit side
            return steps_so_far
        if (here, came_from) in seen:
            continue
        seen.add((here, came_from))

        tile = diagram[here]
        for going_to in DIRECTIONS:
            neighbor = step(here, going_to)
            if going_to != came_from and (neighbor in diagram or going_to == exit):
                tile_steps = steps[tile][came_from, going_to]
                heappush(pq, (steps_so_far + tile_steps, neighbor, opposite(going_to)))
    return BLOCKED


def parse_diagram(lines: list[str]) -> Diagram:
    return {(r, c): tile for r, row in enumerate(lines) for c, tile in enumerate(row)}


def parse_rooms() -> tuple[dict[str, Diagram], dict[str, Diagram]]:
    """Each room's recursive and mundane diagram, by room name."""
    recursive, mundane = {}, {}
    for header, _, *diagrams in input.sections(gap=2):
        name = header.split('"')[1]
        blank = diagrams.index("")
        recursive[name] = parse_diagram(diagrams[:blank])
        mundane[name] = parse_diagram(diagrams[blank + 1 :])
    return recursive, mundane


def main():
    expansions = int(os.environ["expansions"])
    recursive, mundane = parse_rooms()

    # Work bottom-up: each level's rooms are the tiles of the level above.
    steps = TILE_STEPS
    for diagrams in [mundane] + [recursive] * expansions:
        steps = {
            room: {
                (entry, exit): fewest_steps(diagram, entry, exit, steps)
                for entry, exit in permutations(DIRECTIONS, 2)
            }
            for room, diagram in diagrams.items()
        }

    # you start on a tile in the leftmost column: the step onto it isn't taken
    dbg(fewest_steps(recursive["T"], LEFT, RIGHT, steps) - 1)


if __name__ == "__main__":
    main()
