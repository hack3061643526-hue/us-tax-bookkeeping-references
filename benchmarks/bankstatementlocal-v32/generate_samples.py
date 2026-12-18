#!/usr/bin/env python3
"""
Deterministic synthetic multi-bank statement generator (15 test cases:
7 native text PDFs, 5 CSVs, and 3 negative edge-case PDFs).

Zero external dependencies (Python 3 standard library only).
All account numbers, merchant names, and amounts are 100% synthetic.
"""
from datetime import date, timedelta
import json
import os
import zlib

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "samples")
os.makedirs(OUT_DIR, exist_ok=True)


def pdf_escape(s: str) -> str:
    return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def build_text_pdf(pages_lines, page_width=612, page_height=792):
    objects = []

    def add_obj(body_bytes: bytes) -> int:
        objects.append(body_bytes)
        return len(objects)

    font_id = add_obj(
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"
    )
    pages_idx = add_obj(b"")
    page_ids = []

    for page_items in pages_lines:
        cmds = ["BT"]
        for x, y, size, text in page_items:
            cmds.append(f"/F1 {size} Tf")
            cmds.append(f"1 0 0 1 {x:.2f} {y:.2f} Tm")
            cmds.append(f"({pdf_escape(text)}) Tj")
        cmds.append("ET")
        stream = ("\n".join(cmds) + "\n").encode("latin-1", errors="replace")
        content_id = add_obj(
            f"<< /Length {len(stream)} >>\nstream\n".encode("ascii") + stream + b"endstream"
        )
        page_id = add_obj(
            (
                f"<< /Type /Page /Parent {pages_idx} 0 R "
                f"/MediaBox [0 0 {page_width} {page_height}] "
                f"/Resources << /Font << /F1 {font_id} 0 R >> >> "
                f"/Contents {content_id} 0 R >>"
            ).encode("ascii")
        )
        page_ids.append(page_id)

    kids = " ".join(f"{pid} 0 R" for pid in page_ids)
    objects[pages_idx - 1] = f"<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>".encode("ascii")
    catalog_id = add_obj(f"<< /Type /Catalog /Pages {pages_idx} 0 R >>".encode("ascii"))

    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for i, obj in enumerate(objects, start=1):
        offsets.append(len(out))
        out.extend(f"{i} 0 obj\n".encode("ascii"))
        out.extend(obj)
        out.extend(b"\nendobj\n")

    xref_pos = len(out)
    out.extend(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("ascii"))
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    out.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root {catalog_id} 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    return bytes(out)


def build_scanned_image_pdf():
    w, h = 200, 120
    raw = bytearray()
    for row in range(h):
        for col in range(w):
            raw.append(60 if (row % 16 in (4, 5) and 20 < col < 180) else 245)
    comp = zlib.compress(bytes(raw))

    objects = []

    def add_obj(b: bytes) -> int:
        objects.append(b)
        return len(objects)

    img_id = add_obj(
        (
            f"<< /Type /XObject /Subtype /Image /Width {w} /Height {h} "
            f"/ColorSpace /DeviceGray /BitsPerComponent 8 /Filter /FlateDecode "
            f"/Length {len(comp)} >>\nstream\n"
        ).encode("ascii")
        + comp
        + b"\nendstream"
    )
    draw = b"q\n500 0 0 300 56 420 cm\n/Im0 Do\nQ\n"
    content_id = add_obj(f"<< /Length {len(draw)} >>\nstream\n".encode("ascii") + draw + b"endstream")
    pages_idx = add_obj(b"")
    page_id = add_obj(
        (
            f"<< /Type /Page /Parent {pages_idx} 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /XObject << /Im0 {img_id} 0 R >> >> /Contents {content_id} 0 R >>"
        ).encode("ascii")
    )
    objects[pages_idx - 1] = f"<< /Type /Pages /Kids [{page_id} 0 R] /Count 1 >>".encode("ascii")
    cat_id = add_obj(f"<< /Type /Catalog /Pages {pages_idx} 0 R >>".encode("ascii"))

    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for i, obj in enumerate(objects, start=1):
        offsets.append(len(out))
        out.extend(f"{i} 0 obj\n".encode("ascii"))
        out.extend(obj)
        out.extend(b"\nendobj\n")
    xref_pos = len(out)
    out.extend(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("ascii"))
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    out.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root {cat_id} 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    return bytes(out)


def fmt_amt(n, signed=True, currency="$"):
    s = f"{abs(n):,.2f}"
    if signed and n < 0:
        return f"-{currency}{s}" if currency else f"-{s}"
    return f"{currency}{s}" if currency else s


manifest = []


def register(filename, category, bank, expect_status, expected_txs, opening=None, closing=None, options=None, notes=""):
    inflow = round(sum(t["amount"] for t in expected_txs if t["amount"] > 0), 2)
    outflow = round(sum(abs(t["amount"]) for t in expected_txs if t["amount"] < 0), 2)
    net = round(sum(t["amount"] for t in expected_txs), 2)
    manifest.append(
        {
            "file": filename,
            "category": category,
            "bank": bank,
            "expect_status": expect_status,
            "expected_count": len(expected_txs),
            "expected_inflow": inflow,
            "expected_outflow": outflow,
            "expected_net": net,
            "opening_balance": opening,
            "closing_balance": closing,
            "options": options or {},
            "notes": notes,
        }
    )


