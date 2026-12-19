from technical.battery_assessment import nominal_battery_kwh
from technical.decision_rules import evaluate_household_pathway
from technical.energy_balance import MonthlyEnergyRow, ledger_balance_error
from technical.load_calculations import (
    CriticalAppliance,
    aggregate_critical_load,
    direct_use_fraction,
)
from technical.solar_assessment import dc_ac_ratio, roof_capacity_limit_kw


def test_solar_plus_battery_night_outage():
    res = evaluate_household_pathway({
        "is_ke_consumer": True,
        "category": "Home / Apartment",
        "monthly_units": 600,
        "outage_hours": 4,
        "night_outage": True,
        "wants_backup": True,
        "roof_suitable": True,
    })
    assert res.pathway == "Solar + Battery Review"
    assert res.indicative_pv_kw > 0
    assert res.indicative_battery_kwh > 0


def test_efficiency_first_unsuitable_roof():
    res = evaluate_household_pathway({
        "is_ke_consumer": True,
        "category": "Home / Apartment",
        "monthly_units": 185,
        "outage_hours": 2,
        "night_outage": False,
        "wants_backup": False,
        "roof_suitable": False,
    })
    assert res.pathway == "Efficiency First"
    assert res.indicative_pv_kw == 0.0
    assert res.counterfactuals


def test_commercial_bill_check():
    res = evaluate_household_pathway({"category": "Shop / Office (Commercial)", "monthly_units": 500,
                                      "sanctioned_load_kw": 3, "business_tariff": "A2_small"})
    assert res.pathway == "Business Bill Check" and res.modelled_bill_pkr


def test_energy_balance_ledger_zero_error():
    row = MonthlyEnergyRow(
        month="June",
        generation_kwh=500.0,
        load_kwh=600.0,
        direct_solar_use_kwh=300.0,
        battery_charge_input_kwh=100.0,
        battery_to_load_kwh=80.0,
        battery_losses_kwh=10.0,
        change_in_stored_energy_kwh=10.0,
        export_kwh=80.0,
        curtailed_solar_kwh=20.0,
        grid_import_kwh=220.0,
        outage_unserved_energy_kwh=0.0,
    )
    assert ledger_balance_error([row]) == 0.0


def test_single_largest_surge_rule():
    cont_kw, surge_kw, hours = aggregate_critical_load([
        CriticalAppliance("Fridge", running_watts=150, surge_watts=900, required_hours=4),
        CriticalAppliance("Water Pump", running_watts=750, surge_watts=1500, required_hours=1),
        CriticalAppliance("Fan", running_watts=75, surge_watts=75, quantity=2, required_hours=4),
    ])
    assert cont_kw == 1.05
    assert surge_kw == 1.8
    assert hours == 4.0


def test_roof_limit_and_dc_ac_ratio():
    assert roof_capacity_limit_kw(0, 80) is None
    assert roof_capacity_limit_kw(None, 80) is None
    assert roof_capacity_limit_kw(55, 100) == 10.0
    assert dc_ac_ratio(5.0, 0.0) is None
    assert dc_ac_ratio(5.0, 5.0) == 1.0


def test_direct_use_profiles_and_battery_reserve_split():
    assert direct_use_fraction("Mostly evening and night use") == 0.40
    assert direct_use_fraction("Mixed daytime and evening use") == 0.60
    assert direct_use_fraction("Mostly daytime use") == 0.78
    assert direct_use_fraction(custom_percent=55) == 0.55

    base_kwh = nominal_battery_kwh(0.5, 4.0, usable_dod=0.80, roundtrip_efficiency=0.90)
    soc_kwh = nominal_battery_kwh(
        0.5,
        4.0,
        usable_dod=0.80,
        roundtrip_efficiency=0.90,
        reserve_percent=30.0,
        minimum_soc_percent=20.0,
        expected_soc_percent=90.0,
        temperature_derating_percent=10.0,
    )
    assert soc_kwh > base_kwh


def test_decision_engine_roof_cap_and_bill_gap():
    res = evaluate_household_pathway({
        "is_ke_consumer": True,
        "category": "Home / Apartment",
        "monthly_units": 900,
        "outage_hours": 4,
        "night_outage": True,
        "wants_backup": True,
        "roof_suitable": True,
        "roof_area_m2": 22.0,
        "usable_roof_percent": 100.0,
        "load_profile": "Mostly daytime use",
        "actual_monthly_bill_pkr": 45000,
        "modelled_monthly_bill_pkr": 25000,
    })
    assert res.roof_limit_kw == 4.0
    assert res.indicative_pv_kw <= 4.0
    assert res.direct_use_ratio == 0.78
    assert res.bill_reconciliation is not None
    assert res.bill_reconciliation.material_gap is True
    assert res.confidence == "Low (Bill Gap)"
