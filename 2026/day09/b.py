from collections.abc import Iterable
from typing import NamedTuple

from utils import dbg, input

type Cell = tuple[int, int]
type Direction = tuple[int, int]
type Trace = str
type Tile = str  # a trace, UNKNOWN or BLOCKED
type Board = dict[Cell, Tile]

DIRECTIONS = UP, RIGHT, DOWN, LEFT = (-1, 0), (0, 1), (1, 0), (0, -1)

UNKNOWN = "."
BLOCKED = "#"

CONNECTIONS = {
    "|": frozenset({UP, DOWN}),
    "-": frozenset({LEFT, RIGHT}),
    "L": frozenset({UP, RIGHT}),
    "J": frozenset({UP, LEFT}),
    "7": frozenset({LEFT, DOWN}),
    "F": frozenset({DOWN, RIGHT}),
}
BASE_PRINT_TIME = {"|": 2, "-": 3, "F": 5, "7": 7, "L": 11, "J": 13}


def opposite(direction: Direction) -> Direction:
    dr, dc = direction
    return -dr, -dc


def step(cell: Cell, direction: Direction) -> Cell:
    r, c = cell
    dr, dc = direction
    return r + dr, c + dc


def neighbors(cell: Cell) -> list[Cell]:
    return [step(cell, d) for d in DIRECTIONS]


def connects(tile: Tile, direction: Direction) -> bool:
    return direction in CONNECTIONS.get(tile, ())


def follow_traces(board: Board, start: Cell) -> tuple[int, bool]:
    """Length of the path from start, and whether it is a loop."""
    going_to, _ = CONNECTIONS[board[start]]  # either way round works
    length, cell = 1, start
    while True:
        cell = step(cell, going_to)
        came_from = opposite(going_to)
        tile = board.get(cell, BLOCKED)
        if not connects(tile, came_from):
            return length, False
        if cell == start:
            return length, True
        length += 1
        [going_to] = CONNECTIONS[tile] - {came_from}


def count_unblocked(board: Board) -> int:
    return sum(tile != BLOCKED for tile in board.values())


def possible_traces(board: Board, cell: Cell) -> set[Trace]:
    """All traces that no known neighbor rules out."""
    known_neighbors = {
        d: tile
        for d in DIRECTIONS
        if (tile := board.get(step(cell, d), BLOCKED)) != UNKNOWN
    }

    # trace must not contradict a neighboring trace
    # `cell` must connect to each known neighbor, and they must connect back
    # any trace is valid for an unknown neighbor trace
    return {
        trace
        for trace in CONNECTIONS
        if all(
            connects(trace, d) == connects(tile, opposite(d))
            for d, tile in known_neighbors.items()
        )
    }


class NotRestorable(Exception):
    pass


def infer_traces(board: Board, cells: Iterable[Cell]) -> None:
    """Starting from cells, fill in wherever only one trace is possible, in place."""
    todo = list(cells)
    while todo:
        cell = todo.pop()
        if board.get(cell) != UNKNOWN:
            continue
        traces = possible_traces(board, cell)
        if not traces:
            raise NotRestorable(cell)
        if len(traces) == 1:
            board[cell] = traces.pop()
            # a loop has to cover every unblocked cell
            length, is_loop = follow_traces(board, cell)
            if is_loop and length < count_unblocked(board):
                raise NotRestorable(cell)
            todo.extend(neighbors(cell))


def restore(board: Board) -> Board:
    board = board.copy()
    infer_traces(board, board.keys())
    pending = [board]

    while pending:
        board = pending.pop()
        unknown = [cell for cell, tile in board.items() if tile == UNKNOWN]
        dbg(f"{len(unknown)=} {len(pending)=}")
        if not unknown:
            return board

        # the cells above and left of the first unknown one are known, so only two
        # traces are possible
        cell = min(unknown)
        for trace in possible_traces(board, cell):
            guess = board | {cell: trace}
            try:
                infer_traces(guess, neighbors(cell))
            except NotRestorable:
                continue
            pending.append(guess)

    raise NotRestorable


