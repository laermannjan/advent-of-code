from utils import dbg, input


def parse(line: str):
    parts = line.split(" ")
    if len(parts) == 4:
        return parts[0], ("at", tuple(map(int, parts[-1].split(","))))
    elif len(parts) == 5:
        return parts[0], ("delta", tuple(map(int, parts[2].split(","))), parts[-1])
    else:
        return parts[0], ("between", parts[-3], parts[-1])


def solve(L, node):
    inst = L[node]
    if inst[0] == "at":
        return inst[-1]
    if inst[0] == "delta":
        x, y = solve(L, inst[-1])
        dx, dy = inst[1]
        return (x + dx, y + dy)
    if inst[0] == "between":
        x1, y1 = solve(L, inst[1])
        x2, y2 = solve(L, inst[2])
        return (x1 + x2) // 2, (y1 + y2) // 2


def main():
    lines = input.lines()
    locs = dict(parse(line) for line in lines)
    x, y = solve(locs, "SHOVEL")
    print(f"{x},{y}")  # the answer goes to stdout


if __name__ == "__main__":
    main()
