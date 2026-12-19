from technical.decision_rules import evaluate_household_pathway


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


def test_commercial_future_scope():
    res = evaluate_household_pathway({"category": "Shop / Office (Commercial)"})
    assert "Future Scope" in res.pathway
