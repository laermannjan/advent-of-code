from utils import dbg, input


def connects(
    board: dict[tuple[int, int], str], a: tuple[int, int], direction: tuple[int, int]
) -> bool | None:
    ra, ca = a
    dr, dc = direction
    rb, cb = ra + dr, ca + dc

    if (rb, cb) not in board:
        return False

    trace = board[(rb, cb)]

    if trace == "#":
        return False
    if trace == ".":
        return None
    if trace == "F" and direction in [(-1, 0), (0, -1)]:
        return True
    if trace == "L" and direction in [(1, 0), (0, -1)]:
        return True
    if trace == "J" and direction in [(0, 1), (1, 0)]:
        return True
    if trace == "7" and direction in [(0, 1), (-1, 0)]:
        return True
    if trace == "|" and direction in [(-1, 0), (1, 0)]:
        return True
    if trace == "-" and direction in [(0, -1), (0, 1)]:
        return True
    return False


def print_board(board):
    rs = [r for r, _ in board]
    cs = [c for _, c in board]

    for r in range(max(rs) + 1):
        dbg("".join(board[(r, c)] for c in range(max(cs) + 1)))


def main():
    board = dict(input.coords())

    unknowns = [x for x in board.values() if x == "."]
    print_board(board)
    dbg(f"{len(unknowns)=}")
    while True:
        for (r, c), trace in board.items():
            if trace == "#":
                continue
            connections = [
                connects(board, (r, c), (dr, dc))
                for dr, dc in [(-1, 0), (0, 1), (1, 0), (0, -1)]
            ]
            match connections:
                case [True, True, _, _] | [_, _, False, False]:
                    board[(r, c)] = "L"
                case [True, _, True, _] | [_, False, _, False]:
                    board[(r, c)] = "|"
                case [True, _, _, True] | [_, False, False, _]:
                    board[(r, c)] = "J"
                case [_, True, _, True] | [False, _, False, _]:
                    board[(r, c)] = "-"
                case [_, _, True, True] | [False, False, _, _]:
                    board[(r, c)] = "7"
                case [_, True, True, _] | [False, _, _, False]:
                    board[(r, c)] = "F"
        new_unknowns = [x for x in board.values() if x == "."]
        if len(new_unknowns) == len(unknowns):
            break
        unknowns = new_unknowns
        dbg(f"{len(unknowns)=}")

    print_board(board)

    total = 0
    for (r, c), trace in board.items():
        if trace in "#.":
            continue
        base = -1
        factor = 1 + r + 1000 * c

        if trace == "|":
            base = 2
        if trace == "-":
            base = 3
        if trace == "F":
            base = 5
        if trace == "7":
            base = 7
        if trace == "L":
            base = 11
        if trace == "J":
            base = 13
        total += base * factor

    print(total)


if __name__ == "__main__":
    main()
