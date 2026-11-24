"""Run the study on a local Ollama model. A stopped run continues where it left off."""

import argparse
import sys
import time
from pathlib import Path

from flatwin.readouts import generate_readouts
from flatwin.study import DEFAULT_MODEL, ollama_ask, run_study


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("results/answers.jsonl"))
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--flat", type=int, default=100)
    parser.add_argument("--win", type=int, default=40)
    parser.add_argument("--loss", type=int, default=40)
    parser.add_argument("--seed", type=int, default=20261123)
    args = parser.parse_args()

    readouts = generate_readouts(args.flat, args.win, args.loss, args.seed)
    total = len(readouts) * 9
    started = time.perf_counter()

    def progress(made: int) -> None:
        if made % 45 == 0:
            rate = (time.perf_counter() - started) / made
            print(f"{made} new calls, {rate:.1f}s each, {total} planned in all", file=sys.stderr, flush=True)

    made = run_study(readouts, ollama_ask(args.model), args.out, progress)
    print(f"done: {made} new calls written to {args.out}")


if __name__ == "__main__":
    main()
