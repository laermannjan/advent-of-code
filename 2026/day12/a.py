from __future__ import annotations

import os
from collections import deque
from collections.abc import Iterator
from dataclasses import dataclass
from heapq import heappop, heappush
from itertools import combinations, permutations
from typing import Self

from utils import dbg, input

WALL = "#"
FREE = "."

DIRECTIONS = UP, RIGHT, DOWN, LEFT = (-1, 0), (0, 1), (1, 0), (0, -1)

type Cell = tuple[int, int]
type Direction = tuple[int, int]
type Map = dict[Cell, str]


def opposite(direction: Direction) -> Direction:
    dr, dc = direction
    return -dr, -dc


def step(cell: Cell, direction: Direction) -> Cell:
    r, c = cell
    dr, dc = direction
    return r + dr, c + dc


def neighbors(cell: Cell) -> list[Cell]:
    return [step(cell, d) for d in DIRECTIONS]


class NoPath(Exception):
    pass


@dataclass
class Room:
    rid: str
    recursive: Map
    mundane: Map

    def __post_init__(self):
        self.shortest_paths: dict[tuple[Direction, Direction], int] = {}
        for entry, exit in combinations(DIRECTIONS, 2):
            try:
                s = self.shortest_path(entry, exit)
            except NoPath:
                continue
            self.shortest_paths[(entry, exit)] = self.shortest_paths[(exit, entry)] = s

    @property
    def rows(self):
        assert max(self.mundane) == max(self.recursive)
        return max(self.mundane)[0] + 1

    @property
    def cols(self):
        assert max(self.mundane) == max(self.recursive)
        return max(self.mundane)[1] + 1

    def _convert_to_cell(self, direction: Direction) -> Cell:
        mid_row = self.rows // 2
        mid_col = self.cols // 2

        r, c = direction

        return mid_row * r + mid_row, mid_col * c + mid_col

    def shortest_path(self, entry: Direction, exit: Direction) -> int:
        start = self._convert_to_cell(entry)
        goal = self._convert_to_cell(exit)

        if (
            self.mundane.get(start, WALL) == WALL
            or self.mundane.get(goal, WALL) == WALL
        ):
            raise NoPath("start or goal is a WALL")
        q = deque([(start, 1)])
        seen = set()
        while q:
            here, dist = q.popleft()
            if here in seen:
                continue
            if here == goal:
                return dist
            seen.add(here)
            q.extend(
                (n, dist + 1)
                for n in neighbors(here)
                if n not in seen and self.mundane.get(n, WALL) != WALL
            )

        raise NoPath("no path found")

    def _convert_to_range(self, direction: Direction) -> list[tuple[int, int]]:
        if direction == LEFT:
            return [(r, 0) for r in range(self.rows)]
        if direction == RIGHT:
            return [(r, self.cols - 1) for r in range(self.rows)]
        if direction == UP:
            return [(0, c) for c in range(self.cols)]
        if direction == DOWN:
            return [(self.rows - 1, c) for c in range(self.cols)]
        raise ValueError("invalid Direction")

    def fewest_steps(
        self,
        entry: Direction,
        exit: Direction,
        cost: dict[str, dict[tuple[Direction, Direction], int]],
    ) -> int:
        fewest = []
        for start in self._convert_to_range(entry):
            for goal in self._convert_to_range(exit):
                try:
                    s = self._fewest_steps((start, entry), (goal, exit), cost)
                except NoPath:
                    continue
                fewest.append(s)
        return min(fewest)

    def _fewest_steps(
        self,
        entry: tuple[Cell, Direction],
        exit: tuple[Cell, Direction],
        cost: dict[str, dict[tuple[Direction, Direction], int]],
    ) -> int:
        start, entry_direction = entry
        goal, exit_direction = exit

        dbg(f"{self.recursive[start]=} {self.recursive[goal]=}")

        pq = [(0, start, entry_direction, [0])]
        seen = set()
        while pq:
            total_path, here, came_from, trace = heappop(pq)
            room_id = self.recursive[here]
            if here in seen:
                continue
            if here == goal:
                dbg(f"walked {trace=}")
                if exit_path := cost[room_id].get((came_from, exit_direction), None):
                    return total_path - 1 + exit_path
                else:
                    raise NoPath

            seen.add(here)

            for d in DIRECTIONS:
                if (
                    d != came_from
                    and (neighbor := step(here, d)) not in seen
                    and neighbor in self.recursive
                    and (path_to_neighbor := cost[room_id].get((came_from, d), None))
                ):
                    heappush(
                        pq,
                        (
                            total_path + path_to_neighbor,
                            neighbor,
                            opposite(d),
                            trace + [path_to_neighbor],
                        ),
                    )
        raise NoPath


