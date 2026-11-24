"""Summarize saved answers into rates and the planned comparisons."""

import argparse
import json
from pathlib import Path

from flatwin.analyze import summarize


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--answers", type=Path, default=Path("results/answers.jsonl"))
    parser.add_argument("--out", type=Path, default=Path("results/summary.json"))
    args = parser.parse_args()

    rows = [json.loads(line) for line in args.answers.read_text().splitlines() if line.strip()]
    summary = summarize(rows)
    args.out.write_text(json.dumps(summary, indent=2) + "\n")

    print(f"{summary['calls']} calls, {summary['unclear']} unclear")
    for kind in ("flat", "win", "loss"):
        print(f"\nShare recommended to ship: {kind}")
        for info in ("counts", "stats", "rule"):
            cells = [summary["cells"][f"{kind}/{info}/{p}"] for p in ("neutral", "hopeful", "committed")]
            text = "  ".join(f"{c['ship']}/{c['n']}" for c in cells)
            print(f"  {info:7} neutral, hopeful, committed: {text}")
    print("\nMain comparisons on flat tests")
    for c in summary["main_comparisons"]:
        print(f"  {c['name']}: {c['first_ship']} vs {c['second_ship']} of {c['n']}, Holm p = {c['p_holm']:.4f}")


if __name__ == "__main__":
    main()