# 01. Chase Business Checking (2-page PDF)
chase_txs = [
    {"date": "2026-10-01", "disp": "10/01", "desc": "Stripe Transfer Payout #8491", "sub": "Orig CO Name: Stripe Inc", "amount": 4250.00},
    {"date": "2026-10-02", "disp": "10/02", "desc": "AWS Cloud Services US-East", "sub": "", "amount": -248.60},
    {"date": "2026-10-03", "disp": "10/03", "desc": "AT&T Business Fiber Internet", "sub": "Recurring Card Purchase", "amount": -89.99},
    {"date": "2026-10-05", "disp": "10/05", "desc": "Cloudflare Inc Pro Plan", "sub": "", "amount": -20.00},
    {"date": "2026-10-08", "disp": "10/08", "desc": "Acme Client Invoice #1042", "sub": "ACH Credit PPD ID: 902184", "amount": 1850.00},
    {"date": "2026-10-09", "disp": "10/09", "desc": "Google Workspace Billing", "sub": "", "amount": -43.20},
    {"date": "2026-10-11", "disp": "10/11", "desc": "Office Depot #0412 Austin TX", "sub": "", "amount": -134.55},
    {"date": "2026-10-14", "disp": "10/14", "desc": "Gusto Payroll Tax & Wages", "sub": "CCD Debit Trace 440192", "amount": -3200.00},
    {"date": "2026-10-15", "disp": "10/15", "desc": "Check #1084 October Studio Rent", "sub": "", "amount": -1500.00},
    {"date": "2026-10-18", "disp": "10/18", "desc": "PayPal Inst Xfer Merchant", "sub": "", "amount": 640.50},
    {"date": "2026-10-20", "disp": "10/20", "desc": "Figma Organization Plan", "sub": "", "amount": -45.00},
    {"date": "2026-10-21", "disp": "10/21", "desc": "Adobe Creative Cloud", "sub": "", "amount": -59.99},
    {"date": "2026-10-24", "disp": "10/24", "desc": "UPS Shipping Label #9921", "sub": "", "amount": -31.40},
    {"date": "2026-10-26", "disp": "10/26", "desc": "QuickBooks Online Plus", "sub": "", "amount": -90.00},
    {"date": "2026-10-27", "disp": "10/27", "desc": "Stripe Transfer Payout #8539", "sub": "", "amount": 3120.00},
    {"date": "2026-10-30", "disp": "10/30", "desc": "Chase Monthly Service Fee", "sub": "", "amount": -15.00},
]
bal = 10000.00
p1, p2 = [
    (48, 748, 15, "CHASE BUSINESS COMPLETE CHECKING"),
    (48, 728, 10, "Statement Period: October 1, 2026 through October 31, 2026"),
    (48, 712, 10, "Account Number: 000000849214821"),
    (48, 686, 10, "CHECKING SUMMARY"),
    (48, 670, 10, "Beginning Balance"), (470, 670, 10, "$10,000.00"),
    (48, 654, 10, "Deposits and Additions"), (470, 654, 10, "$9,860.50"),
    (48, 638, 10, "Withdrawals and Deductions"), (470, 638, 10, "-$5,477.73"),
    (48, 622, 10, "Ending Balance"), (470, 622, 10, "$14,382.77"),
    (48, 592, 10, "TRANSACTION DETAIL"),
    (48, 574, 9, "DATE"), (110, 574, 9, "DESCRIPTION"), (415, 574, 9, "AMOUNT"), (500, 574, 9, "BALANCE"),
], []
y = 554
for idx, tx in enumerate(chase_txs):
    bal = round(bal + tx["amount"], 2)
    target = p1 if idx < 9 else p2
    if idx == 9:
        p2.extend([
            (48, 748, 11, "CHASE BUSINESS COMPLETE CHECKING - Page 2 of 2"),
            (48, 728, 9, "Statement Period: October 1, 2026 through October 31, 2026"),
            (48, 704, 9, "DATE"), (110, 704, 9, "DESCRIPTION"), (415, 704, 9, "AMOUNT"), (500, 704, 9, "BALANCE"),
        ])
        y = 684
    target.extend([(48, y, 9, tx["disp"]), (110, y, 9, tx["desc"]), (415, y, 9, f"{tx['amount']:,.2f}"), (500, y, 9, f"{bal:,.2f}")])
    y -= 14
    if tx["sub"]:
        target.append((110, y, 8, tx["sub"]))
        y -= 13
    y -= 4
p2.append((48, y - 10, 9, "Ending Balance  $14,382.77"))
with open(os.path.join(OUT_DIR, "01-chase-checking-2page.pdf"), "wb") as f:
    f.write(build_text_pdf([p1, p2]))
register("01-chase-checking-2page.pdf", "PDF - Standard Checking (2-page)", "Chase Business Checking", "reconciled", chase_txs, 10000.00, 14382.77, notes="2-page MM/DD, wrapped descriptions, check number, signed amount + running balance.")

