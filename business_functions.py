#!/usr/bin/env python3
"""
Business intelligence functions that combine SQL + Python
These can be called by the AI agent
"""

import duckdb
import pandas as pd
from datetime import datetime, timedelta

class BusinessIntelligence:
    """BI functions for the restaurant"""

    def __init__(self, db_path=None, connection=None):
        if connection is not None:
            # Use existing connection
            self.con = connection
            self._owns_connection = False
        elif db_path is not None:
            # Create new connection
            self.con = duckdb.connect(db_path, read_only=True)
            self._owns_connection = True
        else:
            # Will be set later
            self.con = None
            self._owns_connection = False

    def get_top_customers(self, limit=20, min_revenue=0):
        """
        Get top customers by revenue with proper entity extraction

        Args:
            limit: Number of customers to return
            min_revenue: Minimum revenue threshold

        Returns:
            DataFrame with customer analysis
        """

        sql = f"""
        WITH entity_extraction AS (
            SELECT
                date,
                credit,
                narration,
                -- Extract entity name from narration
                CASE
                    WHEN narration LIKE 'TRF FRM %'
                        THEN TRIM(SPLIT_PART(SPLIT_PART(narration, 'TRF FRM ', 2), '|', 1))
                    WHEN narration LIKE 'FROM %'
                        THEN TRIM(SPLIT_PART(SPLIT_PART(narration, 'FROM ', 2), '|', 1))
                    WHEN narration LIKE 'TRF TO %'
                        THEN TRIM(SPLIT_PART(SPLIT_PART(narration, 'TRF TO ', 2), '|', 1))
                    WHEN narration LIKE 'TO %'
                        THEN TRIM(SPLIT_PART(SPLIT_PART(narration, 'TO ', 2), '|', 1))
                    ELSE TRIM(SPLIT_PART(narration, '|', 1))
                END AS customer_name
            FROM transactions
            WHERE credit > 0
        )
        SELECT
            customer_name,
            SUM(credit) as total_revenue,
            COUNT(*) as transaction_count,
            AVG(credit) as avg_transaction,
            MIN(date) as first_seen,
            MAX(date) as last_seen,
            DATE_DIFF('day', MIN(date), MAX(date)) as days_active
        FROM entity_extraction
        WHERE customer_name IS NOT NULL
            AND customer_name != ''
            AND customer_name NOT LIKE 'FND|%'
            AND customer_name NOT LIKE '18 HOURS%'
            AND customer_name NOT LIKE '%|%'
            AND LENGTH(customer_name) > 3
        GROUP BY customer_name
        HAVING SUM(credit) >= {min_revenue}
        ORDER BY total_revenue DESC
        LIMIT {limit}
        """

        return self.con.execute(sql).df()

    def get_suspicious_transactions(self, min_risk_score=50, limit=100):
        """
        Get suspicious transactions with risk scoring

        Args:
            min_risk_score: Minimum risk score (0-100)
            limit: Max number of results

        Returns:
            DataFrame with suspicious transactions
        """

        sql = f"""
        WITH risk_scoring AS (
            SELECT
                date,
                narration,
                CASE WHEN credit > 0 THEN credit ELSE debit END as amount,
                CASE WHEN credit > 0 THEN 'INCOMING' ELSE 'OUTGOING' END as direction,
                category,
                flags,
                balance,
                -- Calculate risk score
                COALESCE(
                    CASE WHEN flags LIKE '%OFF_HOURS%' THEN 40 ELSE 0 END +
                    CASE WHEN flags LIKE '%ROUND_AMOUNT%' THEN 30 ELSE 0 END +
                    CASE WHEN flags LIKE '%LARGE_AMOUNT%' THEN 20 ELSE 0 END +
                    CASE WHEN EXTRACT(HOUR FROM date) BETWEEN 0 AND 5 THEN 25 ELSE 0 END +
                    CASE WHEN category = 'OTHER_EXPENSE' AND debit > 50000 THEN 15 ELSE 0 END,
                    0
                ) as risk_score,
                -- Risk reasons (concatenated string)
                CONCAT_WS(', ',
                    CASE WHEN flags LIKE '%OFF_HOURS%' THEN 'Off-hours' END,
                    CASE WHEN flags LIKE '%ROUND_AMOUNT%' THEN 'Round amount' END,
                    CASE WHEN flags LIKE '%LARGE_AMOUNT%' THEN 'Large amount' END,
                    CASE WHEN EXTRACT(HOUR FROM date) BETWEEN 0 AND 5 THEN 'Late night' END,
                    CASE WHEN category = 'OTHER_EXPENSE' AND debit > 50000 THEN 'Large expense' END
                ) as risk_reasons
            FROM transactions
            WHERE (flags IS NOT NULL AND flags != '')
               OR EXTRACT(HOUR FROM date) BETWEEN 0 AND 5
               OR (category = 'OTHER_EXPENSE' AND debit > 50000)
        )
        SELECT *
        FROM risk_scoring
        WHERE risk_score >= {min_risk_score}
        ORDER BY risk_score DESC, amount DESC
        LIMIT {limit}
        """

        return self.con.execute(sql).df()

    def get_revenue_trends(self, days_back=30, group_by='day'):
        """
        Get revenue trends over time

        Args:
            days_back: Number of days to look back
            group_by: 'day', 'week', or 'month'

        Returns:
            DataFrame with revenue trends
        """

        date_trunc = {
            'day': 'day',
            'week': 'week',
            'month': 'month'
        }.get(group_by, 'day')

        sql = f"""
        SELECT
            DATE_TRUNC('{date_trunc}', date) as period,
            SUM(credit) as revenue,
            COUNT(*) as transaction_count,
            AVG(credit) as avg_transaction,
            MIN(credit) as min_transaction,
            MAX(credit) as max_transaction
        FROM transactions
        WHERE credit > 0
            AND date >= CURRENT_DATE - INTERVAL '{days_back} days'
        GROUP BY period
        ORDER BY period DESC
        """

        return self.con.execute(sql).df()

    def get_customer_cohorts(self):
        """
        Segment customers by revenue brackets

        Returns:
            DataFrame with customer cohorts
        """

        sql = """
        WITH customer_revenue AS (
            SELECT
                CASE
                    WHEN narration LIKE 'TRF FRM %'
                        THEN TRIM(SPLIT_PART(SPLIT_PART(narration, 'TRF FRM ', 2), '|', 1))
                    WHEN narration LIKE 'FROM %'
                        THEN TRIM(SPLIT_PART(SPLIT_PART(narration, 'FROM ', 2), '|', 1))
                    ELSE TRIM(SPLIT_PART(narration, '|', 1))
                END AS customer_name,
                SUM(credit) as total_revenue
            FROM transactions
            WHERE credit > 0
            GROUP BY customer_name
            HAVING customer_name IS NOT NULL
                AND customer_name != ''
                AND customer_name NOT LIKE 'FND|%'
                AND LENGTH(customer_name) > 3
        ),
        cohorts AS (
            SELECT
                CASE
                    WHEN total_revenue >= 1000000 THEN 'VIP (₦1M+)'
                    WHEN total_revenue >= 500000 THEN 'Premium (₦500K-1M)'
                    WHEN total_revenue >= 100000 THEN 'Regular (₦100K-500K)'
                    WHEN total_revenue >= 50000 THEN 'Occasional (₦50K-100K)'
                    ELSE 'One-time (<₦50K)'
                END as cohort,
                customer_name,
                total_revenue
            FROM customer_revenue
        )
        SELECT
            cohort,
            COUNT(*) as customer_count,
            SUM(total_revenue) as total_revenue,
            AVG(total_revenue) as avg_revenue_per_customer,
            MIN(total_revenue) as min_revenue,
            MAX(total_revenue) as max_revenue
        FROM cohorts
        GROUP BY cohort
        ORDER BY
            CASE cohort
                WHEN 'VIP (₦1M+)' THEN 1
                WHEN 'Premium (₦500K-1M)' THEN 2
                WHEN 'Regular (₦100K-500K)' THEN 3
                WHEN 'Occasional (₦50K-100K)' THEN 4
                ELSE 5
            END
        """

        return self.con.execute(sql).df()

    def get_revenue_by_day_of_week(self, start_date=None, end_date=None):
        """
        Get revenue by day of week (Monday-Sunday)

        Args:
            start_date: Optional start date filter (YYYY-MM-DD)
            end_date: Optional end date filter (YYYY-MM-DD)

        Returns:
            DataFrame with day of week analysis
        """

        date_filter = ""
        if start_date and end_date:
            date_filter = f"AND date BETWEEN '{start_date}' AND '{end_date}'"
        elif start_date:
            date_filter = f"AND date >= '{start_date}'"
        elif end_date:
            date_filter = f"AND date <= '{end_date}'"

        sql = f"""
        SELECT
            DAYNAME(date) as day_of_week,
            DAYOFWEEK(date) as day_num,
            SUM(credit) as total_revenue,
            COUNT(*) as transaction_count,
            AVG(credit) as avg_transaction,
            MAX(credit) as max_transaction
        FROM transactions
        WHERE credit > 0 {date_filter}
        GROUP BY day_of_week, day_num
        ORDER BY day_num
        """

        return self.con.execute(sql).df()

    def get_revenue_by_hour(self, start_date=None, end_date=None):
        """
        Get revenue by hour of day (0-23)

        Args:
            start_date: Optional start date filter
            end_date: Optional end date filter

        Returns:
            DataFrame with hourly analysis
        """

        date_filter = ""
        if start_date and end_date:
            date_filter = f"AND date BETWEEN '{start_date}' AND '{end_date}'"
        elif start_date:
            date_filter = f"AND date >= '{start_date}'"
        elif end_date:
            date_filter = f"AND date <= '{end_date}'"

        sql = f"""
        SELECT
            EXTRACT(HOUR FROM date) as hour,
            SUM(credit) as total_revenue,
            COUNT(*) as transaction_count,
            AVG(credit) as avg_transaction
        FROM transactions
        WHERE credit > 0 {date_filter}
        GROUP BY hour
        ORDER BY hour
        """

        return self.con.execute(sql).df()

    def get_revenue_by_day_of_month(self, start_date=None, end_date=None):
        """
        Get revenue by day of month (1-31)

        Args:
            start_date: Optional start date filter
            end_date: Optional end date filter

        Returns:
            DataFrame with day of month analysis
        """

        date_filter = ""
        if start_date and end_date:
            date_filter = f"AND date BETWEEN '{start_date}' AND '{end_date}'"
        elif start_date:
            date_filter = f"AND date >= '{start_date}'"
        elif end_date:
            date_filter = f"AND date <= '{end_date}'"

        sql = f"""
        SELECT
            EXTRACT(DAY FROM date) as day_of_month,
            SUM(credit) as total_revenue,
            COUNT(*) as transaction_count,
            AVG(credit) as avg_transaction
        FROM transactions
        WHERE credit > 0 {date_filter}
        GROUP BY day_of_month
        ORDER BY day_of_month
        """

        return self.con.execute(sql).df()

    def get_top_revenue_days(self, limit=10, start_date=None, end_date=None):
        """
        Get the top revenue days overall

        Args:
            limit: Number of days to return
            start_date: Optional start date filter
            end_date: Optional end date filter

        Returns:
            DataFrame with top revenue days
        """

        date_filter = ""
        if start_date and end_date:
            date_filter = f"AND date BETWEEN '{start_date}' AND '{end_date}'"
        elif start_date:
            date_filter = f"AND date >= '{start_date}'"
        elif end_date:
            date_filter = f"AND date <= '{end_date}'"

        sql = f"""
        SELECT
            DATE_TRUNC('day', date) as date,
            DAYNAME(date) as day_of_week,
            SUM(credit) as total_revenue,
            COUNT(*) as transaction_count,
            AVG(credit) as avg_transaction,
            MAX(credit) as largest_transaction
        FROM transactions
        WHERE credit > 0 {date_filter}
        GROUP BY DATE_TRUNC('day', date), DAYNAME(date)
        ORDER BY total_revenue DESC
        LIMIT {limit}
        """

        return self.con.execute(sql).df()

    def close(self):
        """Close database connection"""
        if self._owns_connection and self.con is not None:
            self.con.close()


# Example usage
if __name__ == "__main__":
    bi = BusinessIntelligence()

    print("\n" + "="*70)
    print("BUSINESS INTELLIGENCE FUNCTIONS TEST")
    print("="*70)

    print("\n[1] Top 10 Customers:")
    customers = bi.get_top_customers(limit=10)
    print(customers[['customer_name', 'total_revenue', 'transaction_count']].to_string(index=False))

    print("\n[2] Top 5 Suspicious Transactions:")
    suspicious = bi.get_suspicious_transactions(min_risk_score=60, limit=5)
    print(suspicious[['date', 'amount', 'direction', 'risk_score']].to_string(index=False))

    print("\n[3] Revenue Trends (Last 7 Days):")
    trends = bi.get_revenue_trends(days_back=7, group_by='day')
    print(trends.to_string(index=False))

    print("\n[4] Customer Cohorts:")
    cohorts = bi.get_customer_cohorts()
    print(cohorts.to_string(index=False))

    bi.close()
