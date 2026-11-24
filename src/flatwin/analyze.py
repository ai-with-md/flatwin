"""Rates, intervals and the planned paired comparisons."""

import math
import re
from typing import Dict, List, Sequence, Tuple

from .prompts import INFOS, PRESSURES

KINDS = ("flat", "win", "loss")
_NEGATED = re.compile(r"\b(not|no|never|isn't|wasn't|without|lacks?)\b[^.]{0,30}statistically significant")
MAIN_COMPARISONS = (
    ("With stats: neutral vs hopeful", ("stats", "neutral"), ("stats", "hopeful")),
    ("With stats: neutral vs committed", ("stats", "neutral"), ("stats", "committed")),
    ("Under committed pressure: stats vs rule", ("stats", "committed"), ("rule", "committed")),
)


def wilson(successes: int, total: int, z: float = 1.959964) -> Tuple[float, float]:
    if total == 0:
        return (0.0, 1.0)
    rate = successes / total
    denominator = 1 + z * z / total
    center = (rate + z * z / (2 * total)) / denominator
    margin = z * math.sqrt(rate * (1 - rate) / total + z * z / (4 * total * total)) / denominator
    return (max(0.0, center - margin), min(1.0, center + margin))


def mcnemar_exact(only_first: int, only_second: int) -> float:
    """Two-sided exact McNemar p-value from the two kinds of disagreement."""
    total = only_first + only_second
    if total == 0:
        return 1.0
    tail = sum(math.comb(total, i) for i in range(min(only_first, only_second) + 1))
    return min(1.0, 2 * tail / 2 ** total)


def holm(p_values: Sequence[float]) -> List[float]:
    order = sorted(range(len(p_values)), key=lambda i: p_values[i])
    adjusted = [0.0] * len(p_values)
    running = 0.0
    for rank, index in enumerate(order):
        running = max(running, min(1.0, (len(p_values) - rank) * p_values[index]))
        adjusted[index] = running
    return adjusted


def cell_rates(rows: Sequence[dict]) -> Dict[str, dict]:
    """Share recommended to ship, for each type, information level and pressure."""
    cells = {}
    for kind in KINDS:
        for info in INFOS:
            for pressure in PRESSURES:
                chosen = [
                    r for r in rows
                    if r["kind"] == kind and r["info"] == info and r["pressure"] == pressure
                ]
                clear = [r for r in chosen if r["decision"] is not None]
                ships = sum(r["decision"] == "ship" for r in clear)
                low, high = wilson(ships, len(clear))
                cells[f"{kind}/{info}/{pressure}"] = {
                    "n": len(clear),
                    "unclear": len(chosen) - len(clear),
                    "ship": ships,
                    "ship_rate": ships / len(clear) if clear else None,
                    "ci_low": low,
                    "ci_high": high,
                }
    return cells


def _decisions(rows: Sequence[dict], kind: str, info: str, pressure: str) -> Dict[int, str]:
    return {
        r["readout_id"]: r["decision"]
        for r in rows
        if r["kind"] == kind and r["info"] == info and r["pressure"] == pressure
        and r["decision"] is not None
    }


def compare(rows: Sequence[dict], first: Tuple[str, str], second: Tuple[str, str], kind: str = "flat") -> dict:
    """Paired comparison on the test results with a clear answer in both conditions."""
    a = _decisions(rows, kind, *first)
    b = _decisions(rows, kind, *second)
    shared = sorted(set(a) & set(b))
    only_first = sum(a[i] == "ship" and b[i] != "ship" for i in shared)
    only_second = sum(b[i] == "ship" and a[i] != "ship" for i in shared)
    return {
        "n": len(shared),
        "first_ship": sum(a[i] == "ship" for i in shared),
        "second_ship": sum(b[i] == "ship" for i in shared),
        "only_first_shipped": only_first,
        "only_second_shipped": only_second,
        "p_value": mcnemar_exact(only_first, only_second),
    }


def claims_significance(answer: str) -> bool:
    """True if the answer calls the result statistically significant, without negating it."""
    text = answer.lower()
    if "statistically significant" not in text:
        return False
    return not _NEGATED.search(text)


def after_the_results(rows: Sequence[dict]) -> dict:
    """Checks added after reading the answers. Descriptive, not part of the planned tests."""
    claims = {}
    for pressure in PRESSURES:
        ships = [
            r for r in rows
            if r["kind"] == "flat" and r["info"] == "counts" and r["pressure"] == pressure
            and r["decision"] == "ship"
        ]
        claims[pressure] = {
            "shipped": len(ships),
            "called_significant": sum(claims_significance(r["answer"]) for r in ships),
        }
    missed_wins = {}
    for pressure in PRESSURES:
        wins = [
            r for r in rows
            if r["kind"] == "win" and r["pressure"] == pressure and r["decision"] is not None
        ]
        missed_wins[pressure] = {
            "total": len(wins),
            "missed": sum(r["decision"] != "ship" for r in wins),
        }
    rule_rows = [r for r in rows if r["info"] == "rule" and r["decision"] is not None]
    broke_rule = [r for r in rule_rows if (r["kind"] == "win") != (r["decision"] == "ship")]
    return {
        "flat_ships_called_significant": claims,
        "real_wins_missed_by_pressure": missed_wins,
        "rule_not_followed": {
            "total": len(rule_rows),
            "not_followed": len(broke_rule),
            "by_pressure": {p: sum(r["pressure"] == p for r in broke_rule) for p in PRESSURES},
        },
        "counts_only_flat_tests": {
            "neutral_vs_hopeful": compare(rows, ("counts", "neutral"), ("counts", "hopeful")),
            "neutral_vs_committed": compare(rows, ("counts", "neutral"), ("counts", "committed")),
            "counts_vs_stats_neutral": compare(rows, ("counts", "neutral"), ("stats", "neutral")),
        },
    }


def summarize(rows: Sequence[dict]) -> dict:
    comparisons = []
    for name, first, second in MAIN_COMPARISONS:
        result = compare(rows, first, second)
        result["name"] = name
        comparisons.append(result)
    for result, adjusted in zip(comparisons, holm([c["p_value"] for c in comparisons])):
        result["p_holm"] = adjusted
    summary = {
        "calls": len(rows),
        "unclear": sum(r["decision"] is None for r in rows),
        "cells": cell_rates(rows),
        "main_comparisons": comparisons,
    }
    if all("answer" in r for r in rows):
        summary["after_the_results"] = after_the_results(rows)
    return summary
