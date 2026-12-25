import math
import unittest

from denominator_audit import (
    cycle_service_level,
    reorder_point,
    safety_stock,
    unit_fill_rate,
    z_for_service_level,
)


class TestMetrics(unittest.TestCase):
    def test_unit_fill_rate(self):
        self.assertAlmostEqual(unit_fill_rate(940, 1000), 0.94)

    def test_cycle_service_level_is_a_different_measure(self):
        self.assertAlmostEqual(cycle_service_level(19, 20), 0.95)
        self.assertNotAlmostEqual(
            cycle_service_level(19, 20), unit_fill_rate(940, 1000)
        )

    def test_rate_rejects_bad_counts(self):
        with self.assertRaises(ValueError):
            unit_fill_rate(1001, 1000)
        with self.assertRaises(ValueError):
            cycle_service_level(1, 0)
        with self.assertRaises(ValueError):
            unit_fill_rate(-1, 1000)

    def test_z_for_95_percent(self):
        self.assertAlmostEqual(z_for_service_level(0.95), 1.6449, places=3)

    def test_safety_stock_demand_variability_only(self):
        stock = safety_stock(
            service_level=0.95,
            demand_std_dev_per_day=10,
            lead_time_days=9,
        )
        self.assertAlmostEqual(stock, 1.6449 * 10 * 3, places=2)

    def test_safety_stock_with_lead_time_variability(self):
        stock = safety_stock(
            service_level=0.95,
            mean_daily_demand=50,
            demand_std_dev_per_day=10,
            lead_time_days=9,
            lead_time_std_dev_days=2,
        )
        expected = z_for_service_level(0.95) * math.sqrt(9 * 100 + 2500 * 4)
        self.assertAlmostEqual(stock, expected)

    def test_lead_time_variability_needs_mean_demand(self):
        with self.assertRaises(ValueError):
            safety_stock(
                service_level=0.95,
                demand_std_dev_per_day=10,
                lead_time_days=9,
                lead_time_std_dev_days=2,
            )

    def test_reorder_point(self):
        self.assertAlmostEqual(
            reorder_point(
                mean_daily_demand=50, lead_time_days=9, safety_stock_units=49.35
            ),
            499.35,
        )


if __name__ == "__main__":
    unittest.main()
