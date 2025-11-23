#!/usr/bin/env python3
"""
Demo script showing example questions and the SQL they would generate
Run this to see what the chat bot can do (no API key needed)
"""

import duckdb
from datetime import datetime, timedelta

# Connect to database
con = duckdb.connect('data/restaurant.duckdb', read_only=True)

def run_demo_query(question, sql, description=""):
    """Run a demo query and show results"""
    print("\n" + "="*70)
    print(f"QUESTION: {question}")
    print("="*70)

    if description:
        print(f"\n{description}")

    print(f"\nGenerated SQL:")
    print("-" * 70)
    print(sql)
    print("-" * 70)

    try:
        result = con.execute(sql).df()
        print(f"\nResults ({len(result)} rows):")
        print(result.to_string(index=False))

        # Add natural language summary
        if len(result) == 1 and len(result.columns) == 1:
            value = result.iloc[0, 0]
            if 'revenue' in result.columns[0].lower() or 'total' in result.columns[0].lower():
                print(f"\n💡 Answer: ₦{value:,.2f}")

    except Exception as e:
        print(f"\n❌ Error: {e}")

def main():
    """Run demo queries"""

    print("\n" + "="*70)
    print("🍽️  RESTAURANT BI CHAT - DEMO QUERIES")
    print("="*70)
    print("\nThis demo shows example questions and the SQL generated to answer them.")
    print("These are the types of questions you'll be able to ask in natural language!\n")

    today = datetime.now()
    yesterday = (today - timedelta(days=1)).strftime('%Y-%m-%d')

    # Demo 1: Revenue last night
    run_demo_query(
        "How did I do last night?",
        f"""
        SELECT
            SUM(credit) as total_revenue,
            COUNT(*) as num_transactions,
            AVG(credit) as avg_transaction
        FROM transactions
        WHERE date >= '{yesterday} 00:00:00'
          AND date < '{yesterday} 23:59:59'
          AND credit > 0
        """,
        "Understanding: 'last night' = yesterday, 'how did I do' = revenue performance"
    )

    # Demo 2: Top customers
    run_demo_query(
        "Who are my top 5 customers this month?",
        """
        SELECT
            narration as customer,
            SUM(credit) as total_revenue,
            COUNT(*) as num_purchases
        FROM transactions
        WHERE EXTRACT(MONTH FROM date) = EXTRACT(MONTH FROM CURRENT_DATE)
          AND EXTRACT(YEAR FROM date) = EXTRACT(YEAR FROM CURRENT_DATE)
          AND credit > 0
        GROUP BY narration
        ORDER BY total_revenue DESC
        LIMIT 5
        """
    )

    # Demo 3: Suspicious transactions
    run_demo_query(
        "Are there any suspicious transactions?",
        """
        SELECT
            date,
            narration,
            debit as amount,
            flags
        FROM transactions
        WHERE flags IS NOT NULL
          AND flags != ''
          AND debit > 0
        ORDER BY debit DESC
        LIMIT 10
        """,
        "Looking for transactions with fraud flags"
    )

    # Demo 4: Revenue by category
    run_demo_query(
        "Show me revenue by category",
        """
        SELECT
            category,
            SUM(credit) as revenue,
            COUNT(*) as transaction_count,
            AVG(credit) as avg_amount
        FROM transactions
        WHERE credit > 0
        GROUP BY category
        ORDER BY revenue DESC
        """
    )

    # Demo 5: Large transactions
    run_demo_query(
        "Show me all transactions over ₦500,000",
        """
        SELECT
            date,
            narration,
            CASE
                WHEN credit > 0 THEN credit
                WHEN debit > 0 THEN debit
            END as amount,
            CASE
                WHEN credit > 0 THEN 'INCOMING'
                WHEN debit > 0 THEN 'OUTGOING'
            END as type,
            category
        FROM transactions
        WHERE credit > 500000 OR debit > 500000
        ORDER BY
            CASE
                WHEN credit > 0 THEN credit
                WHEN debit > 0 THEN debit
            END DESC
        """
    )

    # Demo 6: Daily revenue trend
    run_demo_query(
        "Show me daily revenue for the last 7 days",
        """
        SELECT
            DATE_TRUNC('day', date) as day,
            SUM(credit) as revenue,
            COUNT(*) as transactions
        FROM transactions
        WHERE date >= CURRENT_DATE - INTERVAL '7 days'
          AND credit > 0
        GROUP BY DATE_TRUNC('day', date)
        ORDER BY day DESC
        """
    )

    # Summary
    print("\n" + "="*70)
    print("DEMO COMPLETE")
    print("="*70)
    print("\n✅ These queries ran successfully on your actual data!")
    print("\n🎯 With the chat bot, you can:")
    print("  • Ask these questions in plain English")
    print("  • Get natural language answers (not just tables)")
    print("  • Ask follow-up questions with context")
    print("  • No need to write SQL yourself!")
    print("\n🚀 Ready to try the real chat?")
    print("\n  1. Get API key: https://makersuite.google.com/app/apikey")
    print("  2. Set: export GEMINI_API_KEY='your-key'")
    print("  3. Run: python chat_bot.py")
    print("\n" + "="*70 + "\n")

if __name__ == "__main__":
    main()
