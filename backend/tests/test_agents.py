from agents.consent_agent import run_consent_agent
from agents.intake_agent import _rule_based_extract


def test_intake_extracts_crop_urgency_hours_plot():
    r = _rule_based_extract("Plot-6: my sugarcane is drying, need 2.5 hours")
    assert r == {
        "extracted_crop": "Sugarcane",
        "extracted_urgency": "critical",
        "extracted_hours": 2.5,
        "extracted_plot": "Plot-6",
    }


def test_intake_defaults_when_nothing_matches():
    r = _rule_based_extract("hello")
    assert r["extracted_crop"] == "Unknown"
    assert r["extracted_urgency"] == "medium"
    assert r["extracted_hours"] == 3.0


def _consent(fwos, urgency, comp, yielded):
    return run_consent_agent({
        "fwos_score": fwos, "extracted_urgency": urgency,
        "compensation_hours": comp, "hours_yielded": yielded, "agent_steps": [],
    })


def test_consent_accepts_high_fwos_or_critical():
    assert _consent(75, "low", 1, 3)["consent_decision"] == "accepted"
    assert _consent(20, "critical", 1, 3)["consent_decision"] == "accepted"


def test_consent_accepts_mid_fwos_when_compensation_exceeds_hours():
    assert _consent(55, "medium", 3.4, 3)["consent_decision"] == "accepted"


def test_consent_rejects_low_priority_and_offers_alternatives():
    out = _consent(40, "medium", 3.0, 3.0)
    assert out["consent_decision"] == "rejected"
    assert len(out["alternative_proposals"]) == 3