# 02. Bank of America sectioned PDF (no running balance)
bofa_dep = [
    {"date": "2026-11-02", "disp": "11/02/26", "desc": "SHOPIFY PAYOUT DES:TRANSFER ID:88412", "amount": 3420.50},
    {"date": "2026-11-10", "disp": "11/10/26", "desc": "CLIENT WIRE NORTHSTAR LLC", "amount": 2150.00},
    {"date": "2026-11-19", "disp": "11/19/26", "desc": "STRIPE MERCHANT SETTLEMENT", "amount": 1680.25},
    {"date": "2026-11-27", "disp": "11/27/26", "desc": "MOBILE CHECK DEPOSIT #402", "amount": 950.00},
]
bofa_wd = [
    {"date": "2026-11-03", "disp": "11/03/26", "desc": "VERIZON WIRELESS PAYMENT", "amount": -118.40},
    {"date": "2026-11-05", "disp": "11/05/26", "desc": "OPENAI CHATGPT TEAM SAN FRANCISCO CA", "amount": -60.00},
    {"date": "2026-11-08", "disp": "11/08/26", "desc": "DELTA AIR LINES ATLANTA GA", "amount": -412.80},
    {"date": "2026-11-12", "disp": "11/12/26", "desc": "ADP PAYROLL FEES & TAXES", "amount": -2840.00},
    {"date": "2026-11-15", "disp": "11/15/26", "desc": "WEWORK OFFICE RENT NOVEMBER", "amount": -1250.00},
    {"date": "2026-11-18", "disp": "11/18/26", "desc": "FEDEX OFFICE #1120 DALLAS TX", "amount": -74.35},
    {"date": "2026-11-22", "disp": "11/22/26", "desc": "MAILCHIMP MONTHLY BILLING", "amount": -35.00},
    {"date": "2026-11-25", "disp": "11/25/26", "desc": "AMAZON WEB SERVICES SEATTLE WA", "amount": -319.90},
    {"date": "2026-11-29", "disp": "11/29/26", "desc": "STATE FARM BUSINESS INSURANCE", "amount": -185.00},
    {"date": "2026-11-30", "disp": "11/30/26", "desc": "Monthly Maintenance Fee", "amount": -16.00},
]
bofa_txs = bofa_dep + bofa_wd
bp1 = [
    (48, 750, 14, "Bank of America Advantage Business Checking"),
    (48, 732, 10, "for November 1, 2026 to November 30, 2026"),
    (48, 714, 10, "Account number: 3340 9912 7741"),
    (48, 690, 10, "Account summary"),
    (48, 674, 9, "Beginning balance on November 1, 2026"), (470, 674, 9, "$5,400.00"),
    (48, 660, 9, "Deposits and other credits"), (470, 660, 9, "$8,200.75"),
    (48, 646, 9, "Withdrawals and other debits"), (470, 646, 9, "-$5,311.45"),
    (48, 632, 9, "Ending balance on November 30, 2026"), (470, 632, 9, "$8,289.30"),
    (48, 602, 10, "Deposits and other credits"),
    (48, 586, 9, "Date"), (120, 586, 9, "Description"), (480, 586, 9, "Amount"),
]
y = 568
for tx in bofa_dep:
    bp1.extend([(48, y, 9, tx["disp"]), (120, y, 9, tx["desc"]), (480, y, 9, f"{tx['amount']:,.2f}")])
    y -= 16
bp1.extend([(48, y - 4, 9, "Total deposits and other credits"), (480, y - 4, 9, "$8,200.75")])
y -= 28
bp1.append((48, y, 10, "Withdrawals and other debits"))
y -= 16
bp1.extend([(48, y, 9, "Date"), (120, y, 9, "Description"), (480, y, 9, "Amount")])
y -= 18
for tx in bofa_wd:
    bp1.extend([(48, y, 9, tx["disp"]), (120, y, 9, tx["desc"]), (480, y, 9, f"{tx['amount']:,.2f}")])
    y -= 16
bp1.extend([(48, y - 4, 9, "Total withdrawals and other debits"), (480, y - 4, 9, "-$5,311.45")])
with open(os.path.join(OUT_DIR, "02-bofa-checking-split-sections.pdf"), "wb") as f:
    f.write(build_text_pdf([bp1]))
register("02-bofa-checking-split-sections.pdf", "PDF - Sectioned Checking (No Running Balance)", "Bank of America Checking", "reconciled", bofa_txs, 5400.00, 8289.30, notes="Sectioned Deposits/Withdrawals layout with summary totals and no running balance column.")

