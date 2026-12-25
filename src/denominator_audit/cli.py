"""Command line interface for denominator-audit."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

from .audit import SkuAudit, audit_rows
from .metrics import reorder_point, safety_stock, z_for_service_level


def _fmt_rate(rate: float | None) -> str:
    return "n/a" if rate is None else f"{rate:.2%}"


def _fmt_count(value: float) -> str:
    return f"{value:,.0f}" if float(value).is_integer() else f"{value:,.2f}"


def render_markdown(audits: list[SkuAudit]) -> str:
    lines = [
        "# Service level audit",
        "",
        "Every rate below is shown with the counts behind it. A percentage "
        "without its numerator and denominator cannot be checked.",
        "",
        "| SKU | Unit fill rate | Units supplied / demanded | "
        "Cycle service level | Cycles without stockout / cycles |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for audit in audits:
        lines.append(
            f"| {audit.sku} | {_fmt_rate(audit.unit_fill_rate)} | "
            f"{_fmt_count(audit.units_supplied_immediately)} / "
            f"{_fmt_count(audit.units_demanded)} | "
            f"{_fmt_rate(audit.cycle_service_level)} | "
            f"{_fmt_count(audit.cycles_without_stockout)} / "
            f"{_fmt_count(audit.replenishment_cycles)} |"
        )

    findings = [finding for audit in audits for finding in audit.findings]
    lines.extend(["", "## Findings", ""])
    if not findings:
        lines.append("No findings. The reported counts are internally consistent.")
    else:
        for finding in findings:
            lines.append(
                f"- **{finding.sku}** ({finding.severity}, {finding.code}): "
                f"{finding.message}"
            )
    lines.append("")
    return "\n".join(lines)


def render_json(audits: list[SkuAudit]) -> str:
    payload = []
    for audit in audits:
        payload.append(
            {
                "sku": audit.sku,
                "unit_fill_rate": audit.unit_fill_rate,
                "units_supplied_immediately": audit.units_supplied_immediately,
                "units_demanded": audit.units_demanded,
                "excluded_units_demanded": audit.excluded_units_demanded,
                "unit_fill_rate_including_excluded": (
                    audit.unit_fill_rate_including_excluded
                ),
                "cycle_service_level": audit.cycle_service_level,
                "cycles_without_stockout": audit.cycles_without_stockout,
                "replenishment_cycles": audit.replenishment_cycles,
                "excluded_cycles": audit.excluded_cycles,
                "cycle_service_level_including_excluded": (
                    audit.cycle_service_level_including_excluded
                ),
                "findings": [
                    {
                        "severity": finding.severity,
                        "code": finding.code,
                        "message": finding.message,
                    }
                    for finding in audit.findings
                ],
            }
        )
    return json.dumps(payload, indent=2) + "\n"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="denominator-audit",
        description=(
            "Calculate unit fill rate and cycle service level with their "
            "numerators and denominators kept visible, and audit reported "
            "rates against the counts behind them."
        ),
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    audit_parser = subparsers.add_parser(
        "audit", help="Audit a CSV of demand and replenishment counts."
    )
    audit_parser.add_argument("csv_path", help="Path to the input CSV file.")
    audit_parser.add_argument(
        "--format", choices=("markdown", "json"), default="markdown"
    )
    audit_parser.add_argument("--output", help="Write the report to this file.")

    stock_parser = subparsers.add_parser(
        "safety-stock", help="Calculate safety stock and reorder point."
    )
    stock_parser.add_argument("--service-level", type=float, required=True,
                              help="Target cycle service level, for example 0.95.")
    stock_parser.add_argument("--mean-daily-demand", type=float, required=True)
    stock_parser.add_argument("--demand-std-dev-per-day", type=float, required=True)
    stock_parser.add_argument("--lead-time-days", type=float, required=True)
    stock_parser.add_argument("--lead-time-std-dev-days", type=float, default=0.0)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.command == "audit":
        with open(args.csv_path, newline="", encoding="utf-8-sig") as handle:
            rows = list(csv.DictReader(handle))
        audits = audit_rows(rows)
        report = (
            render_json(audits) if args.format == "json" else render_markdown(audits)
        )
        if args.output:
            Path(args.output).write_text(report, encoding="utf-8")
        else:
            sys.stdout.write(report)
        has_error = any(
            finding.severity == "error"
            for audit in audits
            for finding in audit.findings
        )
        return 1 if has_error else 0

    if args.command == "safety-stock":
        stock = safety_stock(
            service_level=args.service_level,
            mean_daily_demand=args.mean_daily_demand,
            demand_std_dev_per_day=args.demand_std_dev_per_day,
            lead_time_days=args.lead_time_days,
            lead_time_std_dev_days=args.lead_time_std_dev_days,
        )
        point = reorder_point(
            mean_daily_demand=args.mean_daily_demand,
            lead_time_days=args.lead_time_days,
            safety_stock_units=stock,
        )
        print(f"Target cycle service level: {args.service_level:.2%}")
        print(f"z value: {z_for_service_level(args.service_level):.4f}")
        print(f"Safety stock: {stock:.2f} units")
        print(f"Reorder point: {point:.2f} units")
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
