# QuickBooks Web Connect (.QBO) Verified INTU.BID Bank Codes & OFX 1.02 Reference

> Technical cheat sheet for bookkeepers, CPAs, and developers troubleshooting QuickBooks Online / Desktop `.qbo` imports (`OL-222` / `OL-332` errors, 350 KB upload limits, and verified `INTU.BID` institution codes from Intuit's `fidir.txt`).

## 1. Verified Active WEB-CONNECT `INTU.BID` Table (U.S. & Canada)

> Note: Intuit periodically updates `fidir.txt`. Verify institution status against your current QuickBooks `fidir.txt`, or use universal fallback BID `3000` if an institution switches to Express Web Connect only.

| Institution | Country | `INTU.BID` | Notes |
| :--- | :---: | :---: | :--- |
| **Universal Safe Fallback / Wells Fargo** | US | `3000` | Reliable fallback for banks using Express Web Connect only (e.g., BofA, Mercury, Relay, Brex, Wise, Discover, USAA, Navy Federal) |
| **Chase** | US | `10898` | Active Web Connect |
| **Citibank** | US | `2102` | Active Web Connect |
| **American Express** | US | `3101` | Use `CREDITCARDMSGSRSV1` container for card statements |
| **Capital One 360** | US | `1236` | Checking / Savings |
| **Capital One Card Services** | US | `7492` | Credit cards |
| **U.S. Bank (Personal / Business)** | US | `1402` / `2153` | Use `2153` for business accounts |
| **PNC Bank** | US | `7138` | Active Web Connect |
| **TD Bank US** | US | `12103` | Active Web Connect |
| **Truist** | US | `15562` | Active Web Connect |
| **Fifth Third Bank** | US | `53292` | Active Web Connect |
| **Citizens Bank** | US | `118` | Active Web Connect |
| **Regions Bank** | US | `5702` | Active Web Connect |
| **Huntington Bank** | US | `11025` | Active Web Connect |
| **KeyBank** | US | `12913` | Active Web Connect |
| **Charles Schwab** | US | `3793` | Active Web Connect |
| **Ally Bank** | US | `6157` | Active Web Connect |
| **HSBC Bank USA** | US | `1270` | Active Web Connect |
| **Barclays Delaware** | US | `4351` | Credit cards |
| **RBC Royal Bank** | CA | `15` | CAD accounts |
| **TD Canada Trust** | CA | `2` | CAD accounts |
| **BMO** | CA | `1` | CAD accounts |
| **Scotiabank** | CA | `25` | CAD accounts |
| **CIBC** | CA | `5` | CAD accounts |

## 2. Minimal Valid OFX 1.02 SGML Header Checklist

QuickBooks Online and Desktop reject malformed headers with `OL-222` / `OL-332` if any of these are missing:

```text
OFXHEADER:100
DATA:OFXSGML
VERSION:102
SECURITY:NONE
ENCODING:USASCII
CHARSET:1252
COMPRESSION:NONE
OLDFILEUID:NONE
NEWFILEUID:NONE
```

Key validation rules:
1. Escape `&` in payee names (`AT&T` -> `AT&amp;T`) and strip non-ASCII characters.
2. Keep `BANKMSGSRSV1` for Checking/Savings and `CREDITCARDMSGSRSV1` for Credit Cards.
3. Generate deterministic, unique `<FITID>` keys per transaction so re-imports never duplicate rows.
4. Stay under QuickBooks Online's **`350 KB` / `~1,000` rows** practical upload cap by splitting multi-month exports chronologically.

---

- Companion browser-local PDF/CSV/Excel to `.qbo` converter (runs offline via `pdf.js`, zero file uploads): [BankStatementLocal](https://bankstatementlocal.com/)
