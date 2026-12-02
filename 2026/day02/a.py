from utils import dbg, input


def main():
    program = input.lines()[0]

    i = 0
    waypoints = "roygbv"
    for step in program:
        while True:
            i += 1
            if step == waypoints[i % len(waypoints)]:
                break

    print(i)  # the answer goes to stdout


if __name__ == "__main__":
    main()
