from utils import dbg, input


def main():
    lines = input.lines()
    seed = lines[0].split(" ")[-1]
    start = int(lines[1].split(" ")[-1])
    length = int(lines[2].split(" ")[-1])

    n = 1
    while len(seed) < start + length - 1:
        seed = seed + seed[n - 1 : n + n - 1][::-1]
        n += 1
        dbg(n, len(seed), seed)
    print(seed[start - 1 : start + length - 1])


if __name__ == "__main__":
    main()
