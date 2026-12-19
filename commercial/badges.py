"""Inline unit, source-date, and confidence badge helpers."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Literal

BadgeKind = Literal["verified_quote", "estimate", "missing_input", "stale_data"]


@dataclass(frozen=True)
class MetricBadge:
    label: str
    value_text: str
    unit: str
    kind: BadgeKind
    source_date: str | None = None

    def inline_text(self) -> str:
        tag_map = {
            "verified_quote": "Verified quote",
            "estimate": "Estimate",
            "missing_input": "Missing input",
            "stale_data": "Outdated source",
        }
        parts = [f"{self.label}: {self.value_text} {self.unit}".strip(), f"[{tag_map[self.kind]}]"]
        if self.source_date:
            parts.append(f"(as of {self.source_date})")
        return " ".join(parts)


def is_stale(source_date_iso: str | None, max_age_days: int = 90, today: date | None = None) -> bool:
    if not source_date_iso:
        return True
    try:
        parsed = date.fromisoformat(source_date_iso)
    except ValueError:
        return True
    ref = today or date.today()
    return (ref - parsed).days > max_age_days


def format_metric_badge(
    label: str,
    value: float | int | None,
    unit: str,
    *,
    is_quote: bool = False,
    is_missing: bool = False,
    source_date: str | None = None,
    max_age_days: int = 90,
    today: date | None = None,
    needs_source: bool = True,
) -> MetricBadge:
    """needs_source=False is for figures worked out from the user's own answers
    (like daily use), which have no outside source that can go out of date."""
    if is_missing or value is None:
        return MetricBadge(label=label, value_text="Not provided", unit=unit, kind="missing_input")

    formatted = f"{value:,.0f}" if isinstance(value, int) or abs(value) >= 100 else f"{value:,.2f}"
    if needs_source and is_stale(source_date, max_age_days=max_age_days, today=today):
        kind: BadgeKind = "stale_data"
    elif is_quote:
        kind = "verified_quote"
    else:
        kind = "estimate"

    return MetricBadge(
        label=label,
        value_text=formatted,
        unit=unit,
        kind=kind,
        source_date=source_date,
    )


def _short_pkr(value: float, as_lakh: bool, as_crore: bool = False) -> str:
    if as_crore:
        return f"{value / 10_000_000:.1f}"
    return f"{value / 100_000:.1f}" if as_lakh else f"{value:,.0f}"


def format_range_badge(
    label: str,
    low: float | None,
    high: float | None,
    unit: str,
    *,
    joiner: str = "to",
    is_quote: bool = False,
    source_date: str | None = None,
    max_age_days: int = 90,
    today: date | None = None,
) -> MetricBadge:
    """Badge for a low to high range. 1 lakh or more is shown in lakh, and
    1 crore (100 lakh) or more in crore, so large factory figures still fit."""
    if low is None or high is None:
        return MetricBadge(label=label, value_text="Not provided", unit=unit, kind="missing_input")
    low, high = min(low, high), max(low, high)
    use_crore = low >= 10_000_000
    use_lakh = low >= 100_000 and not use_crore
    suffix = " crore" if use_crore else (" lakh" if use_lakh else "")
    text = (
        f"{_short_pkr(low, use_lakh, use_crore)} {joiner} {_short_pkr(high, use_lakh, use_crore)}" + suffix
    )
    if is_stale(source_date, max_age_days=max_age_days, today=today):
        kind: BadgeKind = "stale_data"
    elif is_quote:
        kind = "verified_quote"
    else:
        kind = "estimate"
    return MetricBadge(label=label, value_text=text, unit=unit, kind=kind, source_date=source_date)
