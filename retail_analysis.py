"""Audit UCI Online Retail transactions and report explicit revenue measures."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

REQUIRED = ("InvoiceNo", "StockCode", "Description", "Quantity",
            "InvoiceDate", "UnitPrice", "CustomerID", "Country")


def analyze(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    missing = sorted(set(REQUIRED).difference(raw.columns))
    if missing:
        raise ValueError("Missing required columns: " + ", ".join(missing))
    detail = raw.loc[:, REQUIRED].copy()
    duplicate = detail.duplicated(keep="first")
    report = {
        "input_rows": int(len(detail)),
        "missing_by_source_column": {c: int(detail[c].isna().sum()) for c in REQUIRED},
        "exact_duplicate_rows_removed": int(duplicate.sum()),
    }
    detail = detail.loc[~duplicate].copy()
    quantity = pd.to_numeric(detail["Quantity"], errors="coerce")
    price = pd.to_numeric(detail["UnitPrice"], errors="coerce")
    dates = pd.to_datetime(detail["InvoiceDate"], errors="coerce")
    cancellation = detail["InvoiceNo"].astype("string").str.strip().str.upper().str.startswith("C", na=False)
    amount_ok = np.isfinite(quantity) & np.isfinite(price) & np.isfinite(quantity * price)
    key_ok = (
        detail["InvoiceNo"].astype("string").str.strip().fillna("").ne("")
        & detail["StockCode"].astype("string").str.strip().fillna("").ne("")
    )
    valid = amount_ok & dates.notna() & key_ok & price.gt(0) & quantity.ne(0)
    gross = valid & ~cancellation & quantity.gt(0)
    adjustment = valid & quantity.lt(0)
    ambiguous = valid & cancellation & quantity.gt(0)
    report["quality_after_deduplication"] = {
        "invalid_or_nonfinite_amount_rows": int((~amount_ok).sum()),
        "invalid_or_missing_dates": int(dates.isna().sum()),
        "missing_invoice_or_stock_code": int((~key_ok).sum()),
        "nonpositive_unit_price_rows": int(price.le(0).sum()),
        "zero_quantity_rows": int(quantity.eq(0).sum()),
        "cancellation_prefix_rows": int(cancellation.sum()),
        "positive_quantity_on_cancellation_rows_excluded": int(ambiguous.sum()),
        "other_excluded_rows": int((~valid).sum()),
    }
    ledger = detail.loc[gross | adjustment].copy()
    ledger["Description"] = ledger["Description"].astype("string").str.strip().replace("", pd.NA).fillna("Unknown Product")
    ledger["Quantity"] = quantity.loc[ledger.index]
    ledger["UnitPrice"] = price.loc[ledger.index]
    ledger["InvoiceDate"] = dates.loc[ledger.index]
    ledger["Month"] = ledger["InvoiceDate"].dt.to_period("M").astype(str)
    value = ledger["Quantity"] * ledger["UnitPrice"]
    ledger["GrossSalesGBP"] = value.where(ledger["Quantity"].gt(0), 0)
    ledger["AdjustmentGBP"] = value.where(ledger["Quantity"].lt(0), 0)
    ledger["NetObservedGBP"] = ledger["GrossSalesGBP"] + ledger["AdjustmentGBP"]
    gross_lines = ledger.loc[ledger["GrossSalesGBP"].gt(0)]
    report["measures"] = {
        "gross_sales_lines": int(gross.sum()),
        "negative_quantity_adjustment_lines": int(adjustment.sum()),
        "gross_positive_sales_gbp": round(float(ledger["GrossSalesGBP"].sum()), 2),
        "negative_adjustments_gbp": round(float(ledger["AdjustmentGBP"].sum()), 2),
        "net_observed_sales_gbp": round(float(ledger["NetObservedGBP"].sum()), 2),
        "gross_units_sold": int(gross_lines["Quantity"].sum()),
        "gross_unique_invoices": int(gross_lines["InvoiceNo"].nunique()),
        "gross_unique_stock_codes": int(gross_lines["StockCode"].nunique()),
        "gross_unique_countries": int(gross_lines["Country"].nunique()),
    }
    for dimension in ("Country", "Description", "Month"):
        ranking = gross_lines.groupby(dimension)["GrossSalesGBP"].sum().sort_values(ascending=False)
        report["top_gross_" + dimension.lower()] = (
            {"label": str(ranking.index[0]), "gbp": round(float(ranking.iloc[0]), 2)}
            if not ranking.empty else None
        )
    return ledger, report


def write_outputs(ledger: pd.DataFrame, report: dict, output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    measures = ["GrossSalesGBP", "AdjustmentGBP", "NetObservedGBP"]
    monthly = ledger.groupby("Month")[measures].sum().sort_index()
    for grouping in ("Month", "Country", "Description"):
        table = ledger.groupby(grouping, dropna=False)[measures].sum()
        if grouping != "Month":
            table = table.sort_values("GrossSalesGBP", ascending=False)
        table.to_csv(output / f"{grouping.lower()}_revenue.csv", float_format="%.2f")
    (output / "quality_summary.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if monthly.empty:
        return
    fig, (ax, countries) = plt.subplots(1, 2, figsize=(14, 5), layout="constrained")
    positions = range(len(monthly))
    ax.plot(positions, monthly["GrossSalesGBP"], marker="o", color="#1565c0", label="Gross positive sales")
    ax.plot(positions, monthly["NetObservedGBP"], marker="o", color="#a54a14", label="Net observed")
    ax.set_xticks(list(positions), monthly.index, rotation=45, ha="right")
    ax.set(title="Monthly observed sales", ylabel="GBP")
    ax.legend()
    country = ledger.groupby("Country")["GrossSalesGBP"].sum().nlargest(10).sort_values()
    countries.barh(country.index.astype(str), country.values, color="#1565c0")
    countries.set(title="Top countries by gross positive sales", xlabel="GBP")
    fig.savefig(output / "revenue_summary.png", dpi=130)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    data = pd.read_excel(args.workbook, engine="openpyxl")
    ledger, report = analyze(data)
    write_outputs(ledger, report, args.out)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
