# 2026 IRS Standard Mileage Rates & Split-Year Calculation Reference (H1 / H2)

> Quick reference sheet for self-employed drivers, bookkeepers, and tax developers handling the 2026 mid-year IRS mileage rate change (**Notice 2026-10 / IR-2025-128** for H1, and **Announcement 2026-11 / IRB 2026-29** effective July 1, 2026 for H2).

## 1. Official Rate Table (2024 - 2026)

| Effective Period | Business | Medical / Qualified Military Moving | Charitable (Statutory) |
| :--- | ---: | ---: | ---: |
| **2026 H2 (Jul 1 - Dec 31, 2026)** | `$0.760 / mile` | `$0.235 / mile` | `$0.140 / mile` |
| **2026 H1 (Jan 1 - Jun 30, 2026)** | `$0.725 / mile` | `$0.205 / mile` | `$0.140 / mile` |
| **2025 Full Year** | `$0.700 / mile` | `$0.210 / mile` | `$0.140 / mile` |
| **2024 Full Year** | `$0.670 / mile` | `$0.210 / mile` | `$0.140 / mile` |

**Why single-rate spreadsheets undercount 2026 deductions:** Applying the H1 rate (`$0.725`) to `10,000` business miles driven between July 1 and December 31 understates the Schedule C deduction by **`$350`** (`$7,600` vs `$7,250`).

## 2. IRS Publication 463 Minimum Required CSV Columns

Any audit-ready log for Schedule C (Form 1040, Part IV) should preserve five contemporaneous fields per trip plus annual odometer totals:

```csv
date,start_odometer,end_odometer,miles,category,destination,business_purpose,irs_rate_usd,deduction_usd
2026-03-14,42110,42142,32,business,"Downtown Client Office","Q1 bookkeeping review",0.725,23.20
2026-08-19,48905,48955,50,business,"Northside Delivery Zone","DoorDash & Amazon Flex shift",0.760,38.00
```

## 3. Excel / Google Sheets Formula for Auto-Splitting 2026 Dates

Assuming Column `A` holds the trip date (`YYYY-MM-DD`) and Column `D` holds business miles:

```excel
=IF(A2>=DATE(2026,7,1), D2*0.76, IF(A2>=DATE(2026,1,1), D2*0.725, D2*0.70))
```

## 4. Common 2026 Gig-Platform Summary Pitfalls

1. **Uber / DoorDash annual tax summaries** typically report one blended annual figure rather than separate Jan-Jun vs Jul-Dec totals and often exclude unpaid return-to-zone or between-order miles.
2. **Amazon Flex** does not issue a year-end mileage log; drivers must track warehouse-to-last-drop miles (and return-to-station package return trips) by date.
3. **Instacart** tracks store-to-customer delivery miles only, omitting deductible multi-store repositioning miles.

---

- Official IRS reference: [IRS Standard Mileage Rates](https://www.irs.gov/tax-professionals/standard-mileage-rates) · [IRS Publication 463](https://www.irs.gov/publications/p463)
- Browser-local 2026 split-rate PDF/CSV log generator (zero uploads): [IRSMileageLog](https://irsmileagelog.com/)
