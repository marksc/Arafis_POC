#!/usr/bin/env python3
"""
Setup entities table and create DuckDB macros for common queries
"""

import duckdb

def setup_entities_and_macros():
    """Import entities and create reusable SQL macros"""

    con = duckdb.connect('data/restaurant.duckdb')

    print("="*70)
    print("SETTING UP ENTITIES TABLE AND MACROS")
    print("="*70)

    # 1. Import entities table
    print("\n[1] Importing ALL_ENTITIES.csv...")
    con.execute("""
        CREATE TABLE IF NOT EXISTS entities AS
        SELECT * FROM read_csv_auto('statements/ALL_ENTITIES.csv')
    """)

    entity_count = con.execute("SELECT COUNT(*) FROM entities").fetchone()[0]
    print(f"✓ Imported {entity_count} entities")

    # 2. Create a view that extracts entity names from transactions
    print("\n[2] Creating entity extraction view...")
    con.execute("""
        CREATE OR REPLACE VIEW transaction_entities AS
        SELECT
            t.*,
            CASE
                -- Extract name after common prefixes
                WHEN t.narration LIKE 'TRF FRM %'
                    THEN TRIM(SPLIT_PART(SPLIT_PART(t.narration, 'TRF FRM ', 2), '|', 1))
                WHEN t.narration LIKE 'FROM %'
                    THEN TRIM(SPLIT_PART(SPLIT_PART(t.narration, 'FROM ', 2), '|', 1))
                WHEN t.narration LIKE 'TRF TO %'
                    THEN TRIM(SPLIT_PART(SPLIT_PART(t.narration, 'TRF TO ', 2), '|', 1))
                WHEN t.narration LIKE 'TO %'
                    THEN TRIM(SPLIT_PART(SPLIT_PART(t.narration, 'TO ', 2), '|', 1))
                ELSE TRIM(SPLIT_PART(t.narration, '|', 1))
            END AS extracted_entity
        FROM transactions t
    """)
    print("✓ Created transaction_entities view")

    # 3. Create macro for top customers
    print("\n[3] Creating SQL macros...")

    con.execute("""
        CREATE OR REPLACE MACRO get_top_customers(limit_count := 10) AS (
            SELECT
                te.extracted_entity as customer_name,
                SUM(te.credit) as total_revenue,
                COUNT(*) as transaction_count,
                AVG(te.credit) as avg_transaction,
                MIN(te.date) as first_transaction,
                MAX(te.date) as last_transaction
            FROM transaction_entities te
            WHERE te.credit > 0
                AND te.extracted_entity IS NOT NULL
                AND te.extracted_entity != ''
                AND te.extracted_entity NOT LIKE 'FND|%'
                AND te.extracted_entity NOT LIKE '18 HOURS%'
                AND LENGTH(te.extracted_entity) > 3
            GROUP BY te.extracted_entity
            ORDER BY total_revenue DESC
            LIMIT limit_count
        )
    """)
    print("✓ Created get_top_customers() macro")

    # 4. Create macro for suspicious transactions
    con.execute("""
        CREATE OR REPLACE MACRO get_suspicious_transactions(min_risk_score := 50) AS (
            SELECT
                date,
                narration,
                CASE WHEN credit > 0 THEN credit ELSE debit END as amount,
                CASE WHEN credit > 0 THEN 'INCOMING' ELSE 'OUTGOING' END as direction,
                category,
                flags,
                CASE
                    WHEN flags LIKE '%OFF_HOURS%' THEN 40
                    ELSE 0
                END +
                CASE
                    WHEN flags LIKE '%ROUND_AMOUNT%' THEN 30
                    ELSE 0
                END +
                CASE
                    WHEN flags LIKE '%LARGE_AMOUNT%' THEN 20
                    ELSE 0
                END as risk_score
            FROM transactions
            WHERE flags IS NOT NULL AND flags != ''
            HAVING risk_score >= min_risk_score
            ORDER BY risk_score DESC, amount DESC
        )
    """)
    print("✓ Created get_suspicious_transactions() macro")

    # 5. Create macro for daily revenue
    con.execute("""
        CREATE OR REPLACE MACRO get_daily_revenue(days_back := 30) AS (
            SELECT
                CAST(date AS DATE) as day,
                DAYNAME(date) as day_of_week,
                SUM(credit) as revenue,
                COUNT(*) as transaction_count,
                AVG(credit) as avg_transaction
            FROM transactions
            WHERE credit > 0
                AND date >= CURRENT_DATE - INTERVAL '${days_back} days'
            GROUP BY day, day_of_week
            ORDER BY day DESC
        )
    """)
    print("✓ Created get_daily_revenue() macro")

    # 6. Create macro for revenue by category
    con.execute("""
        CREATE OR REPLACE MACRO get_revenue_by_category() AS (
            SELECT
                category,
                SUM(credit) as total_revenue,
                COUNT(*) as transaction_count,
                AVG(credit) as avg_amount,
                MIN(credit) as min_amount,
                MAX(credit) as max_amount
            FROM transactions
            WHERE credit > 0
            GROUP BY category
            ORDER BY total_revenue DESC
        )
    """)
    print("✓ Created get_revenue_by_category() macro")

    # Test the macros
    print("\n[4] Testing macros...")

    # Test top customers
    print("\nTop 5 customers:")
    result = con.execute("SELECT * FROM get_top_customers(5)").df()
    print(result.to_string(index=False))

    # Test suspicious transactions
    print("\nTop 5 suspicious transactions:")
    result = con.execute("SELECT * FROM get_suspicious_transactions(60) LIMIT 5").df()
    print(result[['date', 'amount', 'direction', 'risk_score']].to_string(index=False))

    con.close()

    print("\n" + "="*70)
    print("SETUP COMPLETE")
    print("="*70)
    print("\nAvailable macros:")
    print("  • get_top_customers(limit)")
    print("  • get_suspicious_transactions(min_risk_score)")
    print("  • get_daily_revenue(days_back)")
    print("  • get_revenue_by_category()")
    print("\nUsage in SQL:")
    print("  SELECT * FROM get_top_customers(20)")
    print("  SELECT * FROM get_suspicious_transactions(50)")
    print("="*70)

if __name__ == "__main__":
    setup_entities_and_macros()
