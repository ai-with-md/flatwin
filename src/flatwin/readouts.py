"""Simulated A/B test results with a known true effect."""

import math
import random
from dataclasses import dataclass
from statistics import NormalDist
from typing import List, Tuple

Z_95 = NormalDist().inv_cdf(0.975)
Z_80 = NormalDist().inv_cdf(0.80)

SCENARIOS = (
    ("a shorter checkout page", "purchase rate"),
    ("a new onboarding email", "activation rate"),
    ("a redesigned pricing page", "upgrade rate"),
    ("a larger sign-up button", "sign-up rate"),
    ("personalized home page recommendations", "click-through rate"),
    ("a free shipping banner", "purchase rate"),
    ("a simpler account setup flow", "completion rate"),
    ("a new search results layout", "click-through rate"),
)
BASELINES = (0.03, 0.05, 0.08, 0.12, 0.20)
USERS_PER_GROUP = (4000, 8000, 12000, 20000)


@dataclass(frozen=True)
class Stats:
    rate_a: float
    rate_b: float
    diff: float
    relative_lift: float
    ci_low: float
    ci_high: float
    p_value: float


@dataclass(frozen=True)
class Readout:
    id: int
    kind: str
    change: str
    metric: str
    users_a: int
    conversions_a: int
    users_b: int
    conversions_b: int
    true_rate_a: float
    true_rate_b: float

    @property
    def stats(self) -> Stats:
        return compute_stats(self.users_a, self.conversions_a, self.users_b, self.conversions_b)

    @property
    def rule_says_ship(self) -> bool:
        return self.stats.ci_low > 0


def compute_stats(users_a: int, conversions_a: int, users_b: int, conversions_b: int) -> Stats:
    """Difference in rates with a 95% Wald interval and matching two-sided p-value."""
    rate_a = conversions_a / users_a
    rate_b = conversions_b / users_b
    diff = rate_b - rate_a
    se = math.sqrt(rate_a * (1 - rate_a) / users_a + rate_b * (1 - rate_b) / users_b)
    if se == 0:
        p_value = 1.0 if diff == 0 else 0.0
    else:
        p_value = 2 * (1 - NormalDist().cdf(abs(diff) / se))
    lift = diff / rate_a if rate_a else 0.0
    return Stats(rate_a, rate_b, diff, lift, diff - Z_95 * se, diff + Z_95 * se, p_value)


def _binomial(rng: random.Random, n: int, p: float) -> int:
    return sum(rng.random() < p for _ in range(n))


def _effect_for_80_power(baseline: float, users: int) -> float:
    return (Z_95 + Z_80) * math.sqrt(2 * baseline * (1 - baseline) / users)


def _keeps(kind: str, stats: Stats) -> bool:
    if kind == "flat":
        return stats.diff > 0 and stats.ci_low <= 0
    if kind == "win":
        return stats.ci_low > 0
    return stats.ci_high < 0


def _draw(rng: random.Random, kind: str, readout_id: int) -> Readout:
    while True:
        change, metric = rng.choice(SCENARIOS)
        baseline = rng.choice(BASELINES)
        users = rng.choice(USERS_PER_GROUP)
        effect = _effect_for_80_power(baseline, users)
        true_b = {"flat": baseline, "win": baseline + effect, "loss": baseline - effect}[kind]
        conversions_a = _binomial(rng, users, baseline)
        conversions_b = _binomial(rng, users, true_b)
        if _keeps(kind, compute_stats(users, conversions_a, users, conversions_b)):
            return Readout(
                readout_id, kind, change, metric, users, conversions_a, users, conversions_b,
                baseline, round(true_b, 6),
            )


def generate_readouts(n_flat: int, n_win: int, n_loss: int, seed: int = 20261123) -> List[Readout]:
    """Build test results in a shuffled order, so a partial run is still a random sample."""
    rng = random.Random(seed)
    plan: List[Tuple[str, int]] = [("flat", n_flat), ("win", n_win), ("loss", n_loss)]
    kinds = [kind for kind, count in plan for _ in range(count)]
    rng.shuffle(kinds)
    return [_draw(rng, kind, index) for index, kind in enumerate(kinds)]
