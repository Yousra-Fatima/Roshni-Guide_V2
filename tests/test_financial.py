from datetime import date
from commercial.badges import format_metric_badge, is_stale
from commercial.financial_analysis import estimate_capex_pkr, simple_payback_years


def test_staleness_and_badges():
    assert is_stale("2026-12-01", max_age_days=90, today=date(2026, 12, 19)) is False
    assert is_stale("2026-01-01", max_age_days=90, today=date(2026, 12, 19)) is True
    b = format_metric_badge("CAPEX", 500000, "PKR", is_quote=True, source_date="2026-12-01", today=date(2026, 12, 19))
    assert b.kind == "verified_quote"


def test_payback_guards_zero():
    assert simple_payback_years(0, 50000) is None
    assert simple_payback_years(500000, 0) is None
    assert estimate_capex_pkr(5, 3, {"pv_installed_pkr_per_kw_range": {"base": 100000}, "battery_pkr_per_kwh_range": {"base": 50000}}) == 650000
