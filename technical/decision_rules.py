"""Deterministic household recommendation engine with explanations and counterfactuals."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from technical.battery_assessment import nominal_battery_kwh
from technical.load_calculations import average_daily_kwh
from technical.solar_assessment import preliminary_pv_kw


@dataclass
class DecisionOutput:
    pathway: str
    headline: str
    confidence: str
    daily_kwh: float = 0.0
    indicative_pv_kw: float = 0.0
    indicative_battery_kwh: float = 0.0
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
            headline="Commercial / industrial mode is outside the v1 household MVP",
            confidence="Low (Scope Boundary)",
            why_this_path=[
                "Version 1 focuses on household decision support rather than business demand/PF billing."
            ],
            counterfactuals=["Select Home / Apartment to run the v1 household decision guide."],
            warnings=[
                "Do not apply household sizing or slab assumptions to commercial or industrial connections."
            ],
            do_now=["Record peak operating hours and request a qualified demand/PF audit."],
            verify_next=["Official utility tariff schedule, MDI/PF readings, and licensed contractor quote."],
        )

    units = answers.get("monthly_units")
    outage_hours = max(0.0, float(answers.get("outage_hours") or 0.0))
    night_outage = bool(answers.get("night_outage", outage_hours >= 3))
    roof_ok = bool(answers.get("roof_suitable", False))
    wants_backup = bool(answers.get("wants_backup", outage_hours > 0))

    missing: list[str] = []
    if units in (None, ""):
        missing.append("monthly_units")
    if answers.get("roof_suitable") is None:
        missing.append("roof_suitable")

    daily_kwh = round(average_daily_kwh(units), 2)
    pv_kw = preliminary_pv_kw(daily_kwh) if roof_ok else 0.0
    essential_kw = 0.45 if wants_backup else 0.0
    battery_kwh = (
        nominal_battery_kwh(essential_kw, outage_hours if night_outage else min(outage_hours, 2.0))
        if wants_backup
        else 0.0
    )

    confidence = "Low (Missing Inputs)" if missing else "Indicative"
    why: list[str] = []
    counterfactuals: list[str] = []
    warnings: list[str] = []
    do_now: list[str] = [
        "Audit high-draw appliances, standby loads, and fan/lighting schedules.",
        "Track 6-month unit history if you are near the 200-unit protected-slab threshold.",
    ]
    verify_next: list[str] = [
        "Confirm current K-Electric tariff terms, roof condition, and shading on site."
    ]

    units_val = float(units or 0)
    if not bool(answers.get("is_ke_consumer", True)):
        warnings.append(
            "Non-KE utility selected: tariff notes use K-Electric assumptions and need local verification."
        )

    if not roof_ok:
        pathway = "Efficiency First"
        headline = "Start with efficiency — rooftop solar is not recommended right now"
        why.append("Roof access, permission, or shading is not suitable for a default rooftop PV plan.")
        counterfactuals.append("Written roof permission and an unshaded area would unlock a solar check.")
        if wants_backup:
            counterfactuals.append(
                "If outages persist, review compact or apartment-approved backup with an electrician."
            )
    elif units_val < 220 and not wants_backup:
        pathway = "Efficiency First"
        headline = "Efficiency first — solar is optional at your current usage"
        why.append("Low/moderate consumption and no backup requirement keep upfront solar economics weak.")
        counterfactuals.append(
            "Sustained higher usage or adding major cooling/daytime loads could shift to Solar Assessment."
        )
    elif wants_backup and (night_outage or outage_hours >= 3):
        pathway = "Solar + Battery Review"
        headline = "Assess hybrid solar + battery backup"
        why.append("Roof appears usable and you need continuity during evening/night or multi-hour outages.")
        why.append("Grid-tied solar alone does not generate power at night.")
        counterfactuals.append("Dropping night-backup needs would shift this to a grid-tied Solar Assessment.")
        warnings.append(
            "Conventional grid-tied inverters shut down during outages unless designed for backup."
        )
        verify_next.append("Essential load surge/continuous kW, usable battery kWh, and at least 3 itemized quotes.")
    else:
        pathway = "Solar Assessment"
        headline = "Assess grid-connected solar feasibility"
        why.append("Roof appears suitable and bill reduction is the primary goal.")
        counterfactuals.append("Adding frequent night outages would require reviewing battery/hybrid trade-offs.")
        warnings.append("Grid-tied solar alone does not guarantee outage backup.")
        verify_next.append("Current interconnection/settlement rules and 3 comparable installer quotes.")

    if missing:
        warnings.append(f"Missing inputs ({', '.join(missing)}): treat sizing as preliminary.")

    return DecisionOutput(
        pathway=pathway,
        headline=headline,
        confidence=confidence,
        daily_kwh=daily_kwh,
        indicative_pv_kw=pv_kw,
        indicative_battery_kwh=battery_kwh,
        why_this_path=why,
        counterfactuals=counterfactuals,
        missing_inputs=missing,
        warnings=warnings,
        do_now=do_now,
        verify_next=verify_next,
    )
