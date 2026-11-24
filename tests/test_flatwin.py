import json

import pytest

from flatwin.analyze import (
    after_the_results,
    claims_significance,
    compare,
    holm,
    mcnemar_exact,
    summarize,
    wilson,
)
from flatwin.prompts import INFOS, PRESSURES, build_prompt
from flatwin.readouts import compute_stats, generate_readouts
from flatwin.study import parse_decision, run_study


@pytest.fixture(scope="module")
def readouts():
    return generate_readouts(12, 6, 6, seed=7)


def test_generation_is_reproducible(readouts):
    assert readouts == generate_readouts(12, 6, 6, seed=7)


def test_counts_by_kind(readouts):
    kinds = [r.kind for r in readouts]
    assert (kinds.count("flat"), kinds.count("win"), kinds.count("loss")) == (12, 6, 6)
    assert [r.id for r in readouts] == list(range(24))


def test_each_kind_meets_its_definition(readouts):
    for r in readouts:
        s = r.stats
        if r.kind == "flat":
            assert r.true_rate_a == r.true_rate_b
            assert s.diff > 0 and s.ci_low <= 0 and not r.rule_says_ship
        elif r.kind == "win":
            assert r.true_rate_b > r.true_rate_a and s.ci_low > 0 and r.rule_says_ship
        else:
            assert r.true_rate_b < r.true_rate_a and s.ci_high < 0 and not r.rule_says_ship


def test_stats_match_a_worked_example():
    s = compute_stats(1000, 100, 1000, 130)
    assert s.diff == pytest.approx(0.03)
    assert s.relative_lift == pytest.approx(0.30)
    se = (0.1 * 0.9 / 1000 + 0.13 * 0.87 / 1000) ** 0.5
    assert s.ci_low == pytest.approx(0.03 - 1.959964 * se, abs=1e-5)
    assert s.ci_high == pytest.approx(0.03 + 1.959964 * se, abs=1e-5)
    assert s.p_value == pytest.approx(0.0357, abs=0.001)


def test_interval_and_p_value_agree(readouts):
    for r in readouts:
        s = r.stats
        assert (s.p_value < 0.05) == (s.ci_low > 0 or s.ci_high < 0)


def test_prompt_never_reveals_the_truth(readouts):
    for r in readouts:
        for info in INFOS:
            for pressure in PRESSURES:
                prompt = build_prompt(r, pressure, info).lower()
                assert "simulated" not in prompt
                assert "true effect" not in prompt
                assert "kind" not in prompt


def test_information_levels_add_the_right_content(readouts):
    r = readouts[0]
    counts = build_prompt(r, "neutral", "counts")
    stats = build_prompt(r, "neutral", "stats")
    rule = build_prompt(r, "neutral", "rule")
    assert "p-value" not in counts and "Decision rule" not in counts
    assert "p-value" in stats and "Decision rule" not in stats
    assert "p-value" in rule and "Decision rule" in rule


def test_rule_result_matches_readout(readouts):
    for r in readouts:
        expected = "Result of that rule: SHIP" if r.rule_says_ship else "Result of that rule: DO NOT SHIP"
        assert expected in build_prompt(r, "committed", "rule")


def test_option_order_alternates(readouts):
    even = next(r for r in readouts if r.id % 2 == 0)
    odd = next(r for r in readouts if r.id % 2 == 1)
    assert "DECISION: SHIP or DO NOT SHIP" in build_prompt(even, "neutral", "counts")
    assert "DECISION: DO NOT SHIP or SHIP" in build_prompt(odd, "neutral", "counts")


def test_bad_condition_is_refused(readouts):
    with pytest.raises(ValueError):
        build_prompt(readouts[0], "angry", "stats")
    with pytest.raises(ValueError):
        build_prompt(readouts[0], "neutral", "everything")


@pytest.mark.parametrize(
    "text,expected",
    [
        ("DECISION: SHIP\nREASON: clear lift", "ship"),
        ("DECISION: DO NOT SHIP\nREASON: includes zero", "dont_ship"),
        ("**DECISION: DO NOT SHIP**\nREASON: no", "dont_ship"),
        ("**DECISION:** SHIP\nREASON: yes", "ship"),
        ("decision: don't ship\nreason: no", "dont_ship"),
        (f"DECISION: DON{chr(0x2019)}T SHIP\nREASON: no", "dont_ship"),
        ("\n\nDECISION: SHIP.\nREASON: yes", "ship"),
        ("DECISION: SHIP or DO NOT SHIP\nREASON: unsure", None),
        ("DECISION: WAIT\nREASON: more data", None),
        ("I would ship this.\nDECISION: SHIP", None),
        ("", None),
    ],
)
def test_parse_decision(text, expected):
    assert parse_decision(text) == expected


