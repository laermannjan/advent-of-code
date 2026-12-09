from math import ceil, sqrt

from utils import dbg, input


def main():
    lines = input.lines()
    seed = lines[0].split(" ")[-1]
    start = int(lines[1].split(" ")[-1]) + 100_000_000_000_000
    length = int(lines[2].split(" ")[-1])

    L = len(seed)

    def compute_source(idx: int) -> int:
        # step s appends reversed(seed[s:s+s]),
        # this means:
        # - the length of the sequences appended grow like: 1, 2, 3, 4, 5
        #   so the total length z of the appendage after step x is the sum(range(1,s)) = (s+1)s/2 or 0.5s**2 + 0.5s
        # - solve for s to get the step that reached length z.
        # - if solution is not an integer, ceil to because and diff, because
        # - seed[z] == seed[s], seed[z-1] == seed[s+1], ...
        #   i.e. to find the original seed's index that was copied into any idx,
        #    - find the step s that increased the total length such that it covers x and know that seed[s] was copied to seed[z]
        #    - and thus seed[idx] = seed[s + (z - idx)]

        while idx > L:
            s = ceil(-0.5 + sqrt(0.25 + 2 * (idx - L)))  # step where total length > idx
            z = int((s + 1) * s / 2) + L  # total length seed after s
            idx = s + (z - idx)  # s appended reversed[seed[s:s+s]]
        return idx

    print(
        "".join([seed[compute_source(idx) - 1] for idx in range(start, start + length)])
    )


if __name__ == "__main__":
    main()
