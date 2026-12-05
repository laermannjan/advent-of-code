from utils import dbg, input


COLORS = "roygbv"


def find_min_inst(barcode: str) -> int:
    if len(barcode) == 0:
        return 0
    for n in range(1, len(barcode) + 1):
        # either all '?' or only the same color in every non-? spot
        if all(len(set(barcode[i::n]) - {"?"}) <= 1 for i in range(n)):
            return n


def main():

    total = 0
    for barcode in input.lines():
        total += find_min_inst(barcode)

    print(total)  # the answer goes to stdout


if __name__ == "__main__":
    main()
