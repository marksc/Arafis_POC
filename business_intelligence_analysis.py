#!/usr/bin/env python3
"""
ARAFIS Business Intelligence Analysis
Comprehensive analysis of transaction data for business insights

Usage: python business_intelligence_analysis.py <path_to_ALL_TRANSACTIONS_categorized.csv>
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import sys
from pathlib import Path
from collections import Counter
import re

def format_currency(amount):
    """Format amount as Nigerian Naira"""
    return f"₦{amount:,.2f}"

def extract_entity_name(narration):
    """Extract entity name from transaction narration"""
    patterns = [
        r'from\s+([A-Z][A-Z\s\-\.]+?)(?:\s+AP_TRSF|\s+MIT|\s*$)',
        r'FROM\s+([A-Z][A-Z\s\-\.]+?)(?:\s+AP_TRSF|\s+MIT|\s*$)',
        r'Transfer from\s+([A-Z][A-Z\s\-\.]+?)(?=\s+AP_TRSF|\s*$)',
        r'^([A-Z][A-Z\s\-\.]+?)\|',
        r'\b([A-Z][A-Z\s&\-\.]{10,}?)\s*(?:\||TRF|AP_)',
    ]

    for pattern in patterns:
        match = re.search(pattern, str(narration))
        if match:
            name = match.group(1).strip()
            if len(name) > 5 and not re.match(r'^[A-Z0-9_]+$', name):
                return name

    # Fallback: Try to extract any capitalized words
    words = re.findall(r'[A-Z][A-Z\s]{5,}', str(narration))
    if words:
        return words[0].strip()

    return "UNKNOWN"

def analyze_customers(df):
    """Analyze customer transaction patterns"""
    print("\n" + "="*70)
    print("CUSTOMER ANALYSIS")
    print("="*70)

    # Filter customer payments (incoming credits)
    customer_txns = df[df['category'].isin(['CUSTOMER_PAYMENT', 'AUTOMATED_FUNDING'])].copy()

    print(f"\nTotal customer transactions: {len(customer_txns):,}")
    print(f"Total customer revenue: {format_currency(customer_txns['credit'].sum())}")

    # Extract entity names from narration
    customer_txns['entity'] = customer_txns['narration'].apply(extract_entity_name)

    # Group by entity
    customer_summary = customer_txns.groupby('entity').agg({
        'credit': ['sum', 'count', 'mean', 'max'],
        'date': ['min', 'max']
    }).reset_index()

    customer_summary.columns = ['Entity', 'Total_Revenue', 'Transaction_Count',
                                'Avg_Transaction', 'Max_Transaction', 'First_Transaction', 'Last_Transaction']

    # Sort by total revenue
    customer_summary = customer_summary.sort_values('Total_Revenue', ascending=False)

    # Calculate customer lifetime value metrics
    customer_summary['Days_Active'] = (pd.to_datetime(customer_summary['Last_Transaction']) -
                                       pd.to_datetime(customer_summary['First_Transaction'])).dt.days + 1
    customer_summary['Avg_Revenue_Per_Day'] = customer_summary['Total_Revenue'] / customer_summary['Days_Active']

    print("\n" + "="*70)
    print("TOP 20 CUSTOMERS BY REVENUE")
    print("="*70)

    top_customers = customer_summary.head(20)
    for idx, row in top_customers.iterrows():
        print(f"\n{row['Entity'][:40]:<40}")
        print(f"  Total Revenue:      {format_currency(row['Total_Revenue'])}")
        print(f"  Transactions:       {row['Transaction_Count']:,}")
        print(f"  Average per txn:    {format_currency(row['Avg_Transaction'])}")
        print(f"  Largest payment:    {format_currency(row['Max_Transaction'])}")
        print(f"  Days active:        {row['Days_Active']} days")
        print(f"  Avg revenue/day:    {format_currency(row['Avg_Revenue_Per_Day'])}")

    # Save full customer report
    output_file = 'statements/CUSTOMER_INTELLIGENCE_REPORT.csv'
    customer_summary.to_csv(output_file, index=False)
    print(f"\n✓ Full customer report saved to: {output_file}")

    return customer_summary

def analyze_revenue_patterns(df):
    """Analyze revenue patterns by time, category, etc."""
    print("\n" + "="*70)
    print("REVENUE PATTERN ANALYSIS")
    print("="*70)

    # Total revenue (all credits)
    total_revenue = df['credit'].sum()
    total_expenses = df['debit'].sum()
    net_profit = total_revenue - total_expenses

    print(f"\nTotal Revenue (Credits):  {format_currency(total_revenue)}")
    print(f"Total Expenses (Debits):  {format_currency(total_expenses)}")
    print(f"Net Profit:               {format_currency(net_profit)}")
    print(f"Profit Margin:            {(net_profit/total_revenue*100):.2f}%")

    # Revenue by category
    print("\n" + "-"*70)
    print("REVENUE BY CATEGORY")
    print("-"*70)

    revenue_by_cat = df[df['credit'] > 0].groupby('category').agg({
        'credit': ['sum', 'count', 'mean']
    }).reset_index()
    revenue_by_cat.columns = ['Category', 'Total_Revenue', 'Count', 'Avg_Amount']
    revenue_by_cat = revenue_by_cat.sort_values('Total_Revenue', ascending=False)

    for idx, row in revenue_by_cat.iterrows():
        pct = (row['Total_Revenue'] / total_revenue * 100)
        print(f"\n{row['Category']:<25} {format_currency(row['Total_Revenue']):>20}")
        print(f"  Transactions: {row['Count']:,} | Avg: {format_currency(row['Avg_Amount'])} | {pct:.1f}% of revenue")

    # Expenses by category
    print("\n" + "-"*70)
    print("EXPENSES BY CATEGORY")
    print("-"*70)

    expenses_by_cat = df[df['debit'] > 0].groupby('category').agg({
        'debit': ['sum', 'count', 'mean']
    }).reset_index()
    expenses_by_cat.columns = ['Category', 'Total_Expense', 'Count', 'Avg_Amount']
    expenses_by_cat = expenses_by_cat.sort_values('Total_Expense', ascending=False)

    for idx, row in expenses_by_cat.head(10).iterrows():
        pct = (row['Total_Expense'] / total_expenses * 100)
        print(f"\n{row['Category']:<25} {format_currency(row['Total_Expense']):>20}")
        print(f"  Transactions: {row['Count']:,} | Avg: {format_currency(row['Avg_Amount'])} | {pct:.1f}% of expenses")

    return revenue_by_cat, expenses_by_cat

def analyze_time_patterns(df):
    """Analyze patterns by day of week, hour, month"""
    print("\n" + "="*70)
    print("TIME-BASED ANALYSIS")
    print("="*70)

    df['datetime'] = pd.to_datetime(df['date'])
    df['day_of_week'] = df['datetime'].dt.day_name()
    df['hour'] = df['datetime'].dt.hour
    df['month'] = df['datetime'].dt.to_period('M')
    df['date_only'] = df['datetime'].dt.date

    # Revenue by day of week
    print("\n" + "-"*70)
    print("REVENUE BY DAY OF WEEK")
    print("-"*70)

    day_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    revenue_by_day = df[df['credit'] > 0].groupby('day_of_week').agg({
        'credit': ['sum', 'count', 'mean']
    }).reset_index()
    revenue_by_day.columns = ['Day', 'Total_Revenue', 'Count', 'Avg_Amount']
    revenue_by_day['Day'] = pd.Categorical(revenue_by_day['Day'], categories=day_order, ordered=True)
    revenue_by_day = revenue_by_day.sort_values('Day')

    for idx, row in revenue_by_day.iterrows():
        print(f"{row['Day']:<12} {format_currency(row['Total_Revenue']):>20} | {row['Count']:>5} txns | Avg: {format_currency(row['Avg_Amount'])}")

    # Peak transaction hours
    print("\n" + "-"*70)
    print("BUSIEST TRANSACTION HOURS (Incoming Payments)")
    print("-"*70)

    hour_analysis = df[df['credit'] > 0].groupby('hour').agg({
        'credit': ['sum', 'count']
    }).reset_index()
    hour_analysis.columns = ['Hour', 'Revenue', 'Count']
    hour_analysis['Hour'] = hour_analysis['Hour'].astype(int)
    hour_analysis['Count'] = hour_analysis['Count'].astype(int)
    hour_analysis = hour_analysis.sort_values('Count', ascending=False).head(10)

    for idx, row in hour_analysis.iterrows():
        print(f"Hour {int(row['Hour']):02d}:00 - {int(row['Count']):>5} transactions | {format_currency(row['Revenue'])}")

    # Monthly trend
    print("\n" + "-"*70)
    print("MONTHLY REVENUE TREND")
    print("-"*70)

    monthly_revenue = df[df['credit'] > 0].groupby('month').agg({
        'credit': ['sum', 'count', 'mean']
    }).reset_index()
    monthly_revenue.columns = ['Month', 'Revenue', 'Count', 'Avg']

    for idx, row in monthly_revenue.iterrows():
        print(f"{row['Month']} | {format_currency(row['Revenue']):>20} | {row['Count']:>5} txns | Avg: {format_currency(row['Avg'])}")

    # Growth calculation
    if len(monthly_revenue) > 1:
        first_month = monthly_revenue.iloc[0]['Revenue']
        last_month = monthly_revenue.iloc[-1]['Revenue']
        growth_pct = ((last_month - first_month) / first_month * 100)
        print(f"\n📈 Revenue Growth: {growth_pct:+.1f}% from first to last month")

    return revenue_by_day, monthly_revenue

def calculate_key_metrics(df):
    """Calculate key business metrics"""
    print("\n" + "="*70)
    print("KEY BUSINESS METRICS")
    print("="*70)

    # Transaction metrics
    total_txns = len(df)
    incoming_txns = len(df[df['credit'] > 0])
    outgoing_txns = len(df[df['debit'] > 0])

    print(f"\nTotal Transactions:       {total_txns:,}")
    print(f"  Incoming:               {incoming_txns:,} ({incoming_txns/total_txns*100:.1f}%)")
    print(f"  Outgoing:               {outgoing_txns:,} ({outgoing_txns/total_txns*100:.1f}%)")

    # Average transaction values
    avg_incoming = df[df['credit'] > 0]['credit'].mean()
    avg_outgoing = df[df['debit'] > 0]['debit'].mean()
    median_incoming = df[df['credit'] > 0]['credit'].median()
    median_outgoing = df[df['debit'] > 0]['debit'].median()

    print(f"\nAverage Incoming Payment: {format_currency(avg_incoming)}")
    print(f"Median Incoming Payment:  {format_currency(median_incoming)}")
    print(f"Average Outgoing Payment: {format_currency(avg_outgoing)}")
    print(f"Median Outgoing Payment:  {format_currency(median_outgoing)}")

    # Transaction frequency
    df['datetime'] = pd.to_datetime(df['date'])
    date_range = (df['datetime'].max() - df['datetime'].min()).days + 1
    avg_txns_per_day = total_txns / date_range
    avg_revenue_per_day = df['credit'].sum() / date_range

    print(f"\nDate Range:               {date_range} days")
    print(f"Avg Transactions/Day:     {avg_txns_per_day:.1f}")
    print(f"Avg Revenue/Day:          {format_currency(avg_revenue_per_day)}")

    # Large transaction analysis
    large_threshold = 500000
    large_incoming = df[df['credit'] > large_threshold]
    large_outgoing = df[df['debit'] > large_threshold]

    print(f"\nLarge Transactions (>₦500K):")
    print(f"  Incoming:               {len(large_incoming):,} | Total: {format_currency(large_incoming['credit'].sum())}")
    print(f"  Outgoing:               {len(large_outgoing):,} | Total: {format_currency(large_outgoing['debit'].sum())}")

    return {
        'avg_incoming': avg_incoming,
        'avg_outgoing': avg_outgoing,
        'median_incoming': median_incoming,
        'median_outgoing': median_outgoing,
        'avg_txns_per_day': avg_txns_per_day,
        'avg_revenue_per_day': avg_revenue_per_day
    }

def generate_recommendations(df, customer_summary, metrics):
    """Generate actionable business recommendations"""
    print("\n" + "="*70)
    print("STRATEGIC RECOMMENDATIONS TO INCREASE REVENUE")
    print("="*70)

    recommendations = []

    # 1. Customer retention and growth
    print("\n1. CUSTOMER RETENTION & GROWTH")
    print("-" * 70)

    top_10_revenue = customer_summary.head(10)['Total_Revenue'].sum()
    total_customer_revenue = customer_summary['Total_Revenue'].sum()
    top_10_pct = (top_10_revenue / total_customer_revenue * 100)

    print(f"✓ Top 10 customers contribute {top_10_pct:.1f}% of revenue")
    print(f"  Recommendation: Implement VIP customer program with:")
    print(f"  - Dedicated account manager")
    print(f"  - Priority support hotline")
    print(f"  - Volume-based fee discounts (1-2% reduction)")
    print(f"  - Monthly business reviews")

    # Identify at-risk customers (low recent activity)
    df['datetime'] = pd.to_datetime(df['date'])
    max_date = df['datetime'].max()
    recent_cutoff = max_date - timedelta(days=30)

    customer_txns = df[df['category'].isin(['CUSTOMER_PAYMENT', 'AUTOMATED_FUNDING'])].copy()
    customer_txns['entity'] = customer_txns['narration'].apply(extract_entity_name)
    recent_customers = customer_txns[customer_txns['datetime'] >= recent_cutoff]['entity'].unique()
    all_customers = customer_summary['Entity'].unique()
    inactive_customers = set(all_customers) - set(recent_customers)

    if len(inactive_customers) > 0:
        print(f"\n⚠ {len(inactive_customers)} customers inactive in last 30 days")
        print(f"  Recommendation: Launch re-engagement campaign")
        print(f"  - Personal outreach by account team")
        print(f"  - Special promotional rates for returning")
        print(f"  - Survey to understand reasons for inactivity")

    # 2. Transaction volume optimization
    print("\n2. TRANSACTION VOLUME OPTIMIZATION")
    print("-" * 70)

    avg_incoming = metrics['avg_incoming']
    median_incoming = metrics['median_incoming']

    print(f"✓ Average transaction: {format_currency(avg_incoming)}")
    print(f"✓ Median transaction:  {format_currency(median_incoming)}")
    print(f"  Recommendation: Encourage larger transaction sizes:")
    print(f"  - Tiered pricing: Lower % fees for transactions >₦100K")
    print(f"  - Bundle services: Discount for high-volume customers")
    print(f"  - Instant processing for transactions >₦500K")

    # 3. Payment channel analysis
    print("\n3. PAYMENT CHANNEL DIVERSIFICATION")
    print("-" * 70)

    subcategory_counts = df[df['credit'] > 0]['subcategory'].value_counts()
    print(f"✓ Current payment channels: {len(subcategory_counts)}")
    for channel, count in subcategory_counts.head(5).items():
        print(f"  - {channel}: {count:,} transactions")

    print(f"\n  Recommendation: Expand payment options:")
    print(f"  - Launch QR code payment option")
    print(f"  - Integrate with popular e-commerce platforms")
    print(f"  - Enable recurring payment setup (subscriptions)")
    print(f"  - Add international payment gateway")

    # 4. Timing optimization
    print("\n4. TIMING & OPERATIONAL EFFICIENCY")
    print("-" * 70)

    df['hour'] = df['datetime'].dt.hour
    peak_hours = df[df['credit'] > 0].groupby('hour')['credit'].count().sort_values(ascending=False).head(3)
    print(f"✓ Peak transaction hours: {', '.join([f'{h}:00' for h in peak_hours.index])}")
    print(f"  Recommendation: Optimize operations:")
    print(f"  - Ensure full staffing during peak hours")
    print(f"  - Schedule system maintenance during low-traffic periods")
    print(f"  - Launch promotions during typically slow hours")

    # 5. Revenue diversification
    print("\n5. REVENUE DIVERSIFICATION")
    print("-" * 70)

    revenue_by_cat = df[df['credit'] > 0].groupby('category')['credit'].sum().sort_values(ascending=False)
    top_category_pct = (revenue_by_cat.iloc[0] / revenue_by_cat.sum() * 100)

    print(f"✓ Top revenue category: {revenue_by_cat.index[0]} ({top_category_pct:.1f}%)")
    print(f"  Recommendation: Diversify revenue streams:")
    print(f"  - Add value-added services (analytics, reporting)")
    print(f"  - Introduce premium tiers with enhanced features")
    print(f"  - White-label solution for partners")
    print(f"  - API access fees for integrations")

    # 6. Cost optimization
    print("\n6. COST OPTIMIZATION")
    print("-" * 70)

    total_expenses = df['debit'].sum()
    total_revenue = df['credit'].sum()
    profit_margin = ((total_revenue - total_expenses) / total_revenue * 100)

    print(f"✓ Current profit margin: {profit_margin:.2f}%")
    print(f"  Recommendation: Reduce operating costs:")

    # Analyze largest expense categories
    expense_by_cat = df[df['debit'] > 0].groupby('category')['debit'].sum().sort_values(ascending=False)
    print(f"  - Review top expense: {expense_by_cat.index[0]} ({format_currency(expense_by_cat.iloc[0])})")
    print(f"  - Negotiate better rates with suppliers")
    print(f"  - Automate manual processes to reduce staff costs")
    print(f"  - Implement spend controls and approval workflows")

    # 7. Growth projections
    print("\n7. REVENUE GROWTH PROJECTIONS")
    print("-" * 70)

    current_daily_revenue = metrics['avg_revenue_per_day']

    scenarios = [
        ("Conservative (10% increase)", 1.10),
        ("Moderate (25% increase)", 1.25),
        ("Aggressive (50% increase)", 1.50),
    ]

    print(f"✓ Current daily revenue: {format_currency(current_daily_revenue)}")
    print(f"\n  Projected annual revenue with growth initiatives:")

    for scenario, multiplier in scenarios:
        new_daily = current_daily_revenue * multiplier
        annual = new_daily * 365
        increase = annual - (current_daily_revenue * 365)
        print(f"  - {scenario}:")
        print(f"    Daily: {format_currency(new_daily)} | Annual: {format_currency(annual)}")
        print(f"    Additional revenue: {format_currency(increase)}")

def main():
    if len(sys.argv) < 2:
        print("Usage: python business_intelligence_analysis.py <path_to_ALL_TRANSACTIONS_categorized.csv>")
        sys.exit(1)

    input_csv = sys.argv[1]

    print("="*70)
    print("ARAFIS BUSINESS INTELLIGENCE ANALYSIS")
    print("="*70)
    print(f"\nLoading transaction data from {Path(input_csv).name}...")

    df = pd.read_csv(input_csv)
    print(f"✓ Loaded {len(df):,} transactions")

    # Run all analyses
    customer_summary = analyze_customers(df)
    analyze_revenue_patterns(df)
    analyze_time_patterns(df)
    metrics = calculate_key_metrics(df)
    generate_recommendations(df, customer_summary, metrics)

    print("\n" + "="*70)
    print("ANALYSIS COMPLETE")
    print("="*70)
    print(f"\nReports generated:")
    print(f"  ✓ statements/CUSTOMER_INTELLIGENCE_REPORT.csv")
    print(f"\nUse these insights to:")
    print(f"  1. Focus on top customers for retention")
    print(f"  2. Re-engage inactive customers")
    print(f"  3. Optimize pricing and services")
    print(f"  4. Expand payment channels")
    print(f"  5. Improve operational efficiency")
    print(f"  6. Drive revenue growth initiatives")

if __name__ == '__main__':
    main()