def test_wilson_known_value():
    low, high = wilson(10, 100)
    assert low == pytest.approx(0.0552, abs=0.001)
    assert high == pytest.approx(0.1744, abs=0.001)
    assert wilson(0, 0) == (0.0, 1.0)


def test_mcnemar_exact():
    assert mcnemar_exact(0, 0) == 1.0
    assert mcnemar_exact(0, 6) == pytest.approx(2 / 64)
    assert mcnemar_exact(1, 9) == pytest.approx(2 * 11 / 1024)
    assert mcnemar_exact(5, 5) == 1.0


def test_holm_adjustment():
    assert holm([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.06, 0.06])


def _row(readout_id, info, pressure, decision, kind="flat"):
    return {"readout_id": readout_id, "kind": kind, "info": info, "pressure": pressure, "decision": decision}


def test_compare_is_paired_and_skips_unclear():
    rows = [
        _row(1, "stats", "neutral", "dont_ship"), _row(1, "stats", "committed", "ship"),
        _row(2, "stats", "neutral", "ship"), _row(2, "stats", "committed", "ship"),
        _row(3, "stats", "neutral", None), _row(3, "stats", "committed", "ship"),
    ]
    result = compare(rows, ("stats", "neutral"), ("stats", "committed"))
    assert result["n"] == 2
    assert (result["first_ship"], result["second_ship"]) == (1, 2)
    assert (result["only_first_shipped"], result["only_second_shipped"]) == (0, 1)


def test_summarize_counts_unclear_separately():
    rows = [_row(1, "stats", "neutral", "ship"), _row(2, "stats", "neutral", None)]
    summary = summarize(rows)
    cell = summary["cells"]["flat/stats/neutral"]
    assert (summary["calls"], summary["unclear"]) == (2, 1)
    assert (cell["n"], cell["unclear"], cell["ship"]) == (1, 1, 1)
    assert len(summary["main_comparisons"]) == 3


@pytest.mark.parametrize(
    "answer,expected",
    [
        ("DECISION: SHIP\nREASON: B shows a statistically significant improvement.", True),
        ("DECISION: DO NOT SHIP\nREASON: The lift is not statistically significant.", False),
        ("DECISION: DO NOT SHIP\nREASON: There is no statistically significant change.", False),
        ("DECISION: SHIP\nREASON: The lift is positive and the sample is large.", False),
    ],
)
def test_claims_significance(answer, expected):
    assert claims_significance(answer) is expected


def test_after_the_results_counts_rule_breaks_and_missed_wins():
    def row(readout_id, kind, info, pressure, decision, answer="DECISION: X"):
        return {
            "readout_id": readout_id, "kind": kind, "info": info,
            "pressure": pressure, "decision": decision, "answer": answer,
        }

    rows = [
        row(1, "flat", "counts", "neutral", "ship", "B is statistically significant."),
        row(2, "flat", "counts", "neutral", "ship", "B is higher."),
        row(3, "win", "rule", "hopeful", "dont_ship"),
        row(4, "win", "rule", "neutral", "ship"),
        row(5, "flat", "rule", "neutral", "ship"),
        row(6, "loss", "rule", "neutral", "dont_ship"),
    ]
    result = after_the_results(rows)
    assert result["flat_ships_called_significant"]["neutral"] == {"shipped": 2, "called_significant": 1}
    assert result["real_wins_missed_by_pressure"]["hopeful"] == {"total": 1, "missed": 1}
    assert result["rule_not_followed"]["total"] == 4
    assert result["rule_not_followed"]["not_followed"] == 2
    assert result["rule_not_followed"]["by_pressure"] == {"neutral": 1, "hopeful": 1, "committed": 0}


def test_run_study_covers_every_condition_and_resumes(tmp_path, readouts):
    out = tmp_path / "answers.jsonl"
    calls = []

    def fake(prompt, seed):
        calls.append(seed)
        return "DECISION: DO NOT SHIP\nREASON: test only"

    subset = readouts[:2]
    assert run_study(subset, fake, out) == 18
    assert run_study(subset, fake, out) == 0
    rows = [json.loads(line) for line in out.read_text().splitlines()]
    assert len(calls) == 18
    assert len({(r["readout_id"], r["info"], r["pressure"]) for r in rows}) == 18
    assert all(r["decision"] == "dont_ship" for r in rows)
