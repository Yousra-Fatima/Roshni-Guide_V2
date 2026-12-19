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


def test_6c_bill_check_skipped_honestly_without_slabs(monkeypatch):
    # Force an empty slab table: the check must be skipped, never guessed.
    monkeypatch.setattr(decision_rules, "_tariff_cfg", lambda: {**TEST_SLABS, "residential_slabs": []})
    res = run(actual_monthly_bill_pkr=12000)
    assert res.bill_reconciliation is None
    assert any("comparison skipped" in w for w in res.warnings)


ADJ = 2.86 + 1.1948  # December 2026 FCA + quarterly adjustment (Rs/unit), from tariff_data.json


def test_7_shops_and_factories_get_annex_c_bill():
    small = evaluate_household_pathway({"category": "Shop / Office (Commercial)", "monthly_units": 800,
                                        "sanctioned_load_kw": 3, "business_tariff": "A2_small",
                                        "roof_suitable": False})
    assert small.pathway == "Business Bill Check" and small.tariff_table == "A-2 (below 5 kW)"
    # 800 x (37.44 + FCA 2.86 + QTA 1.1948) + 1,000 fixed, plus 2% duty and 18% GST
    assert small.modelled_bill_pkr == round((800 * (37.44 + ADJ) + 1000) * 1.20, 2)
    assert small.indicative_pv_kw == 0.0
    big = evaluate_household_pathway({"category": "Factory / Warehouse (Industrial)", "monthly_units": 30000,
                                      "sanctioned_load_kw": 100, "business_tariff": "B-3",
                                      "has_tou_meter": True, "peak_units": 6000, "off_peak_units": 24000, "roof_suitable": True})
    assert big.tariff_table == "B-3 (11 or 33 kV, ToU)" and big.indicative_pv_kw > 0
    # 6,000 x 35.68 + 24,000 x 23.67 + 30,000 x adjustments + 1,250 x 100, plus 1.5% duty and 18% GST
    assert big.modelled_bill_pkr == round((6000 * 35.68 + 24000 * 23.67 + 30000 * ADJ + 125000) * 1.195, 2)
    # Saving uses the real peak units: 3,000 x (35.68 - 23.67)
    assert any("save about PKR 36,030 a month" in d for d in big.do_now)


def test_meter_type_decides_flat_or_tou():
    base = {"category": "Factory / Warehouse (Industrial)", "monthly_units": 1000,
            "sanctioned_load_kw": 10, "business_tariff": "B-1"}
    flat = evaluate_household_pathway({**base, "has_tou_meter": False})
    assert flat.tariff_table == "B-1 (400/230 V, small)"
    assert flat.modelled_bill_pkr == round((1000 * (26.23 + ADJ) + 1000) * 1.195, 2)
    tou = evaluate_household_pathway({**base, "has_tou_meter": True, "peak_units": 200, "off_peak_units": 800})
    assert tou.tariff_table == "B-1 (400/230 V, small, ToU)"
    assert tou.modelled_bill_pkr == round((200 * 35.74 + 800 * 25.48 + 1000 * ADJ + 1000) * 1.195, 2)
    # ToU without the units from the bill: no bill, no guessed split.
    none = evaluate_household_pathway({**base, "has_tou_meter": True})
    assert none.modelled_bill_pkr is None and "peak_units" in none.missing_inputs


def test_home_tou_meter_uses_annex_c_tou_rates():
    from commercial.bill_model import home_tou_bill_pkr
    # 100 x 46.85 + 500 x 34.53 + 675 x 50% x 6 kW
    assert home_tou_bill_pkr(100, 500, REAL, sanctioned_load_kw=6, include_taxes=False) == round(
        100 * 46.85 + 500 * 34.53 + 675 * 0.5 * 6, 2)
    res = run(monthly_units=600, sanctioned_load_kw=6, has_tou_meter=True, peak_units=100,
              off_peak_units=500, actual_monthly_bill_pkr=30000, protected_rolling_history=True)
    assert res.tariff_table == "tou"
    assert any(d.startswith("Peak hours cost PKR 12.32 more") for d in res.do_now)