def total_print_time(board: Board) -> int:
    return sum(
        BASE_PRINT_TIME[tile] * (1 + r + 1000 * c)
        for (r, c), tile in board.items()
        if tile != BLOCKED
    )


def main():
    board = dict(input.coords())

    restored = restore(board)

    # sanity check: input traces unchanged, and one loop through every unblocked cell
    for cell, tile in board.items():
        assert tile == UNKNOWN or restored[cell] == tile, f"changed {cell}"
    start = min(cell for cell, tile in restored.items() if tile != BLOCKED)
    length, is_loop = follow_traces(restored, start)
    unblocked = count_unblocked(restored)
    assert is_loop, f"the traces break off after {length} cells"
    assert length == unblocked, f"loop covers {length} of {unblocked} cells"
    print(total_print_time(restored))


# EARLIER, SLOWER WAY (about 9s instead of 1s): walk the loop cell by cell, try every
# direction at unknown cells, and drop paths that cut off part of the board.
# restore_by_walking() gives the same board as restore()

TRACE_FOR = {connections: trace for trace, connections in CONNECTIONS.items()}


class Path(NamedTuple):
    head: Cell  # where the path is now
    came_from: Direction
    passed: frozenset[Cell]  # cells behind the head
    board: Board


def possible_directions(board: Board, cell: Cell) -> set[Direction]:
    """Directions in which the cell connects to its neighbor, or still could."""
    tile = board[cell]
    return {
        d
        for d in (DIRECTIONS if tile == UNKNOWN else CONNECTIONS[tile])
        if (neighbor_tile := board.get(step(cell, d), BLOCKED)) == UNKNOWN
        or connects(neighbor_tile, opposite(d))
    }


def reachable_cells(path: Path, start: Cell) -> set[Cell]:
    """Cells the path could still get to without crossing itself."""
    reachable = {path.head}
    todo = [path.head]
    while todo:
        cell = todo.pop()
        for d in possible_directions(path.board, cell):
            neighbor = step(cell, d)
            if neighbor in reachable or (neighbor in path.passed and neighbor != start):
                continue
            reachable.add(neighbor)
            todo.append(neighbor)
    return reachable


def cuts_off_cells(path: Path, start: Cell) -> bool:
    """Whether the path can no longer reach every remaining cell and the start."""
    reachable = reachable_cells(path, start)
    remaining = count_unblocked(path.board) - len(path.passed)
    return start not in reachable or len(reachable - {start}) < remaining


def restore_by_walking(board: Board) -> Board:
    board = board.copy()
    infer_traces(board, board.keys())
    # the top-left cell connects right and down. going right finds every loop once
    start = min(cell for cell, tile in board.items() if tile != BLOCKED)
    pending = [Path(step(start, RIGHT), LEFT, frozenset([start]), board)]

    while pending:
        path = pending.pop()
        dbg(f"{len(path.passed)=} {len(pending)=}")
        if path.head == start:
            if len(path.passed) == count_unblocked(path.board):
                return path.board
            continue

        passed = path.passed | {path.head}
        for going_to in possible_directions(path.board, path.head) - {path.came_from}:
            next_cell, came_from = step(path.head, going_to), opposite(going_to)
            if path.board[path.head] != UNKNOWN:
                pending.append(Path(next_cell, came_from, passed, path.board))
                continue

            trace = TRACE_FOR[frozenset({path.came_from, going_to})]
            guess = path.board | {path.head: trace}
            try:
                infer_traces(guess, neighbors(path.head))
            except NotRestorable:
                continue
            next_path = Path(next_cell, came_from, passed, guess)
            if next_cell == start or not cuts_off_cells(next_path, start):
                pending.append(next_path)

    raise NotRestorable


if __name__ == "__main__":
    main()
