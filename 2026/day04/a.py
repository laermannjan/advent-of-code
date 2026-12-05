from collections.abc import Generator

from utils import dbg, input


COLORS = "roygbv"


def valid(inst: str, barcode: str) -> bool:
    return all(b == "?" or b == inst[i % len(inst)] for i, b in enumerate(barcode))


def candidates(pattern: str) -> Generator[str]:
    if len(pattern) == 0:
        yield ""
        return
    options = COLORS if pattern[-1] == "?" else pattern[-1]
    for head in candidates(pattern[:-1]):
        for o in options:
            yield head + o


def find_min_inst(barcode: str) -> int:
    if len(barcode) == 0:
        return 0
    for n in range(1, len(barcode) + 1):
        for inst in candidates(barcode[:n]):
            if valid(inst, barcode):
                return n


def main():

    total = 0
    for barcode in input.lines():
        total += find_min_inst(barcode)

    print(total)  # the answer goes to stdout


if __name__ == "__main__":
    main()
