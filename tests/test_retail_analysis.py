import unittest

import pandas as pd

from retail_analysis import REQUIRED, analyze


class RetailAuditTests(unittest.TestCase):
    def test_signed_ledger_and_missing_fields(self):
        rows = [
            (1, "A", None, 2, "2011-01-01", 5, None, "UK"),
            (1, "A", None, 2, "2011-01-01", 5, None, "UK"),
            ("C2", "A", "Item", -1, "2011-01-02", 5, 1, "UK"),
            (3, "A", "Item", -1, "2011-01-02", 2, 1, "UK"),
            ("C4", "A", "Item", 1, "2011-01-02", 5, 1, "UK"),
            (5, "A", "Item", 1, "bad date", 9, 1, "UK"),
            (6, "A", "Item", 1, "2011-01-02", -1, 1, "UK"),
            (7, "A", "Item", "bad quantity", "2011-01-02", 4, 1, "UK"),
            (" ", "A", "Item", 1, "2011-01-02", 4, 1, "UK"),
        ]
        data = pd.DataFrame(rows, columns=REQUIRED)
        ledger, report = analyze(data)
        self.assertEqual(report["input_rows"], 9)
        self.assertEqual(report["exact_duplicate_rows_removed"], 1)
        self.assertEqual(report["missing_by_source_column"]["CustomerID"], 2)
        self.assertEqual(report["quality_after_deduplication"]["positive_quantity_on_cancellation_rows_excluded"], 1)
        self.assertEqual(report["quality_after_deduplication"]["other_excluded_rows"], 4)
        self.assertEqual(report["measures"]["gross_positive_sales_gbp"], 10)
        self.assertEqual(report["measures"]["negative_adjustments_gbp"], -7)
        self.assertEqual(report["measures"]["net_observed_sales_gbp"], 3)
        self.assertEqual(ledger.iloc[0]["Description"], "Unknown Product")
        self.assertEqual(len(data), 9)

    def test_missing_schema_is_reported(self):
        with self.assertRaisesRegex(ValueError, "Missing required columns"):
            analyze(pd.DataFrame({"Quantity": [1]}))

    def test_empty_ledger_returns_zero_not_top_rank(self):
        _, report = analyze(pd.DataFrame(columns=REQUIRED))
        self.assertEqual(report["measures"]["gross_positive_sales_gbp"], 0)
        self.assertIsNone(report["top_gross_country"])
