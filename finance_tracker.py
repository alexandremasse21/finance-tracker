"""
Personal Finance Tracker
========================
Reads CSV columns (flexible - see COLUMN_ALIASES below):
    date, description, amount, category (category is optional)
    
Usage:
    python finance_tracker.py transactions.csv
    python finance_tracker.py transactions.csv --month 2026-06
    python finance_tracker.py transactions.csv --category food
    python finance_tracker.py t1.csv t2.csv # merge multiple files
"""

import csv
import sys
import argparse
from datetime import datetime
from collections import defaultdict
from pathlib import Path


# --------------------------------------------------------------------------
# Column names aliases - maps common header variants to canonical names 
# --------------------------------------------------------------------------
COLUMN_ALIASES = {
    "date": ['date', 'transaction date', 'trans date', 'posted date', 'tine'],
    "description": ['description', 'desc', 'merchant', 'payee', 'name', 'memo', 'details'],
    "amount": ['amount', 'debit', 'credit', 'sum', 'value', 'price'],
    "category": ['category', 'cat', 'type', 'label', 'group'],
}

# Spending categories auto-assigned by keyword matching (if no category column)
AUTO_CATEGORIES = {
    "Food & Drinking": ["restaurant", "cafe", "coffee", "pizza", "sushi", "burger",
                        "mcdonalds", "starbucks", "tim hortons", "subway", "food", "dining"],
    "Groceries": ["grocery", "supermarket", "whole foods", "metro", "iga",
                  "maxi", "provigo", "costco", "walmart"],
    "Transport": ["uber", "lyft", "taxi", "transit", "bus", "metro", "parking",
                  "gas station", "petrol", "fuel", "esso", "shell"],
    "Shopping": ["amazon", "shopify", "mall", "boutique", "clothing", "zara",
                 "h&m", "ikea", "bestbuy", "apple store"],
    "Health": ["pharmacy", "drugstore", "jean coutu", "shoppers", "medical",
               "dentist", "clinic", "hospital", "gym", "fitness"],
    "Entertainment": ["netflix", "spotify", "cinema", "theatre", "concert", "steam",
                      "playstation", "xbox", "game", "streaming"],
    "Utilities": ["hydro", "electric", "internet", "bell", "rogers", "videotron",
                  "phone", "mobile", "hydro-québec", "natural gas"],
    "Housing": ["rent", "mortgage", "condo", "insurance", "property"],
    "Travel": ["airbnb", "hotel", "airline", "flight", "via rail", "air canada",
               "expedia", "booking.com"],
    "Income": ["salary", "payroll", "deposit", "transfer in", "direct deposit",
               "refund", "credit"],
}


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------

def resolve_columns(headers: list[str]) -> dict[str, str | None]:
    """Map canonical names -> actual header in the CSV (or None if missing)."""
    lower_headers = {h.lower().strip(): h for h in headers}
    mapping = {}
    for canonical, aliases in COLUMN_ALIASES.items():
        found = next((lower_headers[a] for a in aliases if a in lower_headers), None)
        mapping[canonical] = found
    return mapping

def parse_amount(raw: str) -> float:
    """Parse amounts like '$1,234,56', '-45.00', '(12.50)'."""
    raw = raw.strip().replace(",", "").replace("$", "").replace("CAD", "").replace("USD", "")
    if raw.startswith("(") and raw.endswith(")"): # accounting negatives
        raw = "-" + raw[1:-1]
    try:
        return float(raw)
    except ValueError:
        return 0.0
    
def parse_date(raw: str) -> datetime | None:
    """Try common date formats."""
    formats = ["%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y", "%m-%d-%Y",
               "%b %d, %Y", "%d %b %Y", "%Y/%m/%d"]
    for fmt in formats:
        try:
            return datetime.strptime(raw.strip(), fmt)
        except ValueError:
            continue
    return None

def auto_categorize(description: str) -> str:
    """Assign a category based on keywords in the description."""
    desc_lower = description.lower()
    for category, keywords in AUTO_CATEGORIES.items():
        if any(kw in desc_lower for kw in keywords):
            return category
    return "Other"


# --------------------------------------------------------------------------
# Core: load CSV
# --------------------------------------------------------------------------

def load_csv(filepath: str) -> list[dict]:
    """Load a CSV file into a list of normalised transaction dicts."""
    transactions = []
    path = Path(filepath)
    if not path.exists():
        print(f"  x File not found: {filepath}")
        return transactions
    
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        headers = reader.fieldnames or []
        col = resolve_columns(headers)
        
        if col["date"] is None or col["amount"] is None:
            print(f"  x Could not find 'date' or 'amount' columns in {path.name}")
            print(f"    Headers found: {headers}")
            return transactions
        
        for i, row in enumerate(reader, start=2):
            date = parse_date(row.get(col["date"], ""))
            if date is None:
                continue # skip unparseable rows
            
            amount = parse_amount(row.get(col["amount"], "0"))
            desc = row.get(col["description"] or "", "").strip() if col["description"] else ""
            
            # Use CSV category if available, otherwise auto-detect
            if col["category"] and row.get(col["category"], "").strip():
                category = row[col["category"]].strip()
            else:
                category = auto_categorize(desc)
                
            transactions.append({
                "date": date,
                "description": desc,
                "amount": amount,
                "category": category,
                "source": path.name,
            })
    return transactions


# --------------------------------------------------------------------------
# Summaries
# --------------------------------------------------------------------------

def _divider(char="-", width=52):
    return char * width

