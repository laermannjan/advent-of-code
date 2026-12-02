import sys

from utils import input


def next_secret(secret: int, rounds: int = 1):
    for _ in range(rounds):
        secret = (secret << 6) ^ secret
        secret = secret & (2**24 - 1)
        secret = (secret >> 5) ^ secret
        secret = secret & (2**24 - 1)
        secret = (secret << 11) ^ secret
        secret = secret & (2**24 - 1)
    return secret


def main():
    total = 0
    total = sum(next_secret(int(line), 2000) for line in input.lines())
    print(total, file=sys.stderr)


if __name__ == "__main__":
    main()
