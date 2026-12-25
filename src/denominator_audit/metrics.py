"""Inventory service level formulas.

Every rate function takes the numerator and the denominator as separate
arguments. A rate without its denominator cannot be checked, compared, or
reproduced, so this package does not accept a bare percentage as input.
"""

from __future__ import annotations

import math
from statistics import NormalDist


def _rate(numerator: float, denominator: float, name: str) -> float:
    if denominator <= 0:
        raise ValueError(f"{name}: denominator must be greater than zero")
    if numerator < 0:
        raise ValueError(f"{name}: numerator cannot be negative")
    if numerator > denominator:
        raise ValueError(f"{name}: numerator cannot exceed the denominator")
    return numerator / denominator


def unit_fill_rate(units_supplied_immediately: float, units_demanded: float) -> float:
    """Share of demanded units supplied immediately from stock.

    Example: 940 units supplied immediately out of 1,000 units demanded
    gives a unit fill rate of 0.94.
    """
    return _rate(units_supplied_immediately, units_demanded, "unit fill rate")


def cycle_service_level(cycles_without_stockout: float, replenishment_cycles: float) -> float:
    """Share of replenishment cycles completed without a stockout.

    Example: 19 cycles without a stockout out of 20 replenishment cycles
    gives a cycle service level of 0.95. This is not the same measure as
    unit fill rate, even when both are reported as a percentage.
    """
    return _rate(cycles_without_stockout, replenishment_cycles, "cycle service level")


def line_fill_rate(lines_filled_complete: float, order_lines: float) -> float:
    """Share of order lines filled complete on the first attempt."""
    return _rate(lines_filled_complete, order_lines, "line fill rate")


def order_fill_rate(orders_filled_complete: float, orders: float) -> float:
    """Share of orders filled complete on the first attempt."""
    return _rate(orders_filled_complete, orders, "order fill rate")


def z_for_service_level(service_level: float) -> float:
    """Standard normal value for a target cycle service level.

    The service level must be between 0 and 1, exclusive. A target of
    0.95 returns about 1.645.
    """
    if not 0 < service_level < 1:
        raise ValueError("service level must be between 0 and 1, exclusive")
    return NormalDist().inv_cdf(service_level)


def safety_stock(
    *,
    service_level: float,
    demand_std_dev_per_day: float,
    lead_time_days: float,
    lead_time_std_dev_days: float = 0.0,
    mean_daily_demand: float = 0.0,
) -> float:
    """Safety stock for normally distributed demand during lead time.

    Demand variability alone gives:

        z * demand_std_dev_per_day * sqrt(lead_time_days)

    When lead time also varies, the combined standard deviation of demand
    during lead time is:

        sqrt(lead_time_days * demand_std_dev_per_day^2
             + mean_daily_demand^2 * lead_time_std_dev_days^2)

    Mean daily demand is required when lead time variability is supplied,
    because a longer lead time exposes more days of average demand.
    """
    if demand_std_dev_per_day < 0:
        raise ValueError("demand standard deviation cannot be negative")
    if lead_time_days < 0:
        raise ValueError("lead time cannot be negative")
    if lead_time_std_dev_days < 0:
        raise ValueError("lead time standard deviation cannot be negative")
    if mean_daily_demand < 0:
        raise ValueError("mean daily demand cannot be negative")
    if lead_time_std_dev_days > 0 and mean_daily_demand == 0:
        raise ValueError(
            "mean daily demand is required when lead time variability is supplied"
        )

    variance = (
        lead_time_days * demand_std_dev_per_day**2
        + mean_daily_demand**2 * lead_time_std_dev_days**2
    )
    return z_for_service_level(service_level) * math.sqrt(variance)


def reorder_point(
    *,
    mean_daily_demand: float,
    lead_time_days: float,
    safety_stock_units: float,
) -> float:
    """Reorder point: mean demand during lead time plus safety stock."""
    if mean_daily_demand < 0 or lead_time_days < 0 or safety_stock_units < 0:
        raise ValueError("demand, lead time, and safety stock cannot be negative")
    return mean_daily_demand * lead_time_days + safety_stock_units
