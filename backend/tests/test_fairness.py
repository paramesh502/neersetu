import pytest

from agents.fairness_agent import compute_fwos
from agents.negotiation_agent import compute_compensation


def test_most_disadvantaged_farmer_scores_100():
    score, _ = compute_fwos(canal_position=6, eta=0.0, historical_deficit=5,
                            missed_turns=5, urgency="critical")
    assert score == 100


def test_head_of_canal_with_no_history_scores_only_urgency():
    score, b = compute_fwos(canal_position=1, eta=1.0, historical_deficit=0,
                            missed_turns=0, urgency="low")
    assert score == pytest.approx(2.5)
    assert b["downstream_penalty"] == 0 and b["efficiency_deficit"] == 0


def test_demo_farmer_f006_breakdown():
    # Seeded values for Farukh Mirza (Plot-6) with a "drying" message.
    score, b = compute_fwos(6, 0.65, 2.5, 3, "critical")
    assert b["downstream_penalty"] == 30
    assert b["efficiency_deficit"] == pytest.approx(7.0)
    assert b["historical_deficit_score"] == pytest.approx(12.5)
    assert b["missed_turns_score"] == pytest.approx(9.0)
    assert b["crop_urgency_score"] == 10
    assert score == pytest.approx(68.5)


@pytest.mark.parametrize("kwargs", [
    dict(canal_position=9, eta=-0.5, historical_deficit=50, missed_turns=40, urgency="critical"),
    dict(canal_position=0, eta=1.7, historical_deficit=-3, missed_turns=-2, urgency="low"),
])
def test_out_of_range_inputs_stay_within_0_100(kwargs):
    score, _ = compute_fwos(**kwargs)
    assert 0 <= score <= 100


def test_unknown_urgency_counts_as_medium():
    a, _ = compute_fwos(3, 0.9, 1, 1, "whatever")
    b, _ = compute_fwos(3, 0.9, 1, 1, "medium")
    assert a == b


def test_score_rises_further_downstream():
    scores = [compute_fwos(p, 0.8, 1, 1, "high")[0] for p in range(1, 7)]
    assert scores == sorted(scores) and scores[0] < scores[-1]


def test_compensation_scales_with_efficiency_ratio():
    assert compute_compensation(2, 1.0, 0.65) == pytest.approx(3.08)
    assert compute_compensation(3, 0.72, 0.65) == pytest.approx(3.32)
    assert compute_compensation(2, 0.8, 0.8) == 2


def test_compensation_guards_zero_efficiency():
    assert compute_compensation(1, 1.0, 0) == 100