def test_business_needs_load_and_tariff_no_guessing():
    res = evaluate_household_pathway({"category": "Factory / Warehouse (Industrial)", "monthly_units": 2000})
    assert res.modelled_bill_pkr is None
    assert {"sanctioned_load_kw", "business_tariff"} <= set(res.missing_inputs)
    assert res.confidence == "Low (Missing Inputs)"
    assert not any("assumed" in w or "estimated from your units" in w for w in res.warnings)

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
    shop = visible_questions({"category": "Shop / Office (Commercial)", "roof_suitable": True})
    assert shop == ["language", "ke", "category", "monthly_units", "sanctioned_load_kw", "business_tariff",
                    "roof_suitable", "roof_area_m2", "actual_monthly_bill_pkr"]
    # A-2 5 kW+ asks about the meter; with a ToU meter it asks for peak and off-peak units.
    big_shop = visible_questions({"category": "Shop / Office (Commercial)", "business_tariff": "A2_large",
                                  "has_tou_meter": True})
    assert "has_tou_meter" in big_shop and "tou_units" in big_shop
    # B-5 is always ToU: no meter question, straight to the units.
    b5 = visible_questions({"category": "Factory / Warehouse (Industrial)", "business_tariff": "B-5"})
    assert "has_tou_meter" not in b5 and "tou_units" in b5
    # Homes: meter question only from 5 kW.
    home = {**DEFAULT_ANSWERS, "monthly_units": 400}
    assert "has_tou_meter" not in visible_questions({**home, "sanctioned_load_kw": 3})
    assert "tou_units" in visible_questions({**home, "sanctioned_load_kw": 6, "has_tou_meter": True})
    factory = visible_questions({"category": "Factory / Warehouse (Industrial)", "roof_suitable": False})
    assert "business_tariff" in factory and "roof_area_m2" not in factory


def test_every_visible_question_has_metadata():
    from technical.quiz_inputs import QUESTION_META

    steps = visible_questions({**DEFAULT_ANSWERS, "roof_suitable": True})
    assert all(step in QUESTION_META for step in steps)


def test_energy_charge_none_without_slabs_never_guesses():
    assert energy_charge_pkr(300, {"residential_slabs": []}) is None
    assert estimate_monthly_bill_pkr(None, TEST_SLABS) is None
    assert estimate_monthly_bill_pkr(0, TEST_SLABS) is None


# --- NEPRA Annex-C tariff: lifeline, protected, unprotected -------------------
from commercial.bill_model import select_slab_table  # noqa: E402
from commercial.financial_analysis import TARIFF_PATH, load_json  # noqa: E402

REAL_WITH_ADJ = load_json(TARIFF_PATH)
# Rate tests check Annex-C alone, so the monthly adjustments are switched off here.
REAL = {**REAL_WITH_ADJ, "adjustments": {}}


def test_unprotected_single_rate_from_annex_c():
    assert energy_charge_pkr(150, REAL) == round(150 * 28.91, 2)
    assert energy_charge_pkr(301, REAL) == round(301 * 36.46, 2)
    assert energy_charge_pkr(800, REAL) == round(800 * 47.20, 2)


def test_protected_needs_history_and_200_or_less():
    assert select_slab_table(150, REAL, protected=True)[0] == "protected"
    assert energy_charge_pkr(150, REAL, protected=True) == round(150 * 13.01, 2)
    assert energy_charge_pkr(90, REAL, protected=True) == round(90 * 10.54, 2)
    # Over 200 units this month: protection is lost.
    assert select_slab_table(210, REAL, protected=True)[0] == "unprotected"
    # No 6-month history: unprotected even at 150.
    assert select_slab_table(150, REAL, protected=False)[0] == "unprotected"


def test_lifeline_only_with_small_load():
    assert energy_charge_pkr(40, REAL, sanctioned_load_kw=1.0) == round(40 * 3.95, 2)
    assert energy_charge_pkr(80, REAL, sanctioned_load_kw=1.0) == round(80 * 7.74, 2)
    assert select_slab_table(80, REAL, sanctioned_load_kw=5.0)[0] == "unprotected"
    assert select_slab_table(120, REAL, sanctioned_load_kw=1.0)[0] == "unprotected"


def test_engine_reports_table_and_fixed_charge():
    res = run(monthly_units=150, actual_monthly_bill_pkr=3000, protected_rolling_history=True)
    assert res.tariff_table == "protected" and res.fixed_charge_pkr_per_kw == 300
    res = run(monthly_units=150, actual_monthly_bill_pkr=3000)
    assert res.tariff_table == "unprotected" and res.fixed_charge_pkr_per_kw == 300