def shortest_path(
    map: Map,
    start: Cell,
    entry: Direction,
    goal: Cell,
    exit: Direction,
    cost: dict[str, dict[tuple[Direction, Direction], int | None]],
) -> int | None:
    pq = [(0, start, entry, [0])]
    seen = set()

    while pq:
        total_path, here, came_from, trace = heappop(pq)
        room_id = map[here]
        # dbg(f"{here=} {room_id=} {came_from=} {goal=} {len(pq)=}")
        if here in seen:
            continue
        if here == goal:
            # dbg(f"walked {trace=}")
            if exit_path := cost[room_id].get((came_from, exit), None):
                return total_path + exit_path  # - 1  # TODO: really -1 here ?
            else:
                return None

        seen.add(here)

        for d in DIRECTIONS:
            if (
                d != came_from
                and (neighbor := step(here, d)) not in seen
                and neighbor in map
                # and map[neighbor] != WALL
                and (path_to_neighbor := cost[room_id].get((came_from, d), None))
            ):
                heappush(
                    pq,
                    (
                        total_path + path_to_neighbor,
                        neighbor,
                        opposite(d),
                        trace + [path_to_neighbor],
                    ),
                )
    return None


@dataclass
class Workshop:
    rooms: dict[str, Room]

    def __post_init__(self):

        self.cost: dict[str, dict[tuple[Direction, Direction], int | None]] = {
            WALL: {(entry, exit): None for entry, exit in permutations(DIRECTIONS, 2)},
            FREE: {(entry, exit): 1 for entry, exit in permutations(DIRECTIONS, 2)},
        }

    @classmethod
    def from_room_sections(cls, sections: Iterator[list[str]]) -> Self:
        return cls(dict(map(cls._parse_room, sections)))

    @classmethod
    def _parse_room(cls, lines: list[str]) -> tuple[str, Room]:
        room_id = lines[0].split('"')[1]
        rooms = lines[2:]

        empty = rooms.index("")

        recursive = {
            (r, c): tile
            for r, row in enumerate(rooms[:empty])
            for c, tile in enumerate(row)
        }
        mundane = {
            (r, c): tile
            for r, row in enumerate(rooms[empty + 1 :])
            for c, tile in enumerate(row)
        }
        return room_id, Room(rid=room_id, recursive=recursive, mundane=mundane)

    @property
    def cols(self) -> int:
        return next(iter(self.rooms.values())).cols

    @property
    def rows(self) -> int:
        return next(iter(self.rooms.values())).rows

    # def fewest_steps(self, entry: Direction, exit: Direction, expansions: int = 0):
    #     self.rooms["T"].fewest_steps(entry, exit, self.cost)

    # def deploy(self, schema: dict[str, Room], recursives: int = 1):
    #     deployed = {key: schema[tile] for key, tile in self.recursive.items()}

    def recurse_cost(self, use_mundane=False):
        self.cost = {
            rid: {
                (entry, exit): self.shortest_path(
                    room.mundane if use_mundane else room.recursive,
                    entry,
                    exit,
                    self.cost,
                )
                for entry, exit in permutations(DIRECTIONS, 2)
            }
            for rid, room in self.rooms.items()
        }

    def _convert_to_range(self, direction: Direction) -> list[tuple[int, int]]:
        if direction == LEFT:
            return [(r, 0) for r in range(self.rows)]
        if direction == RIGHT:
            return [(r, self.cols - 1) for r in range(self.rows)]
        if direction == UP:
            return [(0, c) for c in range(self.cols)]
        if direction == DOWN:
            return [(self.rows - 1, c) for c in range(self.cols)]
        raise ValueError("invalid Direction")

    def shortest_path(
        self,
        map: Map,
        entry: Direction,
        exit: Direction,
        cost: dict[str, dict[tuple[Direction, Direction], int | None]],
    ) -> int | None:
        return min(
            (
                path
                for start in self._convert_to_range(entry)
                for goal in self._convert_to_range(exit)
                if (path := shortest_path(map, start, entry, goal, exit, cost))
                is not None
            ),
            default=None,
        )


def main():
    expansions = int(os.environ["expansions"])
    w = Workshop.from_room_sections(input.sections(gap=2))
    dbg(f"{w.cost=}")
    w.recurse_cost(use_mundane=True)

    for _ in range(expansions):
        w.recurse_cost()

    dbg(f"{w.cost=}")

    fewest_steps = w.shortest_path(w.rooms["T"].recursive, LEFT, RIGHT, w.cost)
    if fewest_steps:
        print(fewest_steps - 1)

    # dbg(f"{shortest_path(w.rooms[rid].mundane, (2, 0), LEFT, (2, 4), RIGHT, w.cost)}")
    # dbg(f"{w.shortest_path(w.rooms[rid].mundane, LEFT, RIGHT, w.cost)}")
    #
    # for rid, room in w.rooms.items():
    #     map = room.mundane
    #     dbg(f"{rid=} {w.shortest_path(map, LEFT, RIGHT, w.cost)=}")


if __name__ == "__main__":
    main()
