from utils import dbg, input


def main():
    grid = input.lines()
    squares = 0
    for r in range(len(grid) - 1):
        for c in range(len(grid[0]) - 1):
            for size in range(1, min(len(grid[0]) - c, len(grid) - r)):
                if (
                    grid[r][c]
                    == grid[r + size][c]
                    == grid[r][c + size]
                    == grid[r + size][c + size]
                    == "#"
                ):
                    dbg(f"square at ({r},{c})-{size}")
                    squares += 1

    print(squares)  # the answer goes to stdout


if __name__ == "__main__":
    main()
