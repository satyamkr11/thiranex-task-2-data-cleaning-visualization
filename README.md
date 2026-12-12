# Online Retail: transaction quality and revenue analysis

**Thiranex Internship · Task 2** · Satyam Kumar Singh

The [original notebook](Thiranex_Task_2_Data_Cleaning_Visualization_COMPLETED.ipynb) explores order-line quality and country, product and monthly patterns. The [reproducible notebook](Retail_Analysis_Reproducible.ipynb) and CLI extend it with a tested signed ledger that separates positive sales from observed net amounts.

## Verified results

| Metric | Result |
| --- | ---: |
| Source lines | 541,909 |
| Exact duplicate lines removed | 5,268 |
| Nonpositive-price lines excluded after deduplication | 2,512 |
| Positive sales lines | 524,878 |
| Negative quantity adjustment lines | 9,251 |
| Gross positive sales | £10,642,110.80 |
| Negative adjustments | −£893,979.73 |
| Net observed sales | £9,748,131.07 |

- The UK led gross positive sales at **£9,001,744.09**. November 2011 was the highest recorded month at **£1,503,866.78**. December 2011 covers only nine days and is not comparable as a full month.
- **DOTCOM POSTAGE** ranked first by line description (£206,248.77). That is a postage charge, not a top-selling product; the transaction totals include charge lines present in the workbook. Product-only analysis would need a documented stock-code classification.
- Missing customer IDs (135,080 source rows) and missing descriptions (1,454) are reported. Missing customer IDs are retained for aggregate sales, and missing descriptions are labelled “Unknown Product.”

![Verified monthly gross and observed net sales, and top countries by gross sales](docs/revenue_summary.png)

## How it works

Workbook → schema and quality audit → exact-row deduplication → valid quantity, price, date and identifiers → positive sales and negative adjustments → monthly and dimensional CSVs, chart and JSON.

- **Gross positive sales:** quantity × unit price for positive-quantity, strictly positive-priced lines that are not marked as cancellations.
- **Negative adjustments:** signed amount on valid negative-quantity lines. Positive-quantity rows marked as cancellations are flagged and excluded rather than automatically reversed.
- **Net observed sales:** gross positive sales plus signed negative adjustments. This is an analytical amount, not recognized revenue, profit, or a return-to-invoice reconciliation. By default, exact repeats are removed as an analytical assumption; the source offers no transaction-line identifier to distinguish every legitimate repeat.

## Reproduce

1. Download **Online Retail.xlsx** from the [UCI Online Retail dataset](https://archive.ics.uci.edu/dataset/352/online%2Bretail) and place it at ``data/Online Retail.xlsx``. Source: Daqing Chen (2015), DOI [10.24432/C5BW33](https://doi.org/10.24432/C5BW33), CC BY 4.0. The workbook is deliberately not committed.
2. Run from the repository root with Python 3.13:

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python retail_analysis.py "data/Online Retail.xlsx" --out outputs
```

The CLI writes ``quality_summary.json``, month/country/description CSVs and the plotted summary to ``outputs/``. To use the reproducible notebook, open the project directory in Jupyter or upload/clone the repository and workbook in Colab, install the listed dependencies in that kernel, and set the workbook path in the first code cell. The original workbook stays untouched.

Verification used the official workbook (SHA-256 ``43465a06f2ccf7c8b5bd2892bc7defb52f97487934fe93b16ae4c3936424676d``) and the three local unit tests. CI runs the fixture tests without the workbook.
