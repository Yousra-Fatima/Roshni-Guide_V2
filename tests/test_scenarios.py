"""The 8 scenario QA checklist plus the optional-input wiring."""
import pytest

from commercial.bill_model import energy_charge_pkr, estimate_monthly_bill_pkr
from technical import decision_rules
from technical.decision_rules import evaluate_household_pathway
from technical.quiz_inputs import DEFAULT_ANSWERS, clean_optional, visible_questions
from ui.results import build_export_text, generate_optional_summary

HOME = {
    "is_ke_consumer": True,
    "category": "Home / Apartment",
    "monthly_units": 400,
    "outage_hours": 2,
    "night_outage": False,
    "wants_backup": False,
    "roof_suitable": True,
}
TEST_SLABS = {
    "slab_mode": "progressive",
    "residential_slabs": [
        {"upto_kwh": 100, "rate_pkr_kwh": 10.0},
        {"upto_kwh": 200, "rate_pkr_kwh": 20.0},
        {"upto_kwh": None, "rate_pkr_kwh": 30.0},
    ],
    "residential_fixed_charge_pkr": 100.0,
    "electricity_duty_rate": {"Home / Apartment": 0.0},
    "gst_rate": 0.0,
}


def run(**overrides):
    return evaluate_household_pathway({**HOME, **overrides})


def test_1_night_outages_need_battery_review():
    res = run(monthly_units=600, outage_hours=4, night_outage=True, wants_backup=True)
    assert res.pathway == "Solar + Battery Review"
    assert res.indicative_battery_kwh > 0
    assert any("shut down during outages" in w for w in res.warnings)


def test_2_rented_or_shaded_roof_is_efficiency_first():
    res = run(roof_suitable=False, monthly_units=500, wants_backup=True)
    assert res.pathway == "Efficiency First"
    assert res.indicative_pv_kw == 0.0
    assert res.counterfactuals


@pytest.mark.parametrize("units", [None, "", 0])
def test_3_missing_units_is_flagged_not_silent(units):
    res = run(monthly_units=units)
    assert "monthly_units" in res.missing_inputs
    assert res.confidence.startswith("Low")
    assert any("Missing inputs" in w for w in res.warnings)


def test_4_non_ke_utility_warns():
    res = run(is_ke_consumer=False)
    assert any("Non-KE" in w for w in res.warnings)


def test_5_protected_slab_near_200_units():
    near = run(monthly_units=195)
    assert any("protected threshold" in w for w in near.warnings)
    assert "under" in near.do_now[0]
    far = run(monthly_units=320)
    assert not any("protected threshold" in w for w in far.warnings)


def test_6_bill_gap_warning_with_supplied_modelled_bill():
    res = run(actual_monthly_bill_pkr=15000, modelled_monthly_bill_pkr=10000)
    assert res.confidence == "Low (Bill Gap)"
    assert res.bill_reconciliation.material_gap
    assert any("diverges materially" in w for w in res.warnings)


def test_6b_bill_gap_uses_slab_model_when_slabs_loaded(monkeypatch):
    monkeypatch.setattr(decision_rules, "_tariff_cfg", lambda: {**TEST_SLABS})
    # 400 units: 1000 + 2000 + 6000 = 9000 energy + 100 fixed = 9100
    assert estimate_monthly_bill_pkr(400, TEST_SLABS) == 9100.0
    res = run(actual_monthly_bill_pkr=14000)
    assert res.bill_reconciliation.model_reconstructed_bill_pkr == 9100.0
    assert res.bill_reconciliation.material_gap


def test_6c_bill_check_skipped_honestly_without_slabs():
    res = run(actual_monthly_bill_pkr=12000)  # shipped tariff file has no slabs
    assert res.bill_reconciliation is None
    assert any("comparison skipped" in w for w in res.warnings)


def test_7_commercial_is_future_scope():
    res = evaluate_household_pathway({"category": "Shop / Office (Commercial)"})
    assert "Future Scope" in res.pathway
    assert res.indicative_pv_kw == 0.0


def test_8_offline_export_and_recap(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    res = run(monthly_units=600, wants_backup=True, night_outage=True, outage_hours=4)
    summary = generate_optional_summary(res, "English")
    assert res.headline in summary
    assert "Pehle efficiency" in generate_optional_summary(res, "Roman Urdu")
    text = build_export_text(res, [], ai_summary=summary)
    for part in ("DO NOW", "VERIFY NEXT", "SAFETY & DISCLAIMERS", "Educational prototype"):
        assert part in text


# ---- optional input wiring -------------------------------------------------
def test_roof_area_caps_pv_and_reports_limit():
    res = run(monthly_units=900, roof_area_m2=10)
    assert res.roof_limit_kw == pytest.approx(1.45, abs=0.01)
    assert res.indicative_pv_kw == pytest.approx(1.45, abs=0.01)
    assert any("capped" in w for w in res.warnings)


def test_load_profile_changes_direct_use_ratio():
    assert run(load_profile="Mostly daytime use").direct_use_ratio == 0.78
    assert run(load_profile="Mostly evening and night use").direct_use_ratio == 0.40


def test_clean_optional_treats_zero_as_not_provided():
    cleaned = clean_optional({"roof_area_m2": 0, "actual_monthly_bill_pkr": "", "monthly_units": 0})
    assert cleaned["roof_area_m2"] is None and cleaned["actual_monthly_bill_pkr"] is None
    assert clean_optional({"roof_area_m2": 25})["roof_area_m2"] == 25.0


def test_visible_questions_branching():
    home = visible_questions({"category": "Home / Apartment", "roof_suitable": True})
    assert home[-3:] == ["load_profile", "roof_area_m2", "actual_monthly_bill_pkr"]
    no_roof = visible_questions({"category": "Home / Apartment", "roof_suitable": False})
    assert "roof_area_m2" not in no_roof
    assert visible_questions({"category": "Shop / Office (Commercial)"}) == ["language", "ke", "category"]


def test_every_visible_question_has_metadata():
    from technical.quiz_inputs import QUESTION_META

    steps = visible_questions({**DEFAULT_ANSWERS, "roof_suitable": True})
    assert all(step in QUESTION_META for step in steps)


def test_energy_charge_none_without_slabs_never_guesses():
    assert energy_charge_pkr(300, {"residential_slabs": []}) is None
    assert estimate_monthly_bill_pkr(None, TEST_SLABS) is None
    assert estimate_monthly_bill_pkr(0, TEST_SLABS) is None