# 03. Wells Fargo dual unsigned columns
wf_txs = [
    {"date": "2026-09-02", "disp": "9/2", "desc": "Direct Deposit Square Inc Settlement", "amount": 2890.00},
    {"date": "2026-09-04", "disp": "9/4", "desc": "Check 2041 Warehouse Lease", "amount": -1800.00},
    {"date": "2026-09-06", "disp": "9/6", "desc": "Purchase authorized on 09/05 Home Depot", "amount": -214.65},
    {"date": "2026-09-09", "disp": "9/9", "desc": "Online Transfer From Savings x9912", "amount": 1000.00},
    {"date": "2026-09-12", "disp": "9/12", "desc": "PG&E Utility AutoPay", "amount": -162.40},
    {"date": "2026-09-15", "disp": "9/15", "desc": "Direct Deposit Square Inc Settlement", "amount": 3145.80},
    {"date": "2026-09-18", "disp": "9/18", "desc": "Comcast Business Cable", "amount": -129.95},
    {"date": "2026-09-21", "disp": "9/21", "desc": "Zoom Video Communications", "amount": -15.99},
    {"date": "2026-09-24", "disp": "9/24", "desc": "Check 2042 Bookkeeper Retainer", "amount": -450.00},
    {"date": "2026-09-26", "disp": "9/26", "desc": "Direct Deposit Square Inc Settlement", "amount": 1980.00},
    {"date": "2026-09-28", "disp": "9/28", "desc": "USPS Postage Click-N-Ship", "amount": -48.20},
    {"date": "2026-09-30", "disp": "9/30", "desc": "Monthly Service Fee", "amount": -10.00},
]
wf_bal = 6200.00
wp1 = [
    (48, 750, 14, "Wells Fargo Business Choice Checking"),
    (48, 732, 10, "September 30, 2026  Page 1 of 1"),
    (48, 712, 9, "Beginning balance on 9/1"), (490, 712, 9, "6,200.00"),
    (48, 696, 9, "Ending balance on 9/30"), (490, 696, 9, "12,384.61"),
    (48, 668, 10, "Transaction history"),
    (48, 650, 9, "Date"), (96, 650, 9, "Description"),
    (345, 650, 9, "Deposits/Additions"), (430, 650, 9, "Withdrawals/Subtractions"), (515, 650, 9, "Ending daily balance"),
]
y = 630
for tx in wf_txs:
    wf_bal = round(wf_bal + tx["amount"], 2)
    wp1.extend([(48, y, 9, tx["disp"]), (96, y, 9, tx["desc"])])
    wp1.append((355 if tx["amount"] >= 0 else 445, y, 9, f"{abs(tx['amount']):,.2f}"))
    wp1.append((515, y, 9, f"{wf_bal:,.2f}"))
    y -= 18
with open(os.path.join(OUT_DIR, "03-wells-fargo-checking-debit-credit-cols.pdf"), "wb") as f:
    f.write(build_text_pdf([wp1]))
register("03-wells-fargo-checking-debit-credit-cols.pdf", "PDF - Dual Unsigned Columns", "Wells Fargo Checking", "reconciled", wf_txs, 6200.00, wf_bal, notes="Separate unsigned Deposits and Withdrawals columns + daily balance.")

# 04. Amex Credit Card PDF (statement prints charges positive -> normalized to negative in QBO)
amex_raw = [
    {"date": "2026-10-02", "disp": "10/02/26", "desc": "UBER TRIP SAN FRANCISCO CA", "raw": 34.80},
    {"date": "2026-10-04", "disp": "10/04/26", "desc": "WHOLE FOODS MARKET AUSTIN TX", "raw": 128.45},
    {"date": "2026-10-07", "disp": "10/07/26", "desc": "AUTOPAY PAYMENT - THANK YOU", "raw": -1200.00},
    {"date": "2026-10-10", "disp": "10/10/26", "desc": "UNITED AIRLINES HOUSTON TX", "raw": 389.00},
    {"date": "2026-10-12", "disp": "10/12/26", "desc": "HILTON GARDEN INN CHICAGO IL", "raw": 442.18},
    {"date": "2026-10-15", "disp": "10/15/26", "desc": "GITHUB INC SAN FRANCISCO CA", "raw": 21.00},
    {"date": "2026-10-18", "disp": "10/18/26", "desc": "HOTEL CREDIT ADJUSTMENT", "raw": -45.00},
    {"date": "2026-10-21", "disp": "10/21/26", "desc": "STARBUCKS #1422 CHICAGO IL", "raw": 14.65},
    {"date": "2026-10-25", "disp": "10/25/26", "desc": "VERCEL INC PRO SUBSCRIPTION", "raw": 20.00},
    {"date": "2026-10-28", "disp": "10/28/26", "desc": "NOTION LABS INC", "raw": 16.00},
]
ap1 = [
    (48, 750, 14, "American Express Business Gold Card"),
    (48, 732, 10, "Closing Date 10/31/26"),
    (48, 710, 9, "Previous Balance"), (470, 710, 9, "$1,200.00"),
    (48, 694, 9, "Payments/Credits"), (470, 694, 9, "-$1,245.00"),
    (48, 678, 9, "New Charges"), (470, 678, 9, "$1,066.08"),
    (48, 662, 9, "New Balance"), (470, 662, 9, "$1,021.08"),
    (48, 632, 10, "Account Activity"),
    (48, 614, 9, "Date"), (120, 614, 9, "Description"), (470, 614, 9, "Amount"),
]
y = 594
for tx in amex_raw:
    ap1.extend([(48, y, 9, tx["disp"]), (120, y, 9, tx["desc"]), (470, y, 9, fmt_amt(tx["raw"]))])
    y -= 18