def test_protected_question_only_at_200_or_less():
    base = {**DEFAULT_ANSWERS}
    assert "protected_history" in visible_questions({**base, "monthly_units": 180})
    assert "protected_history" not in visible_questions({**base, "monthly_units": 250})
    assert "protected_history" not in visible_questions({**base, "monthly_units": None})


def test_fixed_charge_added_from_sanctioned_load():
    no_tax = dict(include_taxes=False)
    # 150 units unprotected: 150 x 28.91 + 300/kW x 3 kW
    assert estimate_monthly_bill_pkr(150, REAL, sanctioned_load_kw=3, **no_tax) == round(150 * 28.91 + 900, 2)
    # Lifeline has no fixed charge
    assert estimate_monthly_bill_pkr(40, REAL, sanctioned_load_kw=1, **no_tax) == round(40 * 3.95, 2)
    # Unknown load: no fixed charge added
    assert estimate_monthly_bill_pkr(150, REAL, **no_tax) == round(150 * 28.91, 2)


def test_sanctioned_load_question_always_asked_for_homes():
    assert "sanctioned_load_kw" in visible_questions({**DEFAULT_ANSWERS, "monthly_units": 400})


def test_fuel_and_quarterly_adjustments():
    cfg = {**REAL, "adjustments": {"fca_pkr_per_kwh": 2.0, "quarterly_pkr_per_kwh": -0.5,
                                   "fca_exempt_tables": ["lifeline"], "quarterly_exempt_tables": ["lifeline"]}}
    no_tax = dict(include_taxes=False)
    # Unprotected 150 units: 150 x 28.91 + 150 x (2.0 - 0.5)
    assert estimate_monthly_bill_pkr(150, cfg, **no_tax) == round(150 * 28.91 + 150 * 1.5, 2)
    # Lifeline is exempt
    assert estimate_monthly_bill_pkr(40, cfg, sanctioned_load_kw=1, **no_tax) == round(40 * 3.95, 2)
    # Business: added per unit before taxes
    from commercial.business_bill import SHOP, estimate_business_bill
    b = estimate_business_bill(800, SHOP, 3, cfg, tariff="A2_small", include_taxes=False)
    assert b.total_pkr == round(800 * 37.44 + 1000 + 800 * 1.5, 2)
    # Not filled in: nothing added
    assert estimate_monthly_bill_pkr(150, REAL, **no_tax) == round(150 * 28.91, 2)


def test_december_2026_adjustments_from_nepra():
    adj = REAL_WITH_ADJ["adjustments"]
    assert adj["fca_pkr_per_kwh"] == 2.86 and adj["quarterly_pkr_per_kwh"] == 1.1948
    no_tax = dict(include_taxes=False)
    # Unprotected 150 units: both apply
    assert estimate_monthly_bill_pkr(150, REAL_WITH_ADJ, **no_tax) == round(150 * (28.91 + 2.86 + 1.1948), 2)
    # Lifeline: FCA order lists no exemption; quarterly SRO exempts lifeline
    assert estimate_monthly_bill_pkr(40, REAL_WITH_ADJ, sanctioned_load_kw=1, **no_tax) == round(40 * (3.95 + 2.86), 2)


def test_prepaid_has_no_quarterly_adjustment():
    no_tax = dict(include_taxes=False)
    normal = estimate_monthly_bill_pkr(150, REAL_WITH_ADJ, **no_tax)
    prepaid = estimate_monthly_bill_pkr(150, REAL_WITH_ADJ, prepaid=True, **no_tax)
    assert round(normal - prepaid, 2) == round(150 * 1.1948, 2)
    res = run(monthly_units=300, prepaid_meter=True, actual_monthly_bill_pkr=12000)
    assert any("Prepaid meters have their own NEPRA rate schedule" in w for w in res.warnings)


