from utils import dbg, input


def main():
    grid = input.lines()
    squares = 0
    for r in range(len(grid)):
        for c in range(len(grid[0])):
            if grid[r][c] != "#":  # top corner, top-left if not rotated
                continue
            for dr in range(len(grid) - r):
                # NOTE: right corner must be right of top corner, hence start with 1
                for dc in range(1, len(grid[0]) - c):
                    for rr, cc in [
                        (r + dr, c + dc),  # right corner
                        (r + dc, c - dr),  # left corner
                        (r + (dc + dr), (c + (dc - dr))),  # bottom corner
                    ]:
                        if (
                            not 0 <= rr < len(grid)
                            or not 0 <= cc < len(grid[0])
                            or grid[rr][cc] != "#"
                        ):
                            break
                    else:
                        squares += 1

    print(squares)  # the answer goes to stdout


if __name__ == "__main__":
    main()
