# U.S. Tax & QuickBooks Open Reference Sheets (2026)

Public, concise technical reference sheets for U.S. self-employed drivers, bookkeepers, CPAs, and developers handling 2026 mileage deductions and QuickBooks `.qbo` statement imports.

## Reference Guides

- [2026 IRS Standard Mileage Rates & Split-Year Calculation Reference (H1 / H2)](./2026-irs-split-mileage-rate-reference.md) -- Official 2024-2026 IRS rates, July 1, 2026 mid-year split math (`72.5¢` vs `76.0¢`), IRS Publication 463 CSV schema, and Excel/Sheets auto-split formula.
- [QuickBooks Web Connect (.QBO) Verified INTU.BID Bank Codes & OFX 1.02 Reference](./quickbooks-qbo-verified-intu-bid-reference.md) -- 24 active `WEB-CONNECT` U.S. & Canadian `INTU.BID` codes from Intuit `fidir.txt`, OFX 1.02 SGML header checklist, and 350 KB upload cap troubleshooting.
- [BankStatementLocal (`v32`) Reproducible Multi-Bank Benchmark](./benchmarks/bankstatementlocal-v32/README.md) -- 15 downloadable synthetic US/UK bank & credit card statements (PDF/CSV + negative edge cases), deterministic balance reconciliation results, and a zero-dependency OFX 1.02 `.qbo` validator.

## Companion Browser-Local Utilities

- [**IRSMileageLog**](https://irsmileagelog.com/) -- 100% browser-local IRS Publication 463 mileage log generator with automatic 2026 H1/H2 split-rate PDF/CSV exports (zero uploads).
- [**BankStatementLocal**](https://bankstatementlocal.com/) -- 100% browser-local native PDF, CSV, and Excel to QuickBooks `.qbo` / `.xlsx` / `.csv` converter with running-balance verification (zero uploads).

## Disclaimer

Reference data only -- not legal, CPA, or tax representation advice. Always verify against official [IRS](https://www.irs.gov/) publications and Intuit QuickBooks documentation.