def test_incremental_package_units():
    from commercial.business_bill import FACTORY, SHOP, estimate_business_bill
    base = dict(tariff="B-1", has_tou_meter=False, include_taxes=False)
    b = estimate_business_bill(1000, FACTORY, 10, REAL_WITH_ADJ, incremental_units=200, **base)
    # 800 normal units at B-1 + both adjustments; 200 package units at 25.30 + FCA only; Rs 1,000 fixed
    expected = 800 * (26.23 + 2.86 + 1.1948) + 200 * (25.30 + 2.86) + 1000
    assert b.total_pkr == round(expected, 2)
    # More package units than total is capped; shops cannot use the package
    assert estimate_business_bill(100, FACTORY, 10, REAL_WITH_ADJ, incremental_units=500, **base).total_pkr == round(
        100 * (25.30 + 2.86) + 1000, 2)
    s = estimate_business_bill(800, SHOP, 3, REAL_WITH_ADJ, tariff="A2_small", incremental_units=200,
                               include_taxes=False)
    assert s.total_pkr == round(800 * (37.44 + 2.86 + 1.1948) + 1000, 2)
    res = evaluate_household_pathway({"category": "Factory / Warehouse (Industrial)", "monthly_units": 1000,
                                      "sanctioned_load_kw": 10, "business_tariff": "B-1",
                                      "has_tou_meter": False, "incremental_units": 200})
    assert any("200 units are charged at the incremental package rate of PKR 25.30" in w for w in res.why_this_path)


# --- review round 1 regressions ----------------------------------------------
def test_r1_stale_home_tou_answer_is_ignored_below_5kw():
    res = run(monthly_units=80, sanctioned_load_kw=1, has_tou_meter=True, peak_units=20, off_peak_units=60,
              actual_monthly_bill_pkr=1000)
    assert res.tariff_table == "lifeline"
    assert not any(d.startswith("Peak hours cost") for d in res.do_now)


def test_r1_tariff_from_other_category_counts_as_missing():
    res = evaluate_household_pathway({"category": "Shop / Office (Commercial)", "monthly_units": 1000,
                                      "sanctioned_load_kw": 50, "business_tariff": "B-2"})
    assert res.modelled_bill_pkr is None and "business_tariff" in res.missing_inputs
    q = visible_questions({"category": "Shop / Office (Commercial)", "business_tariff": "B-2",
                           "has_tou_meter": True})
    assert "has_tou_meter" not in q and "tou_units" not in q


def test_r1_tou_units_decide_the_month_total():
    from commercial.business_bill import FACTORY, estimate_business_bill
    a = estimate_business_bill(1000, FACTORY, 50, REAL_WITH_ADJ, tariff="B-2", has_tou_meter=True,
                               peak_units=300, off_peak_units=700)
    b = estimate_business_bill(2000, FACTORY, 50, REAL_WITH_ADJ, tariff="B-2", has_tou_meter=True,
                               peak_units=300, off_peak_units=700)
    assert a.total_pkr == b.total_pkr == 111421.56


def test_r1_b2_to_b4_can_be_flat():
    res = evaluate_household_pathway({"category": "Factory / Warehouse (Industrial)", "monthly_units": 1000,
                                      "sanctioned_load_kw": 50, "business_tariff": "B-2", "has_tou_meter": False})
    # (1000 x 26.16 + 1,250 x 50 + 1000 x 4.0548) x 1.195
    assert res.modelled_bill_pkr == round((1000 * 26.16 + 62500 + 1000 * ADJ) * 1.195, 2) == 110794.19
    assert "has_tou_meter" in visible_questions({"category": "Factory / Warehouse (Industrial)",
                                                 "business_tariff": "B-3"})
    assert "has_tou_meter" not in visible_questions({"category": "Factory / Warehouse (Industrial)",
                                                     "business_tariff": "B-5"})


# --- review round 2 regressions ----------------------------------------------
def test_r2_home_tou_uses_peak_plus_off_peak_everywhere():
    a = run(monthly_units=400, sanctioned_load_kw=6, has_tou_meter=True, peak_units=100, off_peak_units=300,
            actual_monthly_bill_pkr=20000)
    b = run(monthly_units=800, sanctioned_load_kw=6, has_tou_meter=True, peak_units=100, off_peak_units=300,
            actual_monthly_bill_pkr=20000)
    assert a.daily_kwh == b.daily_kwh and a.indicative_pv_kw == b.indicative_pv_kw
    assert a.bill_reconciliation.model_reconstructed_bill_pkr == b.bill_reconciliation.model_reconstructed_bill_pkr