def summarize_overall(txns: list[dict]) -> None:
    """Print overall income vs. expenses."""
    if not txns:
        print("No transactions to summarise.")
        return
    
    income = sum(t["amount"] for t in txns if t["amount"] > 0)
    expenses = sum(t["amount"] for t in txns if t["amount"] < 0)
    net = income + expenses
    
    dates = [t["date"] for t in txns]
    start, end = min(dates).strftime("%b %d, %Y"), max(dates).strftime("%b %d, %Y")
    
    print()
    print(_divider("="))
    print(f"  FINANCE SUMMARY  ({start} -> {end})")
    print(_divider("="))
    print(f"  Transactions : {len(txns):>10,}")
    print(f"  Income       : {income:>10,.2f}")
    print(f"  Expenses     : {expenses:>10,.2f}")
    print(_divider())
    sign = "+" if net >= 0 else ""
    print(f"   Net         : {sign}{net:>9,.2f}  {'✓ surplus' if net >= 0 else '⚠ deficit'}")
    print(_divider("="))
    
def summarise_by_category(txns: list[dict]) -> None:
    """Print spending breakdown by category."""
    expenses = [t for t in txns if t["amount"] < 0]
    if not expenses:
        print("\n  No expenses found.")
        return
    
    by_cat: dict[str, float] = defaultdict(float)
    count: dict[str, int] = defaultdict(int)
    for t in expenses:
        by_cat[t["category"]] += t["amount"]
        count[t["category"]] += 1
        
    total = sum(by_cat.values())
    sorted_cats = sorted(by_cat.items(), key=lambda x: x[1]) # most negative first
    
    print()
    print(_divider("="))
    print(f"  SPENDING BY CATEGORY")
    print(_divider("-"))
    print(f"  {'Category':<22} {'Amount':>9} {'Share':>6} {'#':>4}")
    print(_divider("-"))
    for cat, amt in sorted_cats:
        pct = amt / total * 100 if total else 0
        bar = "▓" * int(abs(pct) / 5) # 1 block per 5%
        print(f"  {cat:<22} {amt:>9,.2f}  {pct:>5.1f}%  {count[cat]:>4}  {bar}")
    print(_divider("-"))
    print(f"  {'TOTAL':<22} {total:>+9,.2f}")
    print(_divider("-"))
    
def summarise_by_month(txns: list[dict]) -> None:
    """Print month-by-month breakdown."""
    by_month: dict[str, dict] = defaultdict(lambda: {"income": 0.0, "expenses": 0.0, "n": 0})
    for t in txns:
        key = t["date"].strftime("%Y-%m")
        if t["amount"] > 0:
            by_month[key]["income"] += t["amount"]
        else:
            by_month[key]["expenses"] += t["amount"]
        by_month[key]["n"] += 1
        
    print()
    print(_divider("-"))
    print(f"  MONTHLY BREAKDOWN")
    print(_divider("-"))
    print(f"  {'Month':<12} {'Income':>10}  {'Expenses':>10}  {'Net':>10}  {'#':>4}")
    print(_divider("-"))
    for month in sorted(by_month):
        d = by_month[month]
        net = d["income"] + d["expenses"]
        sign = "+" if net >= 0 else ""
        print(f"  {month:<12} {d['income']:>+10,.2f}  {d['expenses']:>+10,.2f}"
              f"  {sign}{net:>9,.2f}  {d['n']:>4}")
        print(_divider("="))
        
def summarise_top_merchant(txns: list[dict], n: int = 10) -> None:
    """Print the top n spending merchants."""
    expenses = [t for t in txns if t["amount"] < 0 and t["description"]]
    if not expenses:
        return
    
    by_merchant: dict[str, float] = defaultdict(float)
    for t in expenses:
        by_merchant[t["description"]] += t["amount"]
        
    top = sorted(by_merchant.items(), key=lambda x: x[1])[:n]
    
    print()
    print(_divider("-"))
    print(f"  TOP {n} MERCHANTS (by spend)")
    print(_divider("-"))
    for merchant, amt in top:
        print(f"  {merchant[:35]:<35}  {amt:>+9,.2f}")
    print(_divider("-"))


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Personal finance tracker - reads CSV files and prints summaries.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    p.add_argument("files", nargs="+", help="One or more CSV transaction files")
    p.add_argument("--month", "-m", help="Filter to a specific moth, e.g. 2024-03")
    p.add_argument("--category", "-c", help="Filter to a specific category")
    p.add_argument("--top", "-t", type=int, default=10, help="Number of top merchants to show (default: 10)")
    p.add_argument("--no_merchants", action="store_true",
                   help="Skip the top merchants table")
    return p

def main():
    parser = build_parser()
    args = parser.parse_args()
    
    # Load all files
    all_txns: list[dict] = []
    for filepath in args.files:
        print(f"\nLoading: {filepath}")
        txns = load_csv(filepath)
        print(f"  → {len(txns):,} transactions loaded")
        all_txns.extend(txns)
        
    if not all_txns:
        print("\nNo transactions found. Check your CSV headers match expected columns.")
        sys.exit(1)
        
    # Apply filters
    if args.month:
        all_txns = [t for t in all_txns if t["date"].strftime("%Y-%m") == args.month]
        print(f"\nFiltered to month: {args.month}  ({len(all_txns):,} transactions)")
        
    if args.category:
        all_txns = [t for t in all_txns if args.category.lower() in t["category"].lower()]
        print(f"Filtered to category: {args.category}  ({len(all_txns):,} transactions)")
        
    if not all_txns:
        print("No transactions match the selected filters.")
        sys.exit(0)
        
    # Print summaries
    summarize_overall(all_txns)
    summarise_by_month(all_txns)
    summarise_by_category(all_txns)
    if not args.no_merchants:
        summarise_top_merchant(all_txns, n=args.top)
    print()
    

if __name__ == "__main__":
    main()