with open(os.path.join(OUT_DIR, "04-amex-credit-card-statement.pdf"), "wb") as f:
    f.write(build_text_pdf([ap1]))
# Normalized QuickBooks Credit Card convention: charges negative, payments positive, liability balance negative
amex_qbo_expected = [{"date": t["date"], "desc": t["desc"], "amount": round(-t["raw"], 2)} for t in amex_raw]
register("04-amex-credit-card-statement.pdf", "PDF - Credit Card Statement", "American Express Business Gold", "reconciled", amex_qbo_expected, -1200.00, -1021.08, notes="Auto-detected as Credit Card (BID 3101); signs normalized to QuickBooks convention (charges negative, payments positive, ledger balance -1021.08).")

# 05. Cross-Year Dec 2025 -> Jan 2026 PDF
cy_txs = [
    {"date": "2025-12-18", "disp": "12/18", "desc": "Stripe Payout Year-End #7701", "amount": 2500.00},
    {"date": "2025-12-22", "disp": "12/22", "desc": "Holiday Team Lunch Catering", "amount": -320.00},
    {"date": "2025-12-29", "disp": "12/29", "desc": "AWS December Infrastructure", "amount": -198.40},
    {"date": "2025-12-31", "disp": "12/31", "desc": "Monthly Interest Credit", "amount": 12.15},
    {"date": "2026-01-03", "disp": "01/03", "desc": "January Office Lease Payment", "amount": -1500.00},
    {"date": "2026-01-06", "disp": "01/06", "desc": "Client Retainer Acme Corp", "amount": 3000.00},
    {"date": "2026-01-10", "disp": "01/10", "desc": "Google Cloud Platform", "amount": -84.25},
    {"date": "2026-01-13", "disp": "01/13", "desc": "CPA Tax Prep Deposit", "amount": -450.00},
]
cy_bal = 8000.00
cp1 = [
    (48, 750, 14, "FIRST REPUBLIC / CHASE CHECKING STATEMENT"),
    (48, 732, 10, "Statement Period: December 15, 2025 through January 14, 2026"),
    (48, 708, 9, "Beginning Balance"), (470, 708, 9, "$8,000.00"),
    (48, 692, 9, "Ending Balance"), (470, 692, 9, "$10,959.50"),
    (48, 662, 9, "DATE"), (110, 662, 9, "DESCRIPTION"), (415, 662, 9, "AMOUNT"), (500, 662, 9, "BALANCE"),
]
y = 642
for tx in cy_txs:
    cy_bal = round(cy_bal + tx["amount"], 2)
    cp1.extend([(48, y, 9, tx["disp"]), (110, y, 9, tx["desc"]), (415, y, 9, f"{tx['amount']:,.2f}"), (500, y, 9, f"{cy_bal:,.2f}")])
    y -= 18
with open(os.path.join(OUT_DIR, "05-cross-year-dec-jan.pdf"), "wb") as f:
    f.write(build_text_pdf([cp1]))
register("05-cross-year-dec-jan.pdf", "PDF - Cross-Year Statement", "Chase Cross-Year Checking", "reconciled", cy_txs, 8000.00, cy_bal, notes="MM/DD rows resolve Dec to 2025 and Jan to 2026 automatically.")

# 06. UK Barclays DD/MM/YYYY GBP PDF
uk_txs = [
    {"date": "2026-10-03", "disp": "03/10/2026", "desc": "FASTER PAYMENT CLIENT LONDON LTD", "amount": 2400.00},
    {"date": "2026-10-08", "disp": "08/10/2026", "desc": "DIRECT DEBIT BT BUSINESS", "amount": -64.50},
    {"date": "2026-10-14", "disp": "14/10/2026", "desc": "CARD PAYMENT TFL TRAVEL", "amount": -28.90},
    {"date": "2026-10-19", "disp": "19/10/2026", "desc": "XERO UK SUBSCRIPTION", "amount": -36.00},
    {"date": "2026-10-22", "disp": "22/10/2026", "desc": "FASTER PAYMENT CONSULTING INV 88", "amount": 1250.00},
    {"date": "2026-10-28", "disp": "28/10/2026", "desc": "HMRC VAT DIRECT DEBIT", "amount": -610.00},
]
uk_bal = 4000.00
up1 = [
    (48, 750, 14, "BARCLAYS BUSINESS CURRENT ACCOUNT"),
    (48, 732, 10, "Statement Period: 01/10/2026 to 31/10/2026"),
    (48, 710, 9, "Opening Balance"), (470, 710, 9, "GBP 4,000.00"),
    (48, 694, 9, "Closing Balance"), (470, 694, 9, "GBP 6,910.60"),
    (48, 664, 9, "Date"), (125, 664, 9, "Description"), (415, 664, 9, "Amount"), (500, 664, 9, "Balance"),
]
y = 644
for tx in uk_txs:
    uk_bal = round(uk_bal + tx["amount"], 2)
    up1.extend([(48, y, 9, tx["disp"]), (125, y, 9, tx["desc"]), (415, y, 9, f"{tx['amount']:,.2f}"), (500, y, 9, f"{uk_bal:,.2f}")])
    y -= 18
