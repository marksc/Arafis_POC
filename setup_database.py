#!/usr/bin/env python3
"""
Setup DuckDB database from transaction CSV files
One-time setup to create the database for chat POC
"""

import duckdb
import os
from datetime import datetime

def setup_database():
    """Create DuckDB database from CSV files"""

    print("\n" + "="*70)
    print("SETTING UP DUCKDB DATABASE")
    print("="*70 + "\n")

    # Create data directory if it doesn't exist
    os.makedirs('data', exist_ok=True)

    # Connect to DuckDB (creates file if doesn't exist)
    db_path = 'data/restaurant.duckdb'
    con = duckdb.connect(db_path)

    print(f"Database path: {db_path}")

    # Check if CSV exists
    csv_path = 'statements/ALL_TRANSACTIONS_categorized.csv'
    if not os.path.exists(csv_path):
        print(f"ERROR: {csv_path} not found!")
        return

    print(f"Loading data from: {csv_path}")

    # Create transactions table from CSV
    con.execute(f"""
        CREATE OR REPLACE TABLE transactions AS
        SELECT * FROM read_csv_auto('{csv_path}')
    """)

    # Get stats
    count = con.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]
    date_range = con.execute("""
        SELECT
            MIN(date) as first_date,
            MAX(date) as last_date
        FROM transactions
    """).fetchone()

    total_revenue = con.execute("""
        SELECT SUM(credit) FROM transactions WHERE credit > 0
    """).fetchone()[0]

    print(f"\n✓ Database created successfully!")
    print(f"\nSTATISTICS:")
    print(f"  Total transactions: {count:,}")
    print(f"  Date range: {date_range[0]} to {date_range[1]}")
    print(f"  Total revenue: ₦{total_revenue:,.2f}")

    # Create some useful indexes
    print("\nCreating indexes...")
    con.execute("CREATE INDEX IF NOT EXISTS idx_date ON transactions(date)")
    con.execute("CREATE INDEX IF NOT EXISTS idx_category ON transactions(category)")
    print("✓ Indexes created")

    # Test query
    print("\nTesting query...")
    result = con.execute("""
        SELECT
            category,
            COUNT(*) as count,
            SUM(credit) as revenue
        FROM transactions
        WHERE credit > 0
        GROUP BY category
        ORDER BY revenue DESC
        LIMIT 5
    """).df()

    print("\nTop 5 revenue categories:")
    print(result.to_string(index=False))

    con.close()

    print("\n" + "="*70)
    print("DATABASE SETUP COMPLETE")
    print("="*70)
    print(f"\nYou can now run: python chat_bot.py")

if __name__ == "__main__":
    setup_database()
