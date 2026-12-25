"""Audit reported service levels against their numerators and denominators."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Mapping, Optional


@dataclass
class AuditFinding:
    sku: str
    severity: str  # "error" or "warning"
    code: str
    message: str


@dataclass
class SkuAudit:
    sku: str
    units_demanded: float = 0.0
    units_supplied_immediately: float = 0.0
    excluded_units_demanded: float = 0.0
    replenishment_cycles: float = 0.0
    cycles_without_stockout: float = 0.0
    excluded_cycles: float = 0.0
    findings: list[AuditFinding] = field(default_factory=list)

    @property
    def unit_fill_rate(self) -> Optional[float]:
        if self.units_demanded <= 0:
            return None
        return self.units_supplied_immediately / self.units_demanded

    @property
    def unit_fill_rate_including_excluded(self) -> Optional[float]:
        total = self.units_demanded + self.excluded_units_demanded
        if total <= 0:
            return None
        return self.units_supplied_immediately / total

    @property
    def cycle_service_level(self) -> Optional[float]:
        if self.replenishment_cycles <= 0:
            return None
        return self.cycles_without_stockout / self.replenishment_cycles

    @property
    def cycle_service_level_including_excluded(self) -> Optional[float]:
        total = self.replenishment_cycles + self.excluded_cycles
        if total <= 0:
            return None
        return self.cycles_without_stockout / total


def _number(row: Mapping[str, object], key: str) -> Optional[float]:
    value = row.get(key)
    if value is None or value == "":
        return None
    try:
        return float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None


def audit_rows(
    rows: Iterable[Mapping[str, object]],
    *,
    reported_tolerance: float = 0.005,
    small_cycle_denominator: float = 30,
) -> list[SkuAudit]:
    """Check service level rows and return one audit result per SKU.

    Recognised columns:
        sku
        units_demanded, units_supplied_immediately, excluded_units_demanded
        replenishment_cycles, cycles_without_stockout, excluded_cycles
        reported_unit_fill_rate, reported_cycle_service_level

    Reported rates are fractions between 0 and 1, not percentages.
    Rows for the same SKU are added together before rates are checked.
    """
    by_sku: dict[str, SkuAudit] = {}
    reported: dict[str, dict[str, float]] = {}

    for row in rows:
        sku = str(row.get("sku") or "").strip() or "(missing sku)"
        audit = by_sku.setdefault(sku, SkuAudit(sku=sku))

        for column, attribute in (
            ("units_demanded", "units_demanded"),
            ("units_supplied_immediately", "units_supplied_immediately"),
            ("excluded_units_demanded", "excluded_units_demanded"),
            ("replenishment_cycles", "replenishment_cycles"),
            ("cycles_without_stockout", "cycles_without_stockout"),
            ("excluded_cycles", "excluded_cycles"),
        ):
            value = _number(row, column)
            if value is None:
                continue
            if value < 0:
                audit.findings.append(
                    AuditFinding(
                        sku,
                        "error",
                        "negative_value",
                        f"{column} is negative ({value:g}). Counts cannot be negative.",
                    )
                )
                continue
            setattr(audit, attribute, getattr(audit, attribute) + value)

        for column in ("reported_unit_fill_rate", "reported_cycle_service_level"):
            value = _number(row, column)
            if value is not None:
                reported.setdefault(sku, {})[column] = value

    for sku, audit in by_sku.items():
        _check_pair(
            audit,
            numerator=audit.units_supplied_immediately,
            denominator=audit.units_demanded,
            numerator_name="units_supplied_immediately",
            denominator_name="units_demanded",
        )
        _check_pair(
            audit,
            numerator=audit.cycles_without_stockout,
            denominator=audit.replenishment_cycles,
            numerator_name="cycles_without_stockout",
            denominator_name="replenishment_cycles",
        )

        if audit.excluded_units_demanded > 0 and audit.unit_fill_rate is not None:
            inclusive = audit.unit_fill_rate_including_excluded
            audit.findings.append(
                AuditFinding(
                    sku,
                    "warning",
                    "excluded_demand",
                    "Excluded demand is present. Unit fill rate is "
                    f"{audit.unit_fill_rate:.2%} on the reported denominator and "
                    f"{inclusive:.2%} when excluded units are put back in the "
                    "denominator. State which denominator the target uses.",
                )
            )

        if audit.excluded_cycles > 0 and audit.cycle_service_level is not None:
            inclusive = audit.cycle_service_level_including_excluded
            audit.findings.append(
                AuditFinding(
                    sku,
                    "warning",
                    "excluded_cycles",
                    "Excluded cycles are present. Cycle service level is "
                    f"{audit.cycle_service_level:.2%} on the reported denominator "
                    f"and {inclusive:.2%} when excluded cycles are put back in "
                    "the denominator. State which denominator the target uses.",
                )
            )

        if 0 < audit.replenishment_cycles < small_cycle_denominator:
            audit.findings.append(
                AuditFinding(
                    sku,
                    "warning",
                    "small_cycle_denominator",
                    f"Cycle service level rests on only "
                    f"{audit.replenishment_cycles:g} replenishment cycles. One "
                    "stockout moves the rate by "
                    f"{1 / audit.replenishment_cycles:.2%}. Report the cycle "
                    "count beside the percentage.",
                )
            )

        rates = reported.get(sku, {})
        _check_reported(
            audit,
            reported_rate=rates.get("reported_unit_fill_rate"),
            calculated=audit.unit_fill_rate,
            label="unit fill rate",
            tolerance=reported_tolerance,
        )
        _check_reported(
            audit,
            reported_rate=rates.get("reported_cycle_service_level"),
            calculated=audit.cycle_service_level,
            label="cycle service level",
            tolerance=reported_tolerance,
        )

        reported_csl = rates.get("reported_cycle_service_level")
        if (
            reported_csl is not None
            and audit.unit_fill_rate is not None
            and audit.cycle_service_level is not None
            and abs(reported_csl - audit.unit_fill_rate) <= reported_tolerance
            and abs(reported_csl - audit.cycle_service_level) > reported_tolerance
        ):
            audit.findings.append(
                AuditFinding(
                    sku,
                    "warning",
                    "possible_measure_swap",
                    "The reported cycle service level matches the calculated "
                    "unit fill rate, not the calculated cycle service level. "
                    "Check whether the two measures have been swapped.",
                )
            )

    return [by_sku[sku] for sku in sorted(by_sku)]


def _check_pair(
    audit: SkuAudit,
    *,
    numerator: float,
    denominator: float,
    numerator_name: str,
    denominator_name: str,
) -> None:
    if denominator == 0 and numerator > 0:
        audit.findings.append(
            AuditFinding(
                audit.sku,
                "error",
                "missing_denominator",
                f"{numerator_name} is {numerator:g} but {denominator_name} is "
                "zero or missing. The rate cannot be calculated.",
            )
        )
    elif numerator > denominator:
        audit.findings.append(
            AuditFinding(
                audit.sku,
                "error",
                "numerator_exceeds_denominator",
                f"{numerator_name} ({numerator:g}) is greater than "
                f"{denominator_name} ({denominator:g}). A rate above 100% "
                "means the two counts do not cover the same scope.",
            )
        )


def _check_reported(
    audit: SkuAudit,
    *,
    reported_rate: Optional[float],
    calculated: Optional[float],
    label: str,
    tolerance: float,
) -> None:
    if reported_rate is None:
        return
    if not 0 <= reported_rate <= 1:
        audit.findings.append(
            AuditFinding(
                audit.sku,
                "error",
                "reported_rate_out_of_range",
                f"Reported {label} is {reported_rate:g}. Supply reported "
                "rates as fractions between 0 and 1, not percentages.",
            )
        )
        return
    if calculated is None:
        audit.findings.append(
            AuditFinding(
                audit.sku,
                "warning",
                "reported_without_counts",
                f"A reported {label} of {reported_rate:.2%} was supplied "
                "without the counts needed to reproduce it.",
            )
        )
        return
    if abs(reported_rate - calculated) > tolerance:
        audit.findings.append(
            AuditFinding(
                audit.sku,
                "warning",
                "reported_rate_mismatch",
                f"Reported {label} is {reported_rate:.2%}, but the counts "
                f"give {calculated:.2%}. The difference is "
                f"{abs(reported_rate - calculated) * 100:.2f} percentage points.",
            )
        )
