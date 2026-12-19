"""Roman Urdu coverage: every message the engine can produce must have a translation."""
import itertools

import pytest

from commercial.badges import format_range_badge
from technical import decision_rules
from technical.decision_rules import evaluate_household_pathway
from technical.quiz_inputs import QUESTION_META, visible_questions
from ui import i18n
from ui.i18n import ROMAN_URDU, has_translation, question_text, tm

SLABS = {
    "slab_mode": "progressive",
    "residential_slabs": [{"upto_kwh": 200, "rate_pkr_kwh": 10.0}, {"upto_kwh": None, "rate_pkr_kwh": 30.0}],
    "protected_unit_threshold": 200,
    "electricity_duty_rate": {"Home / Apartment": 0.0},
    "gst_rate": 0.0,
}


def _all_decisions(monkeypatch):
    monkeypatch.setattr(decision_rules, "_tariff_cfg", lambda: dict(SLABS))
    grid = itertools.product(
        ["Home / Apartment", "Shop / Office (Commercial)"],
        [True, False],            # KE
        [None, 150, 195, 250, 800],  # units
        [True, False],            # roof
        [True, False],            # backup
        [0, 4],                   # outage hours
        [True, False],            # night
        [None, 10],               # roof area
        [None, 9000, 1500],       # actual bill
        [None, "200_400"],        # units picked from a range
        [None, ["fridge", "ac"]],  # must-have appliances
    )
    for cat, ke, units, roof, backup, hours, night, area, bill, rng, appl in grid:
        yield evaluate_household_pathway(
            {
                "category": cat, "is_ke_consumer": ke, "monthly_units": units, "roof_suitable": roof,
                "wants_backup": backup, "outage_hours": hours, "night_outage": night,
                "roof_area_m2": area, "actual_monthly_bill_pkr": bill,
                "units_range": rng, "backup_appliances": appl, "main_appliances": ["ac", "geyser"],
            }
        )


def test_every_engine_message_has_a_roman_urdu_translation(monkeypatch):
    seen, missing = set(), set()
    for d in _all_decisions(monkeypatch):
        texts = [d.headline, *d.why_this_path, *d.counterfactuals, *d.warnings, *d.do_now, *d.verify_next]
        for text in texts:
            seen.add(text)
            if not has_translation(text):
                missing.add(text)
    assert len(seen) > 25  # the sweep really reached the different branches
    assert not missing, f"Add these to ui/i18n.py MESSAGES or PATTERNS: {sorted(missing)}"


def test_translated_messages_actually_change_the_text(monkeypatch):
    d = next(iter(_all_decisions(monkeypatch)))
    assert tm(d.headline, ROMAN_URDU) != d.headline
    assert tm(d.headline, "English") == d.headline


def test_pattern_messages_keep_their_numbers():
    text = "Panel size capped to 1.45 kW to fit your roof (the estimate was 3.04 kW)."
    out = tm(text, ROMAN_URDU)
    assert "1.45" in out and "3.04" in out and out != text


def test_missing_input_names_are_translated():
    out = tm("Missing inputs (monthly units, roof suitability): treat sizing as preliminary.", ROMAN_URDU)
    assert "mahana units" in out and "chhat" in out


def test_every_question_has_both_languages():
    for qid in QUESTION_META:
        en = question_text(qid, "English")
        ur = question_text(qid, ROMAN_URDU)
        assert all(en) and all(ur)
        assert en[0] == QUESTION_META[qid][0] and en[1] == QUESTION_META[qid][1]
    steps = visible_questions({"category": "Home / Apartment", "roof_suitable": True})
    assert all(step in i18n.QUESTIONS for step in steps)


def test_pathway_and_confidence_labels_cover_engine_values(monkeypatch):
    for d in _all_decisions(monkeypatch):
        assert d.pathway in i18n.PATHWAYS, d.pathway
        assert d.confidence in i18n.CONFIDENCE, d.confidence


def test_range_badge_uses_lakh_and_joiner():
    badge = format_range_badge("Cost", 344_200, 407_300, "PKR", joiner="se")
    assert badge.value_text == "3.4 se 4.1 lakh"
    small = format_range_badge("Cost", 80_000, 95_000, "PKR")
    assert small.value_text == "80,000 to 95,000"
    assert format_range_badge("Cost", None, 5, "PKR").kind == "missing_input"
