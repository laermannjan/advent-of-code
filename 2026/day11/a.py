from utils import input


def main():
    lines = input.lines()
    acc = 2026
    for line in lines:
        parts = line.split()

        if parts[-2] == "<" and acc >= int(parts[-1]):
            continue
        if parts[-2] == ">" and acc <= int(parts[-1]):
            continue

        if parts[3] == "+":
            acc = acc + int(parts[4])
        elif parts[3] == "-":
            acc = int(parts[2]) - acc
        else:
            raise ValueError

    print(acc)  # the answer goes to stdout


if __name__ == "__main__":
    main()
