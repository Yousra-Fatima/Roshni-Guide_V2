"""Appliance advice, must-have battery sizing, and the rough-units shortcut."""
import pytest

from technical import decision_rules
from technical.appliance_advice import (
    backup_options,
    build_critical_appliances,
    default_backup_ids,
    load_catalog,
    rank_savings,
    savings_options,
)
from technical.decision_rules import evaluate_household_pathway
from technical.load_calculations import aggregate_critical_load
from technical.quiz_inputs import UNIT_RANGES, visible_questions
from ui import i18n

HOME = {
    "is_ke_consumer": True,
    "category": "Home / Apartment",
    "monthly_units": 400,
    "outage_hours": 4,
    "night_outage": True,
    "wants_backup": True,
    "roof_suitable": True,
}
SLABS = {
    "slab_mode": "progressive",
    "residential_slabs": [
        {"upto_kwh": 100, "rate_pkr_kwh": 10.0},
        {"upto_kwh": 200, "rate_pkr_kwh": 20.0},
        {"upto_kwh": None, "rate_pkr_kwh": 30.0},
    ],
    "electricity_duty_rate": {"Home / Apartment": 0.0},
    "gst_rate": 0.0,
}


def run(**overrides):
    return evaluate_household_pathway({**HOME, **overrides})


# ---- battery from must-have appliances -------------------------------------
def test_default_essentials_size_the_battery_from_real_loads():
    res = run(backup_appliances=default_backup_ids())
    kw, _, _ = aggregate_critical_load(build_critical_appliances(default_backup_ids()))
    assert res.indicative_battery_kwh == pytest.approx(kw * 4 / 0.72, abs=0.05)
    assert not any("typical guess" in w for w in res.warnings)


def test_no_appliances_chosen_falls_back_with_an_honest_warning():
    for answer in (None, []):
        res = run(backup_appliances=answer)
        assert res.indicative_battery_kwh == pytest.approx(0.45 * 4 / 0.72, abs=0.05)
        assert any("typical guess" in w for w in res.warnings)


def test_ac_on_backup_means_bigger_battery_and_a_warning():
    base = run(backup_appliances=default_backup_ids())
    with_ac = run(backup_appliances=[*default_backup_ids(), "ac"])
    assert with_ac.indicative_battery_kwh > 3 * base.indicative_battery_kwh
    assert any("AC on battery" in w for w in with_ac.warnings)


def test_backup_appliances_ignored_when_backup_not_wanted():
    res = run(wants_backup=False, backup_appliances=["ac"])
    assert res.indicative_battery_kwh == 0.0
    assert not any("AC on battery" in w for w in res.warnings)


def test_unknown_appliance_ids_are_ignored():
    res = run(backup_appliances=["not_real"])
    assert any("typical guess" in w for w in res.warnings)


# ---- savings tips -----------------------------------------------------------
def test_tips_are_ranked_by_saving_and_capped():
    tips = rank_savings(savings_options(), 600)
    assert 0 < len(tips) <= 5
    assert [t.saving_units for t in tips] == sorted((t.saving_units for t in tips), reverse=True)


def test_tips_never_claim_more_than_the_bill_contains():
    chosen = ["ac", "geyser", "fans", "fridge", "lights_old", "ups", "pump"]
    for units in (100, 150, 300):
        tips = rank_savings(chosen, units, max_tips=20)
        assert sum(t.typical_units for t in tips) <= units * 0.85 + 10  # rounding slack


def test_non_savings_ids_give_no_tips():
    assert rank_savings(["router", "tv", "lights_led", "nope"], 300) == []
    assert rank_savings([], 300) == []


def test_engine_reports_tips_and_pkr_only_when_slabs_exist(monkeypatch):
    # With no slabs loaded, the engine must not show rupee savings.
    monkeypatch.setattr(decision_rules, "_tariff_cfg", lambda: {**SLABS, "residential_slabs": []})
    res = run(main_appliances=["ac", "geyser"], monthly_units=500)
    assert res.appliance_tips and res.saving_units_total > 0
    assert res.saving_pkr is None

    monkeypatch.setattr(decision_rules, "_tariff_cfg", lambda: dict(SLABS))
    priced = run(main_appliances=["ac", "geyser"], monthly_units=500)
    assert priced.saving_pkr and priced.saving_pkr > 0


def test_no_main_appliances_means_no_tips():
    res = run(main_appliances=[])
    assert res.appliance_tips == [] and res.saving_units_total == 0


# ---- rough units shortcut -----------------------------------------------------
def test_rough_units_lowers_confidence_and_explains_why():
    res = run(monthly_units=UNIT_RANGES["200_400"], units_range="200_400")
    assert res.confidence == "Low (Rough Units)"
    assert any("rough estimate" in w for w in res.warnings)
    assert res.do_now[0].startswith("Find the units")


def test_rough_units_never_trigger_the_protected_line_or_a_bill_check(monkeypatch):
    monkeypatch.setattr(decision_rules, "_tariff_cfg", lambda: dict(SLABS))
    res = run(monthly_units=200, units_range="200_400", actual_monthly_bill_pkr=15000)
    assert res.bill_reconciliation is None
    assert any("rough estimate" in w and "Bill comparison skipped" in w for w in res.warnings)
    assert not any("protected threshold" in w for w in res.warnings)


def test_exact_units_keep_normal_behaviour():
    res = run(monthly_units=195, units_range=None)
    assert res.confidence == "Indicative"
    assert any("protected threshold" in w for w in res.warnings)


# ---- data and wording stay in sync -------------------------------------------
def test_every_catalog_item_has_both_languages_and_tips_where_needed():
    for appliance_id, entry in load_catalog().items():
        assert appliance_id in i18n.APPLIANCES, appliance_id
        en_name, ur_name, en_tip, ur_tip = i18n.APPLIANCES[appliance_id]
        assert en_name and ur_name
        if entry.get("savings_option"):
            assert en_tip and ur_tip, f"missing tip text for {appliance_id}"
            assert float(entry["typical_savings_percent"]) > 0


def test_every_unit_range_has_a_label_in_both_languages():
    for key in UNIT_RANGES:
        assert i18n.t(f"range_{key}", "English") != i18n.t(f"range_{key}", i18n.ROMAN_URDU)


def test_backup_question_only_appears_when_backup_is_wanted():
    yes = visible_questions({"category": "Home / Apartment", "roof_suitable": True, "wants_backup": True})
    no = visible_questions({"category": "Home / Apartment", "roof_suitable": True, "wants_backup": False})
    assert "backup_appliances" in yes and "backup_appliances" not in no
    assert "main_appliances" in yes and "main_appliances" in no
    assert yes.index("backup_appliances") == yes.index("wants_backup") + 1


def test_catalog_options_are_consistent():
    assert set(default_backup_ids()) <= set(backup_options())
    assert set(savings_options()).isdisjoint({"router", "tv", "lights_led"})


def test_specific_tips_replace_the_generic_appliance_line():
    assert any(line.startswith("Check which appliances") for line in run().do_now)
    with_tips = run(main_appliances=["ac"])
    assert not any(line.startswith("Check which appliances") for line in with_tips.do_now)
