"""Compare user-entered monthly bills against modeled baseline bills."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class BillReconciliationResult:
    actual_bill_entered_pkr: float
    model_reconstructed_bill_pkr: float
    bill_reconstruction_gap_pkr: float
    bill_reconstruction_gap_percent: float
    warning_threshold_percent: float
    material_gap: bool
    warning: str
    financial_confidence: str


def reconcile_actual_bill(
    actual_monthly_bill_pkr: float,
    modelled_monthly_bill_pkr: float,
    *,
    warning_threshold_percent: float = 15.0,
    base_confidence: str = "Indicative",
) -> BillReconciliationResult:
    actual = max(0.0, float(actual_monthly_bill_pkr))
    modelled = max(0.0, float(modelled_monthly_bill_pkr))
    gap = actual - modelled
    gap_percent = (gap / actual * 100.0) if actual > 0 else 0.0
    threshold = max(0.0, float(warning_threshold_percent))
    material = abs(gap_percent) > threshold

    warning = (
        "The modeled baseline bill diverges materially from your actual bill. "
        "Check fixed charges, taxes/surcharges, ToU rates, demand charges, or unit history "
        "before relying on payback estimates."
        if material
        else "The modeled baseline bill is within the configured reconciliation tolerance."
    )
    return BillReconciliationResult(
        actual_bill_entered_pkr=round(actual, 2),
        model_reconstructed_bill_pkr=round(modelled, 2),
        bill_reconstruction_gap_pkr=round(gap, 2),
        bill_reconstruction_gap_percent=round(gap_percent, 2),
        warning_threshold_percent=threshold,
        material_gap=material,
        warning=warning,
        financial_confidence="Low" if material else base_confidence,
    )
