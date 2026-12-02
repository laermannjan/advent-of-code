from collections import Counter
from utils import dbg, input


def main():

    ids = map(int, input.lines())
    (a, _), (b, _), (c, _) = Counter(ids).most_common()[-3:]
    dbg(a, b, c)
    print(a * b * c)


if __name__ == "__main__":
    main()
