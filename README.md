# Denominator Audit

**Ninety-five per cent of what?**

A service level target means very little until the denominator is named.
Ninety-five per cent of replenishment cycles without a stockout is not the
same promise as ninety-five per cent of demanded units supplied from stock,
and neither one means much if difficult demand was quietly removed from the
count before the percentage was calculated.

This small Python package keeps the numerator and the denominator visible. It
calculates unit fill rate and cycle service level from the counts behind
them, checks reported rates against those counts, and shows what happens to
the rate when excluded demand or excluded cycles are put back into the
denominator.

Maintained by Rutvik Ramani, Logistics Analyst, working in supply chain
analytics.

## What it checks

- Unit fill rate: units supplied immediately from stock, divided by units
  demanded.
- Cycle service level: replenishment cycles completed without a stockout,
  divided by total replenishment cycles.
- Reported rates that do not match the counts behind them.
- A reported cycle service level that matches the unit fill rate instead,
  which usually means the two measures have been swapped.
- Excluded demand and excluded cycles, with the rate recalculated on the
  full denominator.
- Small cycle counts, where one stockout moves the percentage a long way.
- Safety stock and reorder point for a target cycle service level, with
  demand variability and, when supplied, lead time variability.

## Install

Clone the repository, then install from the clone:

```bash
git clone https://github.com/Rutvik12sj/denominator-audit.git
cd denominator-audit
pip install .
```

Or run it from the clone without installing:

```bash
PYTHONPATH=src python3 -m denominator_audit.cli audit examples/sample.csv
```

## Audit a CSV

The input CSV needs a `sku` column and any of these count columns:

```text
units_demanded, units_supplied_immediately, excluded_units_demanded
replenishment_cycles, cycles_without_stockout, excluded_cycles
reported_unit_fill_rate, reported_cycle_service_level
```

Reported rates are fractions between 0 and 1, not percentages. Rows for the
same SKU are added together before the rates are checked, so a file with one
row per week or per location works as it is.

```bash
denominator-audit audit examples/sample.csv
denominator-audit audit examples/sample.csv --format json
denominator-audit audit examples/sample.csv --output report.md
```

The sample file is synthetic. It contains one clean SKU, one SKU with
excluded demand and excluded cycles, and one SKU where the reported cycle
service level is really the unit fill rate. The audit report shows each rate
beside its counts and lists every finding in plain language.

The command exits with status 1 when it finds an error, such as a numerator
larger than its denominator, so it can be used as a check in a reporting
pipeline.

## Safety stock

```bash
denominator-audit safety-stock \
  --service-level 0.95 \
  --mean-daily-demand 50 \
  --demand-std-dev-per-day 10 \
  --lead-time-days 9 \
  --lead-time-std-dev-days 2
```

This prints the z value for the target, the safety stock in units, and the
reorder point. Lead time variability needs mean daily demand, because a
longer lead time exposes more days of average demand. The calculation assumes
demand during lead time is approximately normal. See
[docs/definitions.md](docs/definitions.md) for the formulas and the limits
of that assumption.

## Use it as a library

```python
from denominator_audit import (
    audit_rows,
    cycle_service_level,
    safety_stock,
    unit_fill_rate,
)

unit_fill_rate(940, 1000)          # 0.94
cycle_service_level(19, 20)        # 0.95, a different measure

stock = safety_stock(
    service_level=0.95,
    mean_daily_demand=50,
    demand_std_dev_per_day=10,
    lead_time_days=9,
    lead_time_std_dev_days=2,
)

results = audit_rows([
    {
        "sku": "A-100",
        "units_demanded": 1000,
        "units_supplied_immediately": 940,
        "replenishment_cycles": 40,
        "cycles_without_stockout": 38,
    }
])
```

## The rule behind the tool

Record both the numerator and the denominator for the reporting period, so
that the calculation can be independently reproduced. If demand or cycles are
excluded, name the exclusion and show the rate both ways. A target, a
dashboard, and a safety stock calculation should all be using the same
denominator. When they are not, the percentage can look right while the
promise behind it has changed.

## Development

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

No third party dependencies. Python 3.9 or later.

## Licence

MIT. See [LICENSE](LICENSE).
