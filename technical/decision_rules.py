"""Deterministic household recommendation engine with explanations and counterfactuals."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from functools import lru_cache

from commercial.bill_model import estimate_monthly_bill_pkr
from commercial.bill_reconciliation import BillReconciliationResult, reconcile_actual_bill
from commercial.financial_analysis import TARIFF_PATH, load_json
from technical.appliance_advice import ApplianceTip, build_critical_appliances, load_catalog, rank_savings
from technical.battery_assessment import nominal_battery_kwh
from technical.load_calculations import (
    CriticalAppliance,
    aggregate_critical_load,
    average_daily_kwh,
    direct_use_fraction,
)
from technical.solar_assessment import preliminary_pv_kw, roof_capacity_limit_kw


GENERIC_APPLIANCE_LINE = (
    "Check which appliances use the most power: ACs, fridges, geysers and anything left on standby. "
    "Review fan and light timings."
)
MISSING_LABELS = {"monthly_units": "monthly units", "roof_suitable": "roof suitability"}

# Units either side of the protected-slab threshold that trigger a "near the line" notice.
PROTECTED_NEAR_BAND_UNITS = 20


@lru_cache(maxsize=1)
def _tariff_cfg() -> dict[str, Any]:
    try:
        return load_json(TARIFF_PATH)
    except (OSError, ValueError):
        return {}


@dataclass
class DecisionOutput:
    pathway: str
    headline: str
    confidence: str
    daily_kwh: float = 0.0
    indicative_pv_kw: float = 0.0
    indicative_battery_kwh: float = 0.0
    roof_limit_kw: float | None = None
    direct_use_ratio: float = 0.60
    essential_surge_kw: float = 0.0
    appliance_tips: list[ApplianceTip] = field(default_factory=list)
    saving_units_total: int = 0
    saving_pkr: float | None = None
    bill_reconciliation: BillReconciliationResult | None = None
    why_this_path: list[str] = field(default_factory=list)
    counterfactuals: list[str] = field(default_factory=list)
    missing_inputs: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    do_now: list[str] = field(default_factory=list)
    verify_next: list[str] = field(default_factory=list)


def evaluate_household_pathway(answers: dict[str, Any]) -> DecisionOutput:
    category = answers.get("category", "Home / Apartment")
    if category != "Home / Apartment":
        return DecisionOutput(
            pathway="Energy Management (Future Scope)",
            headline="Business connections are coming later; this guide is for homes right now",
            confidence="Low (Scope Boundary)",
            why_this_path=[
                "This guide covers homes only for now. Shops, offices and factories are billed differently (demand and power factor charges)."
            ],
            counterfactuals=["Choose Home / Apartment to get a household recommendation."],
            warnings=[
                "Do not use home sizing or home unit rates for a shop, office or factory connection."
            ],
            do_now=["Note when your business uses the most power and ask a qualified engineer for an energy audit."],
            verify_next=["Official tariff schedule, your meter's peak demand and power factor readings, and a licensed contractor's quote."],
        )

    units = answers.get("monthly_units")
    outage_hours = max(0.0, float(answers.get("outage_hours") or 0.0))
    night_outage = bool(answers.get("night_outage", outage_hours >= 3))
    roof_ok = bool(answers.get("roof_suitable", False))
    wants_backup = bool(answers.get("wants_backup", outage_hours > 0))

    missing: list[str] = []
    try:
        units_ok = units not in (None, "") and float(units) > 0
    except (TypeError, ValueError):
        units_ok = False
    if not units_ok:
        missing.append("monthly_units")
    if answers.get("roof_suitable") is None:
        missing.append("roof_suitable")

    rough_units = bool(answers.get("units_range")) and units_ok
    daily_kwh = round(average_daily_kwh(units if units_ok else None), 2)
    profile_name = str(answers.get("load_profile") or "Mixed daytime and evening use")
    custom_direct = answers.get("custom_direct_use_percent")
    direct_ratio = direct_use_fraction(
        profile_name,
        float(custom_direct) if custom_direct not in (None, "") else None,
    )

    roof_area_m2 = answers.get("roof_area_m2")
    usable_roof_pct = answers.get("usable_roof_percent", 80.0)
    roof_limit_kw = roof_capacity_limit_kw(
        float(roof_area_m2) if roof_area_m2 not in (None, "") else None,
        float(usable_roof_pct) if usable_roof_pct not in (None, "") else None,
    )

    cfg = _tariff_cfg()
    raw_pv_kw = (
        preliminary_pv_kw(
            daily_kwh,
            peak_sun_hours=float(cfg.get("peak_sun_hours_default", 4.5)),
            derate_factor=float(cfg.get("system_derate_default", 0.78)),
        )
        if roof_ok
        else 0.0
    )
    if roof_limit_kw is not None and raw_pv_kw > roof_limit_kw:
        pv_kw = round(roof_limit_kw, 2)
    else:
        pv_kw = raw_pv_kw

    catalog = load_catalog()
    backup_ids = [a for a in (answers.get("backup_appliances") or []) if a in catalog]
    battery_is_guess = False
    appliances_raw = answers.get("critical_appliances")
    if not appliances_raw and wants_backup and backup_ids:
        appliances_raw = build_critical_appliances(backup_ids)
    if appliances_raw:
        appliances = [
            item if isinstance(item, CriticalAppliance) else CriticalAppliance(**item)
            for item in appliances_raw
        ]
        cont_kw, surge_kw, req_hours = aggregate_critical_load(appliances)
        essential_kw = cont_kw if cont_kw > 0 else (0.45 if wants_backup else 0.0)
        backup_hrs = req_hours if req_hours > 0 else (outage_hours if night_outage else min(outage_hours, 2.0))
    else:
        surge_kw = 0.90 if wants_backup else 0.0
        essential_kw = 0.45 if wants_backup else 0.0
        backup_hrs = outage_hours if night_outage else min(outage_hours, 2.0)
        battery_is_guess = wants_backup

    battery_kwh = (
        nominal_battery_kwh(
            essential_kw,
            backup_hrs,
            reserve_percent=answers.get("battery_reserve_percent"),
            minimum_soc_percent=answers.get("battery_min_soc_percent"),
            expected_soc_percent=answers.get("battery_expected_soc_percent"),
            temperature_derating_percent=float(answers.get("battery_temp_derating_percent") or 0.0),
        )
        if wants_backup
        else 0.0
    )

    recon: BillReconciliationResult | None = None
    actual_bill = answers.get("actual_monthly_bill_pkr")
    modelled_bill = answers.get("modelled_monthly_bill_pkr")
    bill_check_skipped = False
    bill_check_rough = False
    if actual_bill not in (None, "") and float(actual_bill) > 0:
        if modelled_bill in (None, "") and units_ok and not rough_units:
            modelled_bill = estimate_monthly_bill_pkr(float(units), cfg, category)
        if modelled_bill not in (None, ""):
            recon = reconcile_actual_bill(
                float(actual_bill),
                float(modelled_bill),
                warning_threshold_percent=float(cfg.get("bill_reconciliation_warning_threshold_percent", 15.0)),
            )
        elif rough_units:
            bill_check_rough = True
        else:
            bill_check_skipped = True

    base_conf = "Low (Missing Inputs)" if missing else "Indicative"
    confidence = "Low (Bill Gap)" if (recon and recon.material_gap and not missing) else base_conf
    if confidence == "Indicative" and rough_units:
        confidence = "Low (Rough Units)"

    why: list[str] = []
    counterfactuals: list[str] = []
    warnings: list[str] = []
    do_now: list[str] = [
        GENERIC_APPLIANCE_LINE,
        "Watch your monthly units for 6 months, especially if you are close to 200 units (the protected limit).",
    ]
    verify_next: list[str] = [
        "Confirm current K-Electric rates, your roof condition and shading with a site visit."
    ]

    units_val = float(units or 0)
    if not bool(answers.get("is_ke_consumer", True)):
        warnings.append(
            "Non-KE utility: the rates used here are K-Electric's, so check them with your own provider."
        )

    if roof_limit_kw is not None and raw_pv_kw > roof_limit_kw:
        warnings.append(
            f"Panel size capped to {roof_limit_kw:.2f} kW to fit your roof (the estimate was {raw_pv_kw:.2f} kW)."
        )

    if recon and recon.material_gap:
        warnings.append(recon.warning)
    if bill_check_skipped:
        warnings.append(
            "Bill comparison skipped: verified tariff rates are not loaded yet, so your bill was not checked."
        )

    if bill_check_rough:
        warnings.append("Bill comparison skipped because your units are a rough estimate.")
    if rough_units:
        warnings.append(
            "Your monthly units are a rough estimate from the range you picked, so treat the sizing as preliminary."
        )
        do_now.insert(0, "Find the units on your latest bill and update your answer for a firmer result.")
    if battery_is_guess and battery_kwh > 0:
        warnings.append(
            "Battery size uses a typical guess for must-have appliances because none were chosen."
        )
    if wants_backup and "ac" in backup_ids:
        warnings.append(
            "Running an AC on battery needs a much larger and costlier system. "
            "Backing up only the essentials is usually more affordable."
        )

    threshold = float(cfg.get("protected_unit_threshold", 200))
    if units_ok and not rough_units and abs(units_val - threshold) <= PROTECTED_NEAR_BAND_UNITS:
        warnings.append(
            f"You used about {units_val:.0f} units, close to the {threshold:.0f} unit protected threshold. "
            "A few extra units can change how your bill is treated, so check the rule against your bill history."
        )
        do_now.insert(0, f"Try to stay under {threshold:.0f} units: look at ACs, fridges and fans first.")

    if not roof_ok:
        pathway = "Efficiency First"
        headline = "Start by saving energy: rooftop solar is not a good fit right now"
        why.append("Your roof is not available, approved or unshaded enough for a standard rooftop solar plan.")
        counterfactuals.append("Written permission and an unshaded roof area would let us check solar for you.")
        if wants_backup:
            counterfactuals.append(
                "If power cuts continue, ask an electrician about a small battery backup that suits your building."
            )
    elif units_val < 220 and not wants_backup:
        pathway = "Efficiency First"
        headline = "Saving energy comes first: solar is optional at your current usage"
        why.append("Your usage is low to moderate and you do not need backup, so solar would take a long time to pay for itself.")
        counterfactuals.append(
            "Higher usage, or adding big cooling or daytime loads, could make solar worth checking."
        )
    elif wants_backup and (night_outage or outage_hours >= 3):
        pathway = "Solar + Battery Review"
        headline = "Check solar with battery backup"
        why.append("Your roof looks usable and you need power during evenings, nights or long cuts.")
        why.append("Solar panels alone make no power at night.")
        counterfactuals.append("If you do not need night backup, a simpler solar only setup (no battery) could work.")
        warnings.append(
            "Standard solar inverters shut down during outages unless they are designed for backup."
        )
        verify_next.append("How much power your must-have appliances need, usable battery size, and at least 3 itemized quotes.")
    else:
        pathway = "Solar Assessment"
        headline = "Check if rooftop solar suits your home"
        why.append("Your roof looks suitable and cutting your bill is your main goal.")
        counterfactuals.append("If you often have night time power cuts, a battery would also need to be considered.")
        warnings.append("Solar panels without a battery do not keep your power on during a cut.")
        verify_next.append("Current rules for connecting to the grid and being paid for extra power, and 3 comparable installer quotes.")

    tips = rank_savings(answers.get("main_appliances") or [], units_val if units_ok else None)
    saving_units_total = sum(tip.saving_units for tip in tips)
    if tips and GENERIC_APPLIANCE_LINE in do_now:
        do_now.remove(GENERIC_APPLIANCE_LINE)  # specific tips replace the generic advice
    saving_pkr: float | None = None
    if tips and units_ok and saving_units_total > 0:
        before = estimate_monthly_bill_pkr(units_val, cfg, category)
        after = estimate_monthly_bill_pkr(max(units_val - saving_units_total, 1.0), cfg, category)
        if before is not None and after is not None and before > after:
            saving_pkr = round(before - after, -2)

    if missing:
        names = ", ".join(MISSING_LABELS.get(m, m) for m in missing)
        warnings.append(f"Missing inputs ({names}): treat sizing as preliminary.")

    return DecisionOutput(
        pathway=pathway,
        headline=headline,
        confidence=confidence,
        daily_kwh=daily_kwh,
        indicative_pv_kw=pv_kw,
        indicative_battery_kwh=battery_kwh,
        roof_limit_kw=roof_limit_kw,
        direct_use_ratio=direct_ratio,
        essential_surge_kw=round(surge_kw, 3),
        appliance_tips=tips,
        saving_units_total=saving_units_total,
        saving_pkr=saving_pkr,
        bill_reconciliation=recon,
        why_this_path=why,
        counterfactuals=counterfactuals,
        missing_inputs=missing,
        warnings=warnings,
        do_now=do_now,
        verify_next=verify_next,
    )