with open(os.path.join(OUT_DIR, "06-uk-barclays-dmy.pdf"), "wb") as f:
    f.write(build_text_pdf([up1]))
register("06-uk-barclays-dmy.pdf", "PDF - UK DD/MM/YYYY + GBP", "Barclays Business UK", "reconciled", uk_txs, 4000.00, uk_bal, {"preferDMY": True}, notes="Displays £ in UI and exports <CURDEF>GBP</CURDEF> in .qbo.")

# 07. Standard Chase CSV
csv7_txs = [
    {"date": "2026-10-01", "desc": "STRIPE PAYOUT, BATCH #101", "amount": 5100.00},
    {"date": "2026-10-02", "desc": "AWS CLOUD SERVICES", "amount": -310.45},
    {"date": "2026-10-04", "desc": "AT&T & CO FIBER", "amount": -95.00},
    {"date": "2026-10-06", "desc": "GUSTO PAYROLL", "amount": -2800.00},
    {"date": "2026-10-09", "desc": "CLIENT INVOICE #2091", "amount": 2200.00},
    {"date": "2026-10-11", "desc": "OFFICE DEPOT #0412", "amount": -142.30},
    {"date": "2026-10-14", "desc": "ADOBE CREATIVE CLOUD", "amount": -59.99},
    {"date": "2026-10-16", "desc": "CHECK #1099 RENT", "amount": -1600.00},
    {"date": "2026-10-18", "desc": "PAYPAL MERCHANT XFER", "amount": 780.25},
    {"date": "2026-10-20", "desc": "CLOUDFLARE PRO", "amount": -20.00},
    {"date": "2026-10-22", "desc": "UPS SHIPPING", "amount": -41.80},
    {"date": "2026-10-24", "desc": "GOOGLE WORKSPACE", "amount": -43.20},
    {"date": "2026-10-26", "desc": "STRIPE PAYOUT, BATCH #102", "amount": 3450.00},
    {"date": "2026-10-28", "desc": "LINEAR APP TEAM", "amount": -32.00},
    {"date": "2026-10-30", "desc": "MONTHLY FEE", "amount": -15.00},
]
c7_bal = 12000.00
lines = ["Details,Posting Date,Description,Amount,Type,Balance,Check or Slip #"]
for tx in csv7_txs:
    c7_bal = round(c7_bal + tx["amount"], 2)
    mm, dd, yy = tx["date"][5:7], tx["date"][8:10], tx["date"][0:4]
    lines.append(f'{"CREDIT" if tx["amount"] >= 0 else "DEBIT"},{mm}/{dd}/{yy},"{tx["desc"]}",{tx["amount"]:.2f},ACH,{c7_bal:.2f},{"1099" if "1099" in tx["desc"] else ""}')
