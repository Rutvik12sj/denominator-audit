import unittest

from denominator_audit import audit_rows


class TestAudit(unittest.TestCase):
    def test_clean_row_has_no_findings(self):
        audits = audit_rows(
            [
                {
                    "sku": "A-100",
                    "units_demanded": 1000,
                    "units_supplied_immediately": 940,
                    "replenishment_cycles": 40,
                    "cycles_without_stockout": 38,
                    "reported_unit_fill_rate": 0.94,
                    "reported_cycle_service_level": 0.95,
                }
            ]
        )
        self.assertEqual(audits[0].findings, [])
        self.assertAlmostEqual(audits[0].unit_fill_rate, 0.94)
        self.assertAlmostEqual(audits[0].cycle_service_level, 0.95)

    def test_excluded_demand_changes_the_denominator(self):
        audits = audit_rows(
            [
                {
                    "sku": "B-200",
                    "units_demanded": 800,
                    "units_supplied_immediately": 760,
                    "excluded_units_demanded": 200,
                }
            ]
        )
        codes = [finding.code for finding in audits[0].findings]
        self.assertIn("excluded_demand", codes)
        self.assertAlmostEqual(audits[0].unit_fill_rate, 0.95)
        self.assertAlmostEqual(audits[0].unit_fill_rate_including_excluded, 0.76)

    def test_reported_rate_mismatch_and_measure_swap(self):
        audits = audit_rows(
            [
                {
                    "sku": "C-300",
                    "units_demanded": 1000,
                    "units_supplied_immediately": 990,
                    "replenishment_cycles": 40,
                    "cycles_without_stockout": 32,
                    "reported_cycle_service_level": 0.99,
                }
            ]
        )
        codes = [finding.code for finding in audits[0].findings]
        self.assertIn("reported_rate_mismatch", codes)
        self.assertIn("possible_measure_swap", codes)

    def test_small_cycle_denominator_is_flagged(self):
        audits = audit_rows(
            [
                {
                    "sku": "D-400",
                    "replenishment_cycles": 4,
                    "cycles_without_stockout": 4,
                }
            ]
        )
        codes = [finding.code for finding in audits[0].findings]
        self.assertIn("small_cycle_denominator", codes)

    def test_numerator_above_denominator_is_an_error(self):
        audits = audit_rows(
            [
                {
                    "sku": "E-500",
                    "units_demanded": 100,
                    "units_supplied_immediately": 110,
                }
            ]
        )
        self.assertEqual(audits[0].findings[0].severity, "error")

    def test_rows_for_one_sku_are_added(self):
        audits = audit_rows(
            [
                {"sku": "F-600", "units_demanded": 100,
                 "units_supplied_immediately": 90},
                {"sku": "F-600", "units_demanded": 100,
                 "units_supplied_immediately": 100},
            ]
        )
        self.assertEqual(len(audits), 1)
        self.assertAlmostEqual(audits[0].unit_fill_rate, 0.95)


if __name__ == "__main__":
    unittest.main()
