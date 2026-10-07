import sys


def dbg(*args):
    """Print to stderr, like Rust's dbg!; returns the argument so it can wrap expressions."""
    print(*args, file=sys.stderr)
    return args[0] if len(args) == 1 else args
