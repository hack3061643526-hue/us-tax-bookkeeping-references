# BankStatementLocal (`v32`) Reproducible Multi-Bank Benchmark

- **Tested Product**: [BankStatementLocal](https://bankstatementlocal.com/) (`v32`, browser-local `pdf.js 4.10.38` + SheetJS)
- **Test Date**: 2026-12-18
- **Test Environment**: Headless Google Chrome (CDP) against live production domain (`https://bankstatementlocal.com/`), including offline mode (`Network.emulateNetworkConditions({ offline: true })`).
- **Dataset**: 15 100% synthetic statements in `./samples/` (7 multi-bank native PDFs, 5 CSVs, and 3 negative edge-case PDFs). No real customer data is used.

## Summary Results (37/37 Assertions Passed)

| Metric | Measured Result |
| :--- | :--- |
| Synthetic statements evaluated | **15** (7 PDFs, 5 CSVs, 3 negative edge cases) |
| Transaction count & math reconciliation | **15/15 matched** (`$0.00` / `£0.00` discrepancy across all balance-bearing statements) |
| Typical local parse latency (post-preload) | **153–161 ms** (PDF), **4–156 ms** (CSV, up to 1,050 rows) |
| Outbound HTTP requests during guest parse | **0** (both online guest mode and offline mode) |
| Browser console / page exceptions | **0** |
| OFX 1.02 / QBO static syntax validation | **Pass** (`OFXHEADER:100`, verified `INTU.BID`, unique `FITID`, `<=32`-char `<NAME>`, USASCII `&amp;` escaping, `BANKMSGSRSV1` vs `CREDITCARDMSGSRSV1`, `<LEDGERBAL>`) |

## Per-File Benchmark Matrix

| # | Sample File | Layout / Edge Case | Expected Txs | Parsed Txs | Balance Check | Notable Verified Behavior |
| :-: | :--- | :--- | --: | --: | :--- | :--- |
| 01 | `01-chase-checking-2page.pdf` | Chase 2-page Checking (`MM/DD`, wrapped desc, check #) | 16 | 16 | `$0.00` (16 checks) | Auto-detects Chase `BID 10898`, last 4 `4821`, `0` HTTP requests |
| 02 | `02-bofa-checking-split-sections.pdf` | BofA sectioned PDF (no running balance col) | 14 | 14 | `$0.00` (open+net=close) | Auto-detects BofA (`BID 3000`), last 4 `7741`, `0` HTTP requests |
| 03 | `03-wells-fargo-checking-debit-credit-cols.pdf` | Wells Fargo dual unsigned Deposit/Withdrawal cols | 12 | 12 | `$0.00` (12 checks) | Infers debit/credit signs from column guides; clears stale last-4 |
| 04 | `04-amex-credit-card-statement.pdf` | Amex Credit Card (charges positive, payments negative) | 10 | 10 | `$0.00` (`-$1,021.08`) | Auto-detects Amex `BID 3101` + `CREDITCARD`, normalizes charges to negative (`DEBIT`) and payments to positive (`CREDIT`) for QBO |
| 05 | `05-cross-year-dec-jan.pdf` | Cross-year Dec 2025 -> Jan 2026 (`MM/DD` only) | 8 | 8 | `$0.00` (8 checks) | Assigns Dec rows to `2025`, Jan rows to `2026` |
| 06 | `06-uk-barclays-dmy.pdf` | UK Barclays `DD/MM/YYYY` + `GBP` (`DD/MM` enabled) | 6 | 6 | `£0.00` (6 checks) | Displays `£` in UI and exports `<CURDEF>GBP</CURDEF>` in `.qbo` |
| 07 | `07-chase-csv-standard.csv` | Chase standard CSV with quoted commas & check # | 15 | 15 | `$0.00` (14 checks) | Auto-maps columns, `0` HTTP requests |
| 08 | `08-bofa-csv-preamble.csv` | BofA CSV with 5-row summary preamble + beginning balance row | 12 | 12 | `$0.00` (12 checks) | Skips preamble and non-transaction beginning balance row |
| 09 | `09-split-debit-credit-uk.csv` | Separate Debit/Credit cols + `DD/MM/YYYY` (10 rows) | 10 | 10 | `$0.00` (9 checks) | Free full export verified for `.qbo`, `.xlsx` (2 sheets), and UTF-8 BOM `.csv` |
| 10 | `10-large-qbo-autosplit-1050rows.csv` | Full-year 1,050-row CSV (~348 KB QBO) | 1,050 | 1,050 | `$0.00` (1,049 checks) | Triggers QuickBooks Online `<=340 KB / <=950 rows` 2-part auto-split notice |
| 11 | `11-scanned-image-only.pdf` | Negative: raster image-only PDF (0 text layer) | 0 | 0 | N/A | Immediately flags `Scanned image PDF detected (no text layer)` |
| 12 | `12-non-statement-invoice.pdf` | Negative: commercial invoice PDF | 0 | 0 | N/A | Clean `No transactions matched` PDF warning; zero false positives |
| 13 | `13-corrupted-truncated.pdf` | Negative: truncated PDF bytes | 0 | 0 | N/A | Clean `Parse error: Invalid PDF structure.` without crashing UI |
| 14 | `14-citi-sectioned-unsigned.pdf` | Citi sectioned PDF (Withdrawals printed positive) | 5 | 5 | `$0.00` (open+net=close) | Infers negative signs from section header; detects Citibank `BID 2102` |
| 15 | `15-chase-cc-already-negative.csv` | Chase Credit Card CSV (charges already negative) | 5 | 5 | No running bal | Keeps `-34.80` charges intact in Credit Card mode; no double inversion |

## Honest Scope & Known Limits (What This Benchmark Does NOT Cover)

To keep this report transparent and verifiable, the following limits are explicitly noted:

1. **Synthetic layouts, not proprietary real-bank exports**: All 15 files are clean synthetic reconstructions of common US/UK bank patterns. Real statements with unusual multi-column wraps, watermarks, or custom font encodings may still require CSV export or manual sign/mapping review.
2. **No scanned-image OCR**: Image-only scanned PDFs are intentionally rejected locally rather than sent to cloud OCR.
3. **OFX syntax validated statically, not yet screenshots inside Intuit QuickBooks UI**: Exported `.qbo` files are verified against Intuit OFX 1.02 SGML structural rules (`./verify_qbo_ofx.mjs`), but live Intuit QuickBooks Online / Desktop account import screenshots are not yet attached to this benchmark.
4. **Live payment checkout not exercised in automated runs**: Automated tests do not submit real payment cards.

## How to Reproduce Locally (2 Minutes)

1. Regenerate all 15 synthetic samples (optional -- pre-generated files are already included in `./samples/`):
   ```bash
   python3 generate_samples.py
   ```
2. Open [https://bankstatementlocal.com/](https://bankstatementlocal.com/) in any modern browser, wait until the status bar shows **Local PDF & CSV engine ready**, optionally open **DevTools -> Network** and switch to **Offline**, and drop any file from `./samples/`.
3. Export a `.qbo` file (free for up to 10 rows, or 10-row sample on larger files) and validate its OFX 1.02 compliance locally:
   ```bash
   node verify_qbo_ofx.mjs path/to/exported.qbo
   # For credit card statements:
   node verify_qbo_ofx.mjs path/to/amex.qbo --credit-card
   ```
