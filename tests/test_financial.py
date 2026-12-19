from datetime import date
from commercial.badges import format_metric_badge, is_stale
from commercial.bill_reconciliation import reconcile_actual_bill
from commercial.financial_analysis import estimate_capex_pkr, safe_ratio, simple_payback_years


def test_staleness_and_badges():
    assert is_stale("2026-12-01", max_age_days=90, today=date(2026, 12, 19)) is False
    assert is_stale("2026-01-01", max_age_days=90, today=date(2026, 12, 19)) is True
    b = format_metric_badge("CAPEX", 500000, "PKR", is_quote=True, source_date="2026-12-01", today=date(2026, 12, 19))
    assert b.kind == "verified_quote"


def test_payback_guards_zero_and_safe_ratio():
    assert simple_payback_years(0, 50000) is None
    assert simple_payback_years(500000, 0) is None
    assert safe_ratio(100, 0) is None
    assert safe_ratio(100, 200) == 0.5
    assert estimate_capex_pkr(5, 3, {"pv_installed_pkr_per_kw_range": {"base": 100000}, "battery_pkr_per_kwh_range": {"base": 50000}}) == 650000


def test_bill_reconciliation_flags_material_gap():
    ok = reconcile_actual_bill(10000, 9500, warning_threshold_percent=15.0)
    assert ok.material_gap is False
    assert ok.financial_confidence == "Indicative"

    bad = reconcile_actual_bill(15000, 10000, warning_threshold_percent=15.0)
    assert bad.material_gap is True
    assert bad.financial_confidence == "Low"