with open(os.path.join(OUT_DIR, "07-chase-csv-standard.csv"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
register("07-chase-csv-standard.csv", "CSV - Standard Chase Export", "Chase CSV", "reconciled", csv7_txs, 12000.00, c7_bal, notes="Quoted commas inside description and check number column.")

# 08. BofA CSV with 5-row summary preamble + beginning balance row
bofa_csv_txs = [
    {"date": "2026-11-02", "desc": "SHOPIFY PAYOUT", "amount": 1850.00},
    {"date": "2026-11-04", "desc": "VERIZON WIRELESS", "amount": -115.20},
    {"date": "2026-11-07", "desc": "AWS BILLING", "amount": -240.50},
    {"date": "2026-11-11", "desc": "CLIENT WIRE PAYMENT", "amount": 3200.00},
    {"date": "2026-11-15", "desc": "STUDIO RENT", "amount": -1400.00},
    {"date": "2026-11-18", "desc": "FEDEX SHIPPING", "amount": -62.10},
    {"date": "2026-11-21", "desc": "STRIPE PAYOUT", "amount": 1120.75},
    {"date": "2026-11-24", "desc": "NOTION SUBSCRIPTION", "amount": -16.00},
    {"date": "2026-11-26", "desc": "INSURANCE AUTOPAY", "amount": -190.00},
    {"date": "2026-11-28", "desc": "OFFICE SUPPLIES", "amount": -88.45},
    {"date": "2026-11-29", "desc": "CLIENT DEPOSIT", "amount": 650.00},
    {"date": "2026-11-30", "desc": "MONTHLY FEE", "amount": -16.00},
]
b8_bal = 5000.00
b8_lines = [
    "Description,,Summary Amt.",
    'Beginning balance as of 11/01/2026,,"5,000.00"',
    'Total credits,,"6,820.75"',
    'Total debits,,"-2,128.25"',
    'Ending balance as of 11/30/2026,,"9,692.50"',
    "",
    "Date,Description,Amount,Running Bal.",
    '11/01/2026,"Beginning balance as of 11/01/2026",,"5,000.00"',
]
for tx in bofa_csv_txs:
    b8_bal = round(b8_bal + tx["amount"], 2)
    mm, dd, yy = tx["date"][5:7], tx["date"][8:10], tx["date"][0:4]
    b8_lines.append(f'{mm}/{dd}/{yy},"{tx["desc"]}","{tx["amount"]:,.2f}","{b8_bal:,.2f}"')
with open(os.path.join(OUT_DIR, "08-bofa-csv-preamble.csv"), "w", encoding="utf-8") as f:
    f.write("\n".join(b8_lines) + "\n")
register("08-bofa-csv-preamble.csv", "CSV - BofA Summary Preamble", "Bank of America CSV", "reconciled", bofa_csv_txs, 5000.00, b8_bal, notes="Skips 5 summary header rows and non-transaction Beginning Balance row.")

# 09. Split Debit/Credit UK CSV (10 rows = free full export)
split_csv_txs = [
    {"date": "2026-10-02", "desc": "Client Retainer UK", "amount": 1800.00},
    {"date": "2026-10-05", "desc": "Trainline Ticket", "amount": -42.50},
    {"date": "2026-10-09", "desc": "Coworking Desk Pass", "amount": -250.00},
    {"date": "2026-10-12", "desc": "Stripe UK Payout", "amount": 920.00},
    {"date": "2026-10-15", "desc": "Cloud Hosting Invoice", "amount": -118.00},
    {"date": "2026-10-18", "desc": "Coffee Client Meeting", "amount": -12.80},
    {"date": "2026-10-21", "desc": "Software License", "amount": -79.00},
    {"date": "2026-10-24", "desc": "Consulting Balance", "amount": 1150.00},
    {"date": "2026-10-27", "desc": "Accountant Monthly", "amount": -180.00},
    {"date": "2026-10-30", "desc": "Bank Fee", "amount": -8.50},
]
s9_bal = 3000.00
s9_lines = ["Transaction Date,Narrative,Debit,Credit,Balance"]
for tx in split_csv_txs:
    s9_bal = round(s9_bal + tx["amount"], 2)
    yy, mm, dd = tx["date"].split("-")
    deb = f"{abs(tx['amount']):.2f}" if tx["amount"] < 0 else ""
    crd = f"{tx['amount']:.2f}" if tx["amount"] >= 0 else ""
    s9_lines.append(f"{dd}/{mm}/{yy},{tx['desc']},{deb},{crd},{s9_bal:.2f}")
with open(os.path.join(OUT_DIR, "09-split-debit-credit-uk.csv"), "w", encoding="utf-8") as f:
    f.write("\n".join(s9_lines) + "\n")
register("09-split-debit-credit-uk.csv", "CSV - Split Debit/Credit + DD/MM", "UK Split-Col CSV", "reconciled", split_csv_txs, 3000.00, s9_bal, {"preferDMY": True}, notes="10 rows; fits in free full export tier.")

# 10. High-volume 1,050-row CSV (triggers QBO auto-split)
big_txs = []
big_bal = 25000.00
big_lines = ["Date,Description,Amount,Balance"]
d0 = date(2026, 1, 1)
for i in range(1050):
    dt = d0 + timedelta(days=i // 3)
    amt = 125.00 if i % 5 == 0 else -24.50
    big_bal = round(big_bal + amt, 2)
    desc = f"SYNTHETIC MERCHANT TX #{i + 1:04d} REF-{i * 17:06d}"
    big_txs.append({"date": dt.isoformat(), "desc": desc, "amount": amt})
    big_lines.append(f"{dt.strftime('%m/%d/%Y')},{desc},{amt:.2f},{big_bal:.2f}")
with open(os.path.join(OUT_DIR, "10-large-qbo-autosplit-1050rows.csv"), "w", encoding="utf-8") as f:
    f.write("\n".join(big_lines) + "\n")
register("10-large-qbo-autosplit-1050rows.csv", "CSV - High-Volume Auto-Split", "High-Volume CSV", "reconciled", big_txs, 25000.00, big_bal, notes="Triggers QuickBooks Online <=340 KB / <=950 rows auto-split into 2 parts.")

# 11. Scanned image-only PDF
with open(os.path.join(OUT_DIR, "11-scanned-image-only.pdf"), "wb") as f:
    f.write(build_scanned_image_pdf())
register("11-scanned-image-only.pdf", "Negative - Scanned Image PDF", "Scanned PDF", "scanned_error", [], notes="0 text layer; flagged immediately instead of cloud OCR guessing.")

# 12. Non-statement business invoice PDF
inv_p1 = [
    (48, 740, 16, "ACME DESIGN STUDIO - INVOICE #INV-2026-089"),
    (48, 716, 10, "Issue Date: October 15, 2026   Due Date: November 14, 2026"),
    (48, 690, 10, "Bill To: Northstar Consulting LLC, 400 Congress Ave, Austin TX 78701"),
    (48, 650, 10, "Item Description                                   Qty      Rate      Total"),
    (48, 630, 10, "Website UX Audit & Wireframes                       1    $1,500.00  $1,500.00"),
    (48, 610, 10, "Brand Style Guide Update                            1      $750.00    $750.00"),
    (48, 575, 11, "Subtotal: $2,250.00   Tax (0%): $0.00   Total Due: $2,250.00"),
]
with open(os.path.join(OUT_DIR, "12-non-statement-invoice.pdf"), "wb") as f:
    f.write(build_text_pdf([inv_p1]))
register("12-non-statement-invoice.pdf", "Negative - Non-Statement Invoice", "Invoice PDF", "no_transactions", [], notes="Returns clean warning; zero hallucinated transactions.")

# 13. Corrupted / truncated PDF
with open(os.path.join(OUT_DIR, "13-corrupted-truncated.pdf"), "wb") as f:
    f.write(b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\nTRUNCATED_GARBAGE")
register("13-corrupted-truncated.pdf", "Negative - Corrupted PDF", "Corrupted PDF", "parse_error", [], notes="Returns clean Parse error without locking UI.")

# 14. Citi sectioned PDF with unsigned positive withdrawals
citi_txs = [
    {"date": "2026-11-03", "desc": "STRIPE SETTLEMENT", "amount": 2500.00},
    {"date": "2026-11-15", "desc": "CLIENT ACH DEPOSIT", "amount": 1200.00},
    {"date": "2026-11-05", "desc": "OFFICE RENT ACH", "amount": -1500.00},
    {"date": "2026-11-12", "desc": "AWS CLOUD BILLING", "amount": -450.00},
    {"date": "2026-11-24", "desc": "VERIZON BUSINESS", "amount": -300.00},
]
citi_p1 = [
    (48, 750, 14, "CITI BUSINESS CHECKING STATEMENT"),
    (48, 732, 10, "Statement Period: November 1, 2026 - November 30, 2026"),
    (48, 710, 9, "Beginning Balance"), (470, 710, 9, "$5,000.00"),
    (48, 694, 9, "Ending Balance"), (470, 694, 9, "$6,450.00"),
    (48, 664, 10, "Deposits and Credits"),
    (48, 646, 9, "Date"), (120, 646, 9, "Description"), (470, 646, 9, "Amount"),
    (48, 628, 9, "11/03/2026"), (120, 628, 9, "STRIPE SETTLEMENT"), (470, 628, 9, "2,500.00"),
    (48, 610, 9, "11/15/2026"), (120, 610, 9, "CLIENT ACH DEPOSIT"), (470, 610, 9, "1,200.00"),
    (48, 578, 10, "Withdrawals and Debits"),
    (48, 560, 9, "Date"), (120, 560, 9, "Description"), (470, 560, 9, "Amount"),
    (48, 542, 9, "11/05/2026"), (120, 542, 9, "OFFICE RENT ACH"), (470, 542, 9, "1,500.00"),
    (48, 524, 9, "11/12/2026"), (120, 524, 9, "AWS CLOUD BILLING"), (470, 524, 9, "450.00"),
    (48, 506, 9, "11/24/2026"), (120, 506, 9, "VERIZON BUSINESS"), (470, 506, 9, "300.00"),
]
with open(os.path.join(OUT_DIR, "14-citi-sectioned-unsigned.pdf"), "wb") as f:
    f.write(build_text_pdf([citi_p1]))
register("14-citi-sectioned-unsigned.pdf", "PDF - Unsigned Sectioned Checking", "Citibank Checking", "reconciled", citi_txs, 5000.00, 6450.00, notes="Withdrawals section prints positive amounts; engine infers negative signs via section header and detects Citibank BID 2102.")

# 15. Chase Credit Card CSV where charges are already negative (anti-double-inversion guard)
cc_csv_txs = [
    {"date": "2026-10-02", "desc": "UBER TRIP SAN FRANCISCO CA", "amount": -34.80},
    {"date": "2026-10-04", "desc": "WHOLE FOODS MARKET", "amount": -128.45},
    {"date": "2026-10-07", "desc": "AUTOPAY PAYMENT - THANK YOU", "amount": 1200.00},
    {"date": "2026-10-10", "desc": "UNITED AIRLINES", "amount": -389.00},
    {"date": "2026-10-15", "desc": "GITHUB INC", "amount": -21.00},
]
with open(os.path.join(OUT_DIR, "15-chase-cc-already-negative.csv"), "w", encoding="utf-8") as f:
    f.write(
        "\n".join(
            [
                "Transaction Date,Post Date,Description,Category,Type,Amount",
                "10/02/2026,10/03/2026,UBER TRIP SAN FRANCISCO CA,Travel,Sale,-34.80",
                "10/04/2026,10/05/2026,WHOLE FOODS MARKET,Groceries,Sale,-128.45",
                "10/07/2026,10/07/2026,AUTOPAY PAYMENT - THANK YOU,,Payment,1200.00",
                "10/10/2026,10/11/2026,UNITED AIRLINES,Travel,Sale,-389.00",
                "10/15/2026,10/16/2026,GITHUB INC,Business,Sale,-21.00",
            ]
        )
        + "\n"
    )
register("15-chase-cc-already-negative.csv", "CSV - Credit Card (Already Negative Charges)", "Chase Credit Card CSV", "unverified", cc_csv_txs, notes="Charges already signed negative; verifies Credit Card mode does NOT double-invert or emit false sign warnings.")

with open(os.path.join(OUT_DIR, "manifest.json"), "w", encoding="utf-8") as f:
    json.dump(manifest, f, indent=2)

print(f"Generated {len(manifest)} synthetic benchmark files in {OUT_DIR}")
