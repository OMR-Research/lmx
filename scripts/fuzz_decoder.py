"""
Fuzz test for the LMX decoder.

Generates uniformly random LMX token sequences and passes them through
the decoder, checking that no exception is ever raised. The decoder should
report malformed input via its error output, never by throwing.

Usage:
    python scripts/fuzz_decoder.py [--samples 10000] [--length 100] [--seed 42]
        [--start-with-measure]

Exits with code 1 if any exception was raised. Failures are grouped by
the exception type and the place it was raised at, and for each group
the shortest failing input is printed.
"""

import argparse
import io
import random
import sys
import traceback
from collections import defaultdict
from lmx.tokenization.Decoder import Decoder
from lmx.tokenization.vocabulary import ALL_TOKENS


def run_decoder(lmx: str) -> None:
    decoder = Decoder(errout=io.StringIO())
    decoder.process_text(lmx)


def failure_key(exception: Exception) -> str:
    """Identifies a failure by its type and the innermost frame"""
    frame = traceback.extract_tb(exception.__traceback__)[-1]
    return f"{type(exception).__name__}: {exception} " + \
        f"[{frame.filename}:{frame.lineno} in {frame.name}]"


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--samples", type=int, default=10_000)
    parser.add_argument("--length", type=int, default=100)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--start-with-measure", action="store_true",
        help="Make every sequence start with the 'measure' token, " +
        "to get past the leading-token checks and fuzz deeper"
    )
    args = parser.parse_args()

    rng = random.Random(args.seed)

    failures: dict[str, list[str]] = defaultdict(list)
    tracebacks: dict[str, str] = {}

    for _ in range(args.samples):
        tokens = rng.choices(ALL_TOKENS, k=args.length)
        if args.start_with_measure:
            tokens[0] = "measure"
        lmx = " ".join(tokens)
        try:
            run_decoder(lmx)
        except Exception as e:
            key = failure_key(e)
            failures[key].append(lmx)
            tracebacks.setdefault(key, traceback.format_exc())

    failed_count = sum(len(inputs) for inputs in failures.values())
    print(
        f"{failed_count} / {args.samples} samples raised an exception, " +
        f"{len(failures)} distinct failures."
    )

    for key, inputs in sorted(failures.items(), key=lambda x: -len(x[1])):
        print()
        print("=" * 80)
        print(f"{len(inputs)}x {key}")
        print("-" * 80)
        print(tracebacks[key].rstrip())
        print("-" * 80)
        print("Shortest failing input:")
        print(min(inputs, key=len))

    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
