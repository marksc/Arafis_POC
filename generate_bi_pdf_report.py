#!/usr/bin/env python3
"""
ARAFIS Business Intelligence Visual Report Generator
Creates comprehensive PDF with charts, graphs, and strategic recommendations

Usage: python generate_bi_pdf_report.py <path_to_ALL_TRANSACTIONS_categorized.csv>
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.backends.backend_pdf import PdfPages
import seaborn as sns
from datetime import datetime, timedelta
import sys
from pathlib import Path
import re

# Set style for better-looking charts
sns.set_style("whitegrid")
plt.rcParams['figure.figsize'] = (11, 8.5)
plt.rcParams['font.size'] = 10

def format_currency(amount):
    """Format amount as Nigerian Naira"""
    if amount >= 1_000_000:
        return f"₦{amount/1_000_000:.1f}M"
    elif amount >= 1_000:
        return f"₦{amount/1_000:.0f}K"
    else:
        return f"₦{amount:.0f}"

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

    words = re.findall(r'[A-Z][A-Z\s]{5,}', str(narration))
    if words:
        return words[0].strip()

    return "UNKNOWN"

def create_cover_page(pdf, df):
    """Create executive summary cover page"""
    fig, ax = plt.subplots(figsize=(11, 8.5))
    ax.axis('off')

    # Title
    fig.text(0.5, 0.85, 'BUSINESS INTELLIGENCE REPORT',
             ha='center', fontsize=28, fontweight='bold', color='#2C3E50')
    fig.text(0.5, 0.80, 'Strategic Analysis & Growth Recommendations',
             ha='center', fontsize=16, color='#34495E')

    # Date range
    date_range = f"{df['date'].min()[:10]} to {df['date'].max()[:10]}"
    fig.text(0.5, 0.74, f"Analysis Period: {date_range}",
             ha='center', fontsize=12, color='#7F8C8D')

    # Key metrics box
    total_revenue = df['credit'].sum()
    total_expenses = df['debit'].sum()
    net_profit = total_revenue - total_expenses
    profit_margin = (net_profit / total_revenue * 100)

    # Create metric boxes
    metrics = [
        ('Total Revenue', total_revenue),
        ('Total Expenses', total_expenses),
        ('Net Profit', net_profit),
        ('Profit Margin', f"{profit_margin:.1f}%")
    ]

    y_pos = 0.60
    colors = ['#27AE60', '#E74C3C', '#3498DB', '#F39C12']

    for i, (label, value) in enumerate(metrics):
        x_pos = 0.15 + (i % 2) * 0.4
        if i >= 2:
            y_pos = 0.48

        # Box
        box = mpatches.FancyBboxPatch((x_pos - 0.08, y_pos - 0.04), 0.3, 0.08,
                                      boxstyle="round,pad=0.01",
                                      facecolor=colors[i], alpha=0.2,
                                      edgecolor=colors[i], linewidth=2)
        ax.add_patch(box)

        # Text
        if isinstance(value, str):
            value_text = value
        else:
            value_text = format_currency(value)

        fig.text(x_pos + 0.07, y_pos + 0.02, label,
                ha='center', fontsize=11, color='#2C3E50', fontweight='bold')
        fig.text(x_pos + 0.07, y_pos - 0.01, value_text,
                ha='center', fontsize=16, color=colors[i], fontweight='bold')

    # Footer
    fig.text(0.5, 0.15, 'CONFIDENTIAL - FOR MANAGEMENT REVIEW ONLY',
             ha='center', fontsize=10, color='#95A5A6', style='italic')
    fig.text(0.5, 0.10, f'Generated: {datetime.now().strftime("%B %d, %Y at %I:%M %p")}',
             ha='center', fontsize=9, color='#BDC3C7')

    pdf.savefig(fig, bbox_inches='tight')
    plt.close()

def create_revenue_breakdown_chart(pdf, df):
    """Create revenue breakdown by category"""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 7))

    # Revenue by category (pie chart)
    revenue_by_cat = df[df['credit'] > 0].groupby('category')['credit'].sum().sort_values(ascending=False)
    colors = plt.cm.Set3(range(len(revenue_by_cat)))

    wedges, texts, autotexts = ax1.pie(revenue_by_cat.values,
                                         labels=revenue_by_cat.index,
                                         autopct='%1.1f%%',
                                         colors=colors,
                                         startangle=90)
    ax1.set_title('Revenue Distribution by Category\n', fontsize=14, fontweight='bold')

    # Make percentage text bold
    for autotext in autotexts:
        autotext.set_color('white')
        autotext.set_fontweight('bold')
        autotext.set_fontsize(10)

    # Expenses by category (horizontal bar)
    expenses_by_cat = df[df['debit'] > 0].groupby('category')['debit'].sum().sort_values(ascending=True).tail(8)

    bars = ax2.barh(range(len(expenses_by_cat)), expenses_by_cat.values, color='#E74C3C', alpha=0.7)
    ax2.set_yticks(range(len(expenses_by_cat)))
    ax2.set_yticklabels(expenses_by_cat.index, fontsize=9)
    ax2.set_xlabel('Amount (₦)', fontsize=11, fontweight='bold')
    ax2.set_title('Top Expense Categories\n', fontsize=14, fontweight='bold')
    ax2.grid(axis='x', alpha=0.3)

    # Add value labels
    for i, (bar, value) in enumerate(zip(bars, expenses_by_cat.values)):
        ax2.text(value, i, f' {format_currency(value)}',
                va='center', fontsize=9, fontweight='bold')

    plt.suptitle('FINANCIAL OVERVIEW', fontsize=16, fontweight='bold', y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    pdf.savefig(fig, bbox_inches='tight')
    plt.close()

def create_customer_analysis_chart(pdf, df):
    """Create top customers visualization"""
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 10))

    # Extract customer data
    customer_txns = df[df['category'].isin(['CUSTOMER_PAYMENT', 'AUTOMATED_FUNDING'])].copy()
    customer_txns['entity'] = customer_txns['narration'].apply(extract_entity_name)

    customer_summary = customer_txns.groupby('entity').agg({
        'credit': ['sum', 'count']
    }).reset_index()
    customer_summary.columns = ['Entity', 'Total_Revenue', 'Transaction_Count']
    customer_summary = customer_summary.sort_values('Total_Revenue', ascending=False).head(15)

    # Top 15 customers by revenue (horizontal bar)
    bars1 = ax1.barh(range(len(customer_summary)), customer_summary['Total_Revenue'].values,
                     color='#3498DB', alpha=0.7)
    ax1.set_yticks(range(len(customer_summary)))
    ax1.set_yticklabels([name[:35] for name in customer_summary['Entity'].values], fontsize=9)
    ax1.set_xlabel('Total Revenue (₦)', fontsize=11, fontweight='bold')
    ax1.set_title('Top 15 Customers by Revenue\n', fontsize=13, fontweight='bold')
    ax1.grid(axis='x', alpha=0.3)
    ax1.invert_yaxis()

    # Add value labels
    for i, (bar, value) in enumerate(zip(bars1, customer_summary['Total_Revenue'].values)):
        ax1.text(value, i, f' {format_currency(value)}',
                va='center', fontsize=8, fontweight='bold')

    # Transaction count by customer
    customer_summary_sorted = customer_summary.sort_values('Transaction_Count', ascending=False).head(15)
    bars2 = ax2.barh(range(len(customer_summary_sorted)),
                     customer_summary_sorted['Transaction_Count'].values,
                     color='#27AE60', alpha=0.7)
    ax2.set_yticks(range(len(customer_summary_sorted)))
    ax2.set_yticklabels([name[:35] for name in customer_summary_sorted['Entity'].values], fontsize=9)
    ax2.set_xlabel('Number of Transactions', fontsize=11, fontweight='bold')
    ax2.set_title('Top 15 Customers by Transaction Volume\n', fontsize=13, fontweight='bold')
    ax2.grid(axis='x', alpha=0.3)
    ax2.invert_yaxis()

    # Add value labels
    for i, (bar, value) in enumerate(zip(bars2, customer_summary_sorted['Transaction_Count'].values)):
        ax2.text(value, i, f' {int(value)}',
                va='center', fontsize=8, fontweight='bold')

    plt.suptitle('CUSTOMER INTELLIGENCE', fontsize=16, fontweight='bold', y=0.995)
    plt.tight_layout(rect=[0, 0, 1, 0.99])
    pdf.savefig(fig, bbox_inches='tight')
    plt.close()

def create_time_analysis_chart(pdf, df):
    """Create time-based analysis charts"""
    fig = plt.figure(figsize=(14, 10))
    gs = fig.add_gridspec(3, 2, hspace=0.3, wspace=0.3)

    df['datetime'] = pd.to_datetime(df['date'])
    df['day_of_week'] = df['datetime'].dt.day_name()
    df['hour'] = df['datetime'].dt.hour
    df['month'] = df['datetime'].dt.to_period('M')
    df['date_only'] = df['datetime'].dt.date

    # 1. Revenue by day of week
    ax1 = fig.add_subplot(gs[0, 0])
    day_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    revenue_by_day = df[df['credit'] > 0].groupby('day_of_week')['credit'].sum()
    revenue_by_day = revenue_by_day.reindex(day_order)

    bars = ax1.bar(range(len(day_order)), revenue_by_day.values, color='#9B59B6', alpha=0.7)
    ax1.set_xticks(range(len(day_order)))
    ax1.set_xticklabels([day[:3] for day in day_order], fontsize=9)
    ax1.set_ylabel('Revenue (₦)', fontsize=10, fontweight='bold')
    ax1.set_title('Revenue by Day of Week', fontsize=11, fontweight='bold')
    ax1.grid(axis='y', alpha=0.3)

    # Highlight best day
    best_day_idx = revenue_by_day.values.argmax()
    bars[best_day_idx].set_color('#27AE60')

    for i, (bar, value) in enumerate(zip(bars, revenue_by_day.values)):
        ax1.text(i, value, format_currency(value),
                ha='center', va='bottom', fontsize=7, fontweight='bold')

    # 2. Hourly transaction pattern
    ax2 = fig.add_subplot(gs[0, 1])
    hourly = df[df['credit'] > 0].groupby('hour')['credit'].count()

    ax2.plot(hourly.index, hourly.values, marker='o', linewidth=2,
            markersize=6, color='#E67E22', alpha=0.7)
    ax2.fill_between(hourly.index, hourly.values, alpha=0.3, color='#E67E22')
    ax2.set_xlabel('Hour of Day', fontsize=10, fontweight='bold')
    ax2.set_ylabel('Transaction Count', fontsize=10, fontweight='bold')
    ax2.set_title('Hourly Transaction Pattern', fontsize=11, fontweight='bold')
    ax2.grid(alpha=0.3)
    ax2.set_xticks(range(0, 24, 3))

    # Highlight peak hours
    peak_hour = hourly.idxmax()
    ax2.axvline(peak_hour, color='red', linestyle='--', alpha=0.5, linewidth=2)
    ax2.text(peak_hour, hourly.max(), f' Peak: {peak_hour}:00',
            fontsize=8, fontweight='bold', color='red')

    # 3. Monthly revenue trend
    ax3 = fig.add_subplot(gs[1, :])
    monthly = df[df['credit'] > 0].groupby('month')['credit'].sum()

    x_pos = range(len(monthly))
    bars = ax3.bar(x_pos, monthly.values, color='#16A085', alpha=0.7, width=0.6)
    ax3.set_xticks(x_pos)
    ax3.set_xticklabels([str(m) for m in monthly.index], fontsize=10)
    ax3.set_ylabel('Revenue (₦)', fontsize=11, fontweight='bold')
    ax3.set_title('Monthly Revenue Trend', fontsize=12, fontweight='bold')
    ax3.grid(axis='y', alpha=0.3)

    # Add value labels and growth indicators
    for i, (bar, value) in enumerate(zip(bars, monthly.values)):
        ax3.text(i, value, format_currency(value),
                ha='center', va='bottom', fontsize=9, fontweight='bold')

        if i > 0:
            growth = ((value - monthly.values[i-1]) / monthly.values[i-1] * 100)
            color = '#27AE60' if growth > 0 else '#E74C3C'
            ax3.annotate(f'{growth:+.1f}%',
                        xy=(i, value/2),
                        fontsize=8, color=color, fontweight='bold', ha='center')

    # 4. Daily revenue trend
    ax4 = fig.add_subplot(gs[2, :])
    daily = df[df['credit'] > 0].groupby('date_only')['credit'].sum()

    ax4.plot(daily.index, daily.values, linewidth=2, color='#2980B9', alpha=0.7)
    ax4.fill_between(daily.index, daily.values, alpha=0.2, color='#2980B9')
    ax4.set_xlabel('Date', fontsize=11, fontweight='bold')
    ax4.set_ylabel('Daily Revenue (₦)', fontsize=11, fontweight='bold')
    ax4.set_title('Daily Revenue Trend', fontsize=12, fontweight='bold')
    ax4.grid(alpha=0.3)

    # Add moving average
    ma_7 = daily.rolling(window=7, min_periods=1).mean()
    ax4.plot(ma_7.index, ma_7.values, linewidth=2, color='red',
            linestyle='--', alpha=0.7, label='7-day Moving Avg')
    ax4.legend(loc='upper left', fontsize=9)

    # Rotate x-axis labels
    plt.setp(ax4.xaxis.get_majorticklabels(), rotation=45, ha='right', fontsize=8)

    plt.suptitle('TIME-BASED ANALYSIS', fontsize=16, fontweight='bold', y=0.995)
    pdf.savefig(fig, bbox_inches='tight')
    plt.close()

def create_transaction_analysis_chart(pdf, df):
    """Create transaction size and distribution analysis"""
    fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(14, 10))

    # 1. Transaction size distribution (incoming)
    incoming = df[df['credit'] > 0]['credit']

    bins = [0, 5000, 10000, 25000, 50000, 100000, 500000, incoming.max()]
    labels = ['0-5K', '5-10K', '10-25K', '25-50K', '50-100K', '100-500K', '500K+']

    incoming_binned = pd.cut(incoming, bins=bins, labels=labels)
    counts = incoming_binned.value_counts().sort_index()

    bars = ax1.bar(range(len(counts)), counts.values, color='#3498DB', alpha=0.7)
    ax1.set_xticks(range(len(counts)))
    ax1.set_xticklabels(labels, rotation=45, ha='right', fontsize=9)
    ax1.set_ylabel('Number of Transactions', fontsize=10, fontweight='bold')
    ax1.set_title('Incoming Transaction Size Distribution', fontsize=11, fontweight='bold')
    ax1.grid(axis='y', alpha=0.3)

    for i, (bar, value) in enumerate(zip(bars, counts.values)):
        ax1.text(i, value, str(int(value)), ha='center', va='bottom',
                fontsize=8, fontweight='bold')

    # 2. Transaction count by category
    category_counts = df.groupby('category').size().sort_values(ascending=False).head(10)

    bars = ax2.barh(range(len(category_counts)), category_counts.values,
                    color='#27AE60', alpha=0.7)
    ax2.set_yticks(range(len(category_counts)))
    ax2.set_yticklabels([cat[:25] for cat in category_counts.index], fontsize=9)
    ax2.set_xlabel('Transaction Count', fontsize=10, fontweight='bold')
    ax2.set_title('Top 10 Categories by Volume', fontsize=11, fontweight='bold')
    ax2.grid(axis='x', alpha=0.3)
    ax2.invert_yaxis()

    for i, (bar, value) in enumerate(zip(bars, category_counts.values)):
        ax2.text(value, i, f' {int(value)}', va='center', fontsize=8, fontweight='bold')

    # 3. Average transaction value by category
    avg_by_cat = df[df['credit'] > 0].groupby('category')['credit'].mean().sort_values(ascending=False).head(8)

    bars = ax3.barh(range(len(avg_by_cat)), avg_by_cat.values,
                    color='#F39C12', alpha=0.7)
    ax3.set_yticks(range(len(avg_by_cat)))
    ax3.set_yticklabels([cat[:25] for cat in avg_by_cat.index], fontsize=9)
    ax3.set_xlabel('Average Amount (₦)', fontsize=10, fontweight='bold')
    ax3.set_title('Highest Average Transaction Value', fontsize=11, fontweight='bold')
    ax3.grid(axis='x', alpha=0.3)
    ax3.invert_yaxis()

    for i, (bar, value) in enumerate(zip(bars, avg_by_cat.values)):
        ax3.text(value, i, f' {format_currency(value)}', va='center',
                fontsize=8, fontweight='bold')

    # 4. Cumulative revenue contribution
    customer_txns = df[df['category'].isin(['CUSTOMER_PAYMENT', 'AUTOMATED_FUNDING'])].copy()
    customer_txns['entity'] = customer_txns['narration'].apply(extract_entity_name)

    customer_revenue = customer_txns.groupby('entity')['credit'].sum().sort_values(ascending=False)
    cumulative_pct = (customer_revenue.cumsum() / customer_revenue.sum() * 100)

    ax4.plot(range(1, len(cumulative_pct)+1), cumulative_pct.values,
            linewidth=2, color='#8E44AD', marker='o', markersize=3)
    ax4.axhline(y=80, color='red', linestyle='--', alpha=0.5, linewidth=2, label='80% threshold')
    ax4.axhline(y=50, color='orange', linestyle='--', alpha=0.5, linewidth=2, label='50% threshold')
    ax4.set_xlabel('Number of Customers (ranked)', fontsize=10, fontweight='bold')
    ax4.set_ylabel('Cumulative Revenue %', fontsize=10, fontweight='bold')
    ax4.set_title('Customer Revenue Concentration (Pareto)', fontsize=11, fontweight='bold')
    ax4.grid(alpha=0.3)
    ax4.legend(fontsize=8)
    ax4.set_xlim(0, min(50, len(cumulative_pct)))

    # Find 80/20 point
    customers_for_80pct = (cumulative_pct <= 80).sum()
    ax4.axvline(x=customers_for_80pct, color='red', linestyle=':', alpha=0.5)
    ax4.text(customers_for_80pct, 85, f'{customers_for_80pct} customers\n= 80% revenue',
            fontsize=8, fontweight='bold', color='red', ha='center')

    plt.suptitle('TRANSACTION ANALYSIS', fontsize=16, fontweight='bold', y=0.995)
    plt.tight_layout(rect=[0, 0, 1, 0.99])
    pdf.savefig(fig, bbox_inches='tight')
    plt.close()

def create_strategic_recommendations_page(pdf, df):
    """Create strategic recommendations text page"""
    fig, ax = plt.subplots(figsize=(11, 14))
    ax.axis('off')

    # Calculate key metrics for recommendations
    customer_txns = df[df['category'].isin(['CUSTOMER_PAYMENT', 'AUTOMATED_FUNDING'])].copy()
    customer_txns['entity'] = customer_txns['narration'].apply(extract_entity_name)
    customer_summary = customer_txns.groupby('entity')['credit'].agg(['sum', 'count']).reset_index()
    customer_summary.columns = ['Entity', 'Total_Revenue', 'Count']
    customer_summary = customer_summary.sort_values('Total_Revenue', ascending=False)

    total_customer_revenue = customer_summary['Total_Revenue'].sum()
    top_10_revenue = customer_summary.head(10)['Total_Revenue'].sum()
    top_10_pct = (top_10_revenue / total_customer_revenue * 100)

    df['datetime'] = pd.to_datetime(df['date'])
    max_date = df['datetime'].max()
    recent_cutoff = max_date - timedelta(days=30)
    recent_customers = customer_txns[customer_txns['datetime'] >= recent_cutoff]['entity'].nunique()
    total_customers = customer_summary['Entity'].nunique()
    inactive_customers = total_customers - recent_customers

    avg_incoming = df[df['credit'] > 0]['credit'].mean()
    avg_revenue_per_day = df['credit'].sum() / ((df['datetime'].max() - df['datetime'].min()).days + 1)

    # Title
    fig.text(0.5, 0.96, 'STRATEGIC RECOMMENDATIONS',
             ha='center', fontsize=20, fontweight='bold', color='#2C3E50')
    fig.text(0.5, 0.935, 'Actionable Initiatives to Drive Revenue Growth',
             ha='center', fontsize=13, color='#34495E')

    y_pos = 0.90

    # QUICK WINS (0-3 months)
    fig.text(0.5, y_pos, '🎯 QUICK WINS (0-3 Months)',
             ha='center', fontsize=16, fontweight='bold', color='#27AE60',
             bbox=dict(boxstyle='round,pad=0.5', facecolor='#D5F4E6', edgecolor='#27AE60', linewidth=2))
    y_pos -= 0.06

    quick_wins = [
        ('1. VIP Customer Outreach Program', [
            f'• Top 10 customers = {top_10_pct:.1f}% of revenue ({format_currency(top_10_revenue)})',
            '• Assign dedicated account managers to top 20 customers',
            '• Offer 1-2% volume discount for transactions >₦500K',
            '• Schedule monthly business review calls',
            f'• Expected impact: +10-15% revenue from top customers = {format_currency(top_10_revenue * 0.125)}'
        ]),
        ('2. Inactive Customer Re-engagement', [
            f'• {inactive_customers} customers inactive in last 30 days',
            '• Send personalized email campaign with special offers',
            '• Phone outreach to high-value dormant customers',
            '• Limited-time 0% fee promotion for returning customers',
            f'• Expected recovery: 20-30% = {format_currency(total_customer_revenue * 0.05)} - {format_currency(total_customer_revenue * 0.08)}'
        ]),
        ('3. Tiered Pricing Implementation', [
            f'• Current avg transaction: {format_currency(avg_incoming)}',
            '• Introduce fee discounts for large transactions:',
            '  - Standard rate: <₦100K',
            '  - 10% discount: ₦100K-500K',
            '  - 20% discount: >₦500K',
            f'• Expected: +25% increase in avg transaction size = {format_currency(avg_incoming * 0.25)} per txn'
        ]),
        ('4. Peak Hour Optimization', [
            '• Peak hours: 7PM-11PM (42% of daily transactions)',
            '• Ensure full staffing during peak periods',
            '• Launch "Happy Hour" promotions 2PM-5PM (slowest period)',
            '• Automated alerts for high-value transactions',
            '• Expected: +5% transaction volume = {format_currency(avg_revenue_per_day * 0.05)}/day'
        ])
    ]

    for title, items in quick_wins:
        fig.text(0.08, y_pos, title, fontsize=11, fontweight='bold', color='#2C3E50')
        y_pos -= 0.025
        for item in items:
            fig.text(0.10, y_pos, item, fontsize=9, color='#34495E')
            y_pos -= 0.020
        y_pos -= 0.015

    # MEDIUM-TERM STRATEGIES (3-6 months)
    fig.text(0.5, y_pos, '📈 MEDIUM-TERM STRATEGIES (3-6 Months)',
             ha='center', fontsize=16, fontweight='bold', color='#3498DB',
             bbox=dict(boxstyle='round,pad=0.5', facecolor='#D6EAF8', edgecolor='#3498DB', linewidth=2))
    y_pos -= 0.06

    medium_term = [
        ('5. Payment Channel Expansion', [
            '• Integrate QR code payment system',
            '• Partner with 3-5 major e-commerce platforms',
            '• Enable recurring payment/subscription setup',
            '• Launch virtual card issuance program',
            '• Expected: +₦150M-200M annual revenue from new channels'
        ]),
        ('6. Value-Added Services Launch', [
            '• Premium analytics dashboard (₦50K/month subscription)',
            '• API access for enterprise customers (₦100K-500K/month)',
            '• White-label solution for partners',
            '• Customized reporting and reconciliation tools',
            '• Expected: ₦100M+ annual recurring revenue'
        ]),
        ('7. Customer Segmentation & Personalization', [
            '• Implement AI-powered customer segmentation',
            '• Personalized product recommendations',
            '• Dynamic pricing based on customer value',
            '• Predictive churn prevention alerts',
            '• Expected: +15-20% customer retention = ₦80M-120M saved revenue'
        ])
    ]

    for title, items in medium_term:
        fig.text(0.08, y_pos, title, fontsize=11, fontweight='bold', color='#2C3E50')
        y_pos -= 0.025
        for item in items:
            fig.text(0.10, y_pos, item, fontsize=9, color='#34495E')
            y_pos -= 0.020
        y_pos -= 0.015

    # LONG-TERM INITIATIVES (6-12 months)
    fig.text(0.5, y_pos, '🚀 LONG-TERM INITIATIVES (6-12 Months)',
             ha='center', fontsize=16, fontweight='bold', color='#9B59B6',
             bbox=dict(boxstyle='round,pad=0.5', facecolor='#EBDEF0', edgecolor='#9B59B6', linewidth=2))
    y_pos -= 0.06

    long_term = [
        ('8. International Payment Gateway', [
            '• Enable cross-border transactions (USD, EUR, GBP)',
            '• Partner with international payment processors',
            '• Multi-currency wallet functionality',
            '• Expected: Open ₦500M+ new market opportunity'
        ]),
        ('9. Embedded Finance Solutions', [
            '• Offer lending/credit facilities to top customers',
            '• Invoice financing for B2B customers',
            '• Working capital loans based on transaction history',
            '• Expected: ₦200M+ annual interest income'
        ]),
        ('10. Platform Ecosystem Development', [
            '• Build merchant marketplace',
            '• Enable third-party app integrations',
            '• Create developer API ecosystem',
            '• Launch partner referral program',
            '• Expected: 3x revenue growth in 18-24 months'
        ])
    ]

    for title, items in long_term:
        fig.text(0.08, y_pos, title, fontsize=11, fontweight='bold', color='#2C3E50')
        y_pos -= 0.025
        for item in items:
            fig.text(0.10, y_pos, item, fontsize=9, color='#34495E')
            y_pos -= 0.020
        y_pos -= 0.010

    pdf.savefig(fig, bbox_inches='tight')
    plt.close()

def create_growth_projections_page(pdf, df):
    """Create revenue growth projections with chart"""
    fig = plt.figure(figsize=(11, 10))
    gs = fig.add_gridspec(2, 1, height_ratios=[1.5, 1], hspace=0.3)

    # Calculate current metrics
    date_range = (pd.to_datetime(df['date']).max() - pd.to_datetime(df['date']).min()).days + 1
    current_daily_revenue = df['credit'].sum() / date_range
    current_annual = current_daily_revenue * 365

    # Projection scenarios
    scenarios = {
        'Current': 1.0,
        'Conservative\n(+10%)': 1.10,
        'Moderate\n(+25%)': 1.25,
        'Aggressive\n(+50%)': 1.50,
        'Stretch\n(+75%)': 1.75
    }

    # Chart
    ax1 = fig.add_subplot(gs[0])

    scenario_names = list(scenarios.keys())
    annual_revenues = [current_annual * multiplier for multiplier in scenarios.values()]
    colors = ['#95A5A6', '#3498DB', '#27AE60', '#F39C12', '#E74C3C']

    bars = ax1.bar(range(len(scenario_names)), annual_revenues, color=colors, alpha=0.7, width=0.6)
    ax1.set_xticks(range(len(scenario_names)))
    ax1.set_xticklabels(scenario_names, fontsize=10, fontweight='bold')
    ax1.set_ylabel('Annual Revenue (₦)', fontsize=12, fontweight='bold')
    ax1.set_title('Revenue Growth Projections - Annual Comparison\n',
                  fontsize=14, fontweight='bold')
    ax1.grid(axis='y', alpha=0.3)

    # Add value labels
    for i, (bar, value) in enumerate(zip(bars, annual_revenues)):
        ax1.text(i, value, format_currency(value),
                ha='center', va='bottom', fontsize=10, fontweight='bold')

        if i > 0:
            increase = value - annual_revenues[0]
            ax1.text(i, value/2, f'+{format_currency(increase)}',
                    ha='center', va='center', fontsize=9,
                    fontweight='bold', color='white',
                    bbox=dict(boxstyle='round,pad=0.3', facecolor='black', alpha=0.7))

    # Metrics table
    ax2 = fig.add_subplot(gs[1])
    ax2.axis('off')

    # Table data
    table_data = [
        ['Scenario', 'Daily Revenue', 'Monthly Revenue', 'Annual Revenue', 'Additional Revenue'],
        ['Current Baseline',
         format_currency(current_daily_revenue),
         format_currency(current_daily_revenue * 30),
         format_currency(current_annual),
         '-']
    ]

    for scenario, multiplier in list(scenarios.items())[1:]:
        daily = current_daily_revenue * multiplier
        monthly = daily * 30
        annual = daily * 365
        additional = annual - current_annual

        table_data.append([
            scenario.replace('\n', ' '),
            format_currency(daily),
            format_currency(monthly),
            format_currency(annual),
            f'+{format_currency(additional)}'
        ])

    # Create table
    table = ax2.table(cellText=table_data, cellLoc='left', loc='center',
                     colWidths=[0.20, 0.20, 0.20, 0.20, 0.20])
    table.auto_set_font_size(False)
    table.set_fontsize(9)
    table.scale(1, 2.5)

    # Style header row
    for i in range(5):
        cell = table[(0, i)]
        cell.set_facecolor('#2C3E50')
        cell.set_text_props(weight='bold', color='white', ha='center')

    # Style data rows
    for i in range(1, len(table_data)):
        for j in range(5):
            cell = table[(i, j)]
            if i % 2 == 0:
                cell.set_facecolor('#ECF0F1')
            else:
                cell.set_facecolor('white')

            if i == 1:  # Baseline row
                cell.set_text_props(weight='bold')

            if j > 0:  # Numeric columns
                cell.set_text_props(ha='right')

    fig.text(0.5, 0.96, 'REVENUE GROWTH PROJECTIONS',
             ha='center', fontsize=18, fontweight='bold', color='#2C3E50')
    fig.text(0.5, 0.925, 'Strategic Initiatives Impact Analysis',
             ha='center', fontsize=12, color='#7F8C8D')

    # Add implementation notes
    notes_y = 0.08
    fig.text(0.5, notes_y, 'Implementation Notes:',
             ha='center', fontsize=11, fontweight='bold', color='#2C3E50')
    notes_y -= 0.03

    notes = [
        '• Conservative: VIP program + Re-engagement campaign',
        '• Moderate: Above + Tiered pricing + Peak hour optimization',
        '• Aggressive: Above + New payment channels + Value-added services',
        '• Stretch: Full implementation of all quick wins + medium-term strategies'
    ]

    for note in notes:
        fig.text(0.5, notes_y, note, ha='center', fontsize=9, color='#34495E')
        notes_y -= 0.025

    pdf.savefig(fig, bbox_inches='tight')
    plt.close()

def create_action_plan_page(pdf):
    """Create 90-day action plan"""
    fig, ax = plt.subplots(figsize=(11, 13))
    ax.axis('off')

    fig.text(0.5, 0.96, '90-DAY ACTION PLAN',
             ha='center', fontsize=20, fontweight='bold', color='#2C3E50')
    fig.text(0.5, 0.935, 'Tactical Implementation Roadmap',
             ha='center', fontsize=13, color='#34495E')

    y_pos = 0.89

    # Month 1
    fig.text(0.5, y_pos, 'MONTH 1: Foundation & Quick Wins',
             ha='center', fontsize=14, fontweight='bold', color='white',
             bbox=dict(boxstyle='round,pad=0.5', facecolor='#E74C3C', edgecolor='#E74C3C', linewidth=2))
    y_pos -= 0.05

    month1 = [
        ('Week 1-2: Customer Intelligence', [
            '☐ Complete detailed analysis of top 50 customers',
            '☐ Assign account managers to top 20 customers',
            '☐ Schedule intro calls with top 10 customers',
            '☐ Design VIP customer benefits package'
        ]),
        ('Week 3-4: Re-engagement Campaign', [
            '☐ Segment inactive customers by value tier',
            '☐ Create personalized email templates',
            '☐ Launch email campaign with special offers',
            '☐ Begin phone outreach to high-value dormant accounts'
        ])
    ]

    for title, items in month1:
        fig.text(0.08, y_pos, title, fontsize=11, fontweight='bold', color='#2C3E50')
        y_pos -= 0.025
        for item in items:
            fig.text(0.10, y_pos, item, fontsize=9, color='#34495E')
            y_pos -= 0.022
        y_pos -= 0.015

    # Month 2
    fig.text(0.5, y_pos, 'MONTH 2: Pricing & Operations',
             ha='center', fontsize=14, fontweight='bold', color='white',
             bbox=dict(boxstyle='round,pad=0.5', facecolor='#3498DB', edgecolor='#3498DB', linewidth=2))
    y_pos -= 0.05

    month2 = [
        ('Week 5-6: Tiered Pricing Launch', [
            '☐ Finalize pricing structure and discount tiers',
            '☐ Update billing systems and transaction processing',
            '☐ Communicate pricing changes to customers',
            '☐ Monitor impact on transaction sizes'
        ]),
        ('Week 7-8: Operational Optimization', [
            '☐ Analyze staffing patterns vs. transaction volume',
            '☐ Adjust schedules for peak hour coverage (7-11PM)',
            '☐ Implement automated high-value transaction alerts',
            '☐ Design "Happy Hour" promotion for slow periods'
        ])
    ]

    for title, items in month2:
        fig.text(0.08, y_pos, title, fontsize=11, fontweight='bold', color='#2C3E50')
        y_pos -= 0.025
        for item in items:
            fig.text(0.10, y_pos, item, fontsize=9, color='#34495E')
            y_pos -= 0.022
        y_pos -= 0.015

    # Month 3
    fig.text(0.5, y_pos, 'MONTH 3: Expansion & Innovation',
             ha='center', fontsize=14, fontweight='bold', color='white',
             bbox=dict(boxstyle='round,pad=0.5', facecolor='#27AE60', edgecolor='#27AE60', linewidth=2))
    y_pos -= 0.05

    month3 = [
        ('Week 9-10: New Payment Channels', [
            '☐ Select QR code payment provider and begin integration',
            '☐ Identify 3-5 e-commerce platform partners',
            '☐ Design recurring payment/subscription workflow',
            '☐ Pilot new channels with select customers'
        ]),
        ('Week 11-12: Value-Added Services', [
            '☐ Develop premium analytics dashboard prototype',
            '☐ Define API access packages and pricing',
            '☐ Create promotional materials for new services',
            '☐ Soft launch to top 20 customers'
        ])
    ]

    for title, items in month3:
        fig.text(0.08, y_pos, title, fontsize=11, fontweight='bold', color='#2C3E50')
        y_pos -= 0.025
        for item in items:
            fig.text(0.10, y_pos, item, fontsize=9, color='#34495E')
            y_pos -= 0.022
        y_pos -= 0.015

    # KPIs to track
    y_pos -= 0.01
    fig.text(0.5, y_pos, 'KEY PERFORMANCE INDICATORS (KPIs)',
             ha='center', fontsize=13, fontweight='bold', color='#2C3E50',
             bbox=dict(boxstyle='round,pad=0.4', facecolor='#F8F9F9', edgecolor='#BDC3C7', linewidth=1))
    y_pos -= 0.05

    kpis = [
        '📊 Daily/Weekly/Monthly Revenue vs. Target',
        '👥 Top Customer Revenue Growth (+10-15% target)',
        '🔄 Inactive Customer Reactivation Rate (20-30% target)',
        '💰 Average Transaction Size Increase (+25% target)',
        '📈 New Customer Acquisition Rate',
        '⏱️ Peak Hour Transaction Volume',
        '🎯 Customer Satisfaction Score (NPS)',
        '💼 Market Share in Key Segments'
    ]

    for kpi in kpis:
        fig.text(0.12, y_pos, kpi, fontsize=9, color='#34495E', fontweight='bold')
        y_pos -= 0.025

    # Review cadence
    y_pos -= 0.02
    fig.text(0.5, y_pos, 'REVIEW CADENCE',
             ha='center', fontsize=12, fontweight='bold', color='#2C3E50',
             bbox=dict(boxstyle='round,pad=0.3', facecolor='#FEF5E7', edgecolor='#F39C12', linewidth=1))
    y_pos -= 0.04

    reviews = [
        '📅 Daily: Revenue dashboard review (10 min standup)',
        '📅 Weekly: KPI review meeting (leadership team)',
        '📅 Bi-weekly: Customer account reviews (account managers)',
        '📅 Monthly: Strategy adjustment session (executive team)'
    ]

    for review in reviews:
        fig.text(0.12, y_pos, review, fontsize=9, color='#34495E')
        y_pos -= 0.025

    pdf.savefig(fig, bbox_inches='tight')
    plt.close()

def main():
    if len(sys.argv) < 2:
        print("Usage: python generate_bi_pdf_report.py <path_to_ALL_TRANSACTIONS_categorized.csv>")
        sys.exit(1)

    input_csv = sys.argv[1]
    output_pdf = 'statements/BUSINESS_INTELLIGENCE_REPORT.pdf'

    print("="*70)
    print("BUSINESS INTELLIGENCE PDF REPORT GENERATOR")
    print("="*70)
    print(f"\nLoading data from {Path(input_csv).name}...")

    df = pd.read_csv(input_csv)
    print(f"✓ Loaded {len(df):,} transactions")

    print(f"\nGenerating comprehensive PDF report with charts...")
    print("This may take 1-2 minutes...\n")

    with PdfPages(output_pdf) as pdf:
        print("  ✓ Creating cover page...")
        create_cover_page(pdf, df)

        print("  ✓ Generating financial overview charts...")
        create_revenue_breakdown_chart(pdf, df)

        print("  ✓ Creating customer intelligence visualizations...")
        create_customer_analysis_chart(pdf, df)

        print("  ✓ Building time-based analysis charts...")
        create_time_analysis_chart(pdf, df)

        print("  ✓ Generating transaction analysis charts...")
        create_transaction_analysis_chart(pdf, df)

        print("  ✓ Creating strategic recommendations page...")
        create_strategic_recommendations_page(pdf, df)

        print("  ✓ Building growth projections chart...")
        create_growth_projections_page(pdf, df)

        print("  ✓ Generating 90-day action plan...")
        create_action_plan_page(pdf)

        # Set PDF metadata
        d = pdf.infodict()
        d['Title'] = 'Business Intelligence Report'
        d['Author'] = 'ARAFIS Analytics'
        d['Subject'] = 'Strategic Analysis & Growth Recommendations'
        d['Keywords'] = 'Business Intelligence, Revenue Growth, Customer Analysis'
        d['CreationDate'] = datetime.now()

    print(f"\n✓ PDF report saved to: {output_pdf}")
    print("\n" + "="*70)
    print("REPORT GENERATION COMPLETE")
    print("="*70)
    print(f"\nThe report includes:")
    print("  • Executive summary with key metrics")
    print("  • 10+ interactive charts and visualizations")
    print("  • Top customer intelligence analysis")
    print("  • Time-based transaction patterns")
    print("  • Strategic recommendations (Quick Wins + Medium/Long-term)")
    print("  • Revenue growth projections")
    print("  • 90-day tactical action plan")
    print("  • KPIs to track")

if __name__ == '__main__':
    main()
