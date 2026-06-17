# Personal Finance Tracker
 
A command-line tool that reads your bank transaction CSV files and prints clear spending summaries — by category, by month, and by merchant.
 
No dependencies beyond Python's standard library and pandas.
 
## Example output
 
```
════════════════════════════════════════════════════
  FINANCE SUMMARY  (Jan 01, 2024 → Mar 30, 2024)
════════════════════════════════════════════════════
  Transactions :         90
  Income       :  +9,170.00
  Expenses     :  -4,812.34
────────────────────────────────────────────────────
  Net          : + 4,357.66  ✓ surplus
════════════════════════════════════════════════════
 
  SPENDING BY CATEGORY
────────────────────────────────────────────────────
  Category                  Amount   Share     #
────────────────────────────────────────────────────
  Groceries                -969.75   32.4%    12  ▓▓▓▓▓▓
  Food & Dining            -596.70   15.3%    14  ▓▓▓
  Utilities                -493.15   11.4%     6  ▓▓
  ...
```
 
## Requirements
 
- Python 3.10+
- pandas
Install pandas if you don't have it:
 
```bash
pip install pandas
```
 
## Usage
 
```bash
# Full summary
python finance_tracker.py transactions.csv
 
# Filter to one month
python finance_tracker.py transactions.csv --month 2024-03
 
# Filter to one category
python finance_tracker.py transactions.csv --category Groceries
 
# Merge multiple files (e.g. two bank accounts)
python finance_tracker.py chequing.csv savings.csv
 
# Show top 15 merchants instead of 10
python finance_tracker.py transactions.csv --top 15
 
# Skip the merchants table
python finance_tracker.py transactions.csv --no-merchants
```
 
## CSV format
 
The tool is flexible about column names. These headers (and common variants) are all recognised:
 
| Field | Accepted header names |
|---|---|
| Date | `date`, `transaction date`, `posted date`, `time` |
| Description | `description`, `merchant`, `payee`, `memo` |
| Amount | `amount`, `debit`, `credit`, `value` |
| Category | `category`, `type`, `label` *(optional)* |
 
Amounts can be formatted as `$1,234.56`, `-45.00`, or `(45.00)`. Dates can be in ISO (`2024-03-15`), US (`03/15/2024`), or several other common formats.
 
Most major Canadian and US banks export CSVs that work without any changes.
 
## Auto-categorization
 
If your CSV doesn't have a category column, transactions are automatically categorized by keyword-matching the description. Built-in categories:
 
- Food & Dining
- Groceries
- Transport
- Shopping
- Health
- Entertainment
- Utilities
- Housing
- Travel
- Income
You can also set categories manually in your CSV and they'll be used as-is.
 
## License
 
MIT