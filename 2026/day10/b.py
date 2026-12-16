from collections import deque
from heapq import heappop, heappush

from utils import input

type Cell = tuple[int, int]
type Direction = tuple[int, int]

DIRECTIONS = UP, RIGHT, DOWN, LEFT = (-1, 0), (0, 1), (1, 0), (0, -1)

BLOCKED = "#"
SHELTER = "S"
ROBOT = "@"


def step(region: dict[Cell, str], cell: Cell, direction: Direction) -> Cell:
    r, c = cell
    dr, dc = direction
    rr, cc = r + dr, c + dc
    return (rr, cc) if region.get((rr, cc), BLOCKED) != BLOCKED else (r, c)


def distances_to_shelter(region: dict[Cell, str]) -> dict[Cell, int]:
    # basically precompute part a for every cell in the region
    shelters = [cell for cell, tile in region.items() if tile == SHELTER]
    distances = {s: 0 for s in shelters}
    todo = deque(shelters)
    while todo:
        cell = todo.popleft()
        for d in DIRECTIONS:
            neighbor = step(region, cell, d)
            if neighbor not in distances:
                distances[neighbor] = distances[cell] + 1
                todo.append(neighbor)
    return distances


def best_case(distances: dict[Cell, int], robots: tuple[Cell, ...]) -> int:
    # best case is that the route for the furthest robot also shelters every other robot
    return max(distances[robot] for robot in robots)


def fewest_instructions_to_shelter_robots(region: dict[Cell, str]) -> int:
    # pq is sorted by number of instructions already taken + minimum number of instructions still needed
    robots = tuple(cell for cell, tile in region.items() if tile == ROBOT)
    distances = distances_to_shelter(region)
    pq = [(best_case(distances, robots), 0, robots)]
    done = set()

    while pq:
        _, steps_taken, robots = heappop(pq)
        if robots in done:
            continue
        if all(region[robot] == SHELTER for robot in robots):
            return steps_taken
        done.add(robots)

        for d in DIRECTIONS:
            next_robots = tuple(step(region, robot, d) for robot in robots)
            if next_robots in done:
                continue
            best_total = steps_taken + 1 + best_case(distances, next_robots)
            heappush(pq, (best_total, steps_taken + 1, next_robots))

    raise RuntimeError("the robots can never all be sheltered")


def into_region(section: list[str]) -> dict[Cell, str]:
    return {(r, c): tile for r, row in enumerate(section) for c, tile in enumerate(row)}


def main():
    total = 1
    for section in input.sections():
        total *= fewest_instructions_to_shelter_robots(into_region(section))
    print(total)  # the answer goes to stdout


if __name__ == "__main__":
    main()
