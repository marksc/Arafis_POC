#!/usr/bin/env python3
"""
ARAFIS Business Intelligence Report V2
Focus: Unknown/Aggregated Revenue Analysis & Customer Visibility

Usage: python generate_bi_pdf_report_v2.py <path_to_ALL_TRANSACTIONS_categorized.csv>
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

# Set style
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

def create_cover_page(pdf, df, analysis_data):
    """Create executive summary cover page"""
    fig, ax = plt.subplots(figsize=(11, 8.5))
    ax.axis('off')

    # Title
    fig.text(0.5, 0.88, 'BUSINESS INTELLIGENCE REPORT V2',
             ha='center', fontsize=26, fontweight='bold', color='#2C3E50')
    fig.text(0.5, 0.84, 'Customer Revenue Visibility Analysis',
             ha='center', fontsize=16, color='#E74C3C', fontweight='bold')
    fig.text(0.5, 0.80, 'Focus: Unknown/Aggregated Revenue Attribution',
             ha='center', fontsize=13, color='#34495E')

    # Date range
    date_range = f"{df['date'].min()[:10]} to {df['date'].max()[:10]}"
    fig.text(0.5, 0.75, f"Analysis Period: {date_range}",
             ha='center', fontsize=11, color='#7F8C8D')

    # Critical Finding Box
    y_pos = 0.68
    critical_box = mpatches.FancyBboxPatch((0.1, y_pos - 0.08), 0.8, 0.10,
                                          boxstyle="round,pad=0.01",
                                          facecolor='#FADBD8', alpha=0.9,
                                          edgecolor='#E74C3C', linewidth=3)
    ax.add_patch(critical_box)

    fig.text(0.5, y_pos, 'CRITICAL FINDING',
             ha='center', fontsize=14, fontweight='bold', color='#C0392B')
    fig.text(0.5, y_pos - 0.035,
             f"{analysis_data['unknown_pct']:.1f}% of customer revenue (₦{analysis_data['unknown_revenue']/1_000_000:.1f}M) comes from",
             ha='center', fontsize=11, color='#2C3E50')
    fig.text(0.5, y_pos - 0.055,
             'UNIDENTIFIED customers in aggregated processor settlements',
             ha='center', fontsize=11, color='#2C3E50', fontweight='bold')

    # Key metrics
    total_revenue = df['credit'].sum()
    total_expenses = df['debit'].sum()
    net_profit = total_revenue - total_expenses
    profit_margin = (net_profit / total_revenue * 100)

    metrics = [
        ('Total Revenue', total_revenue, '#27AE60'),
        ('Customer Revenue', analysis_data['total_customer_revenue'], '#3498DB'),
        ('Known Customers', analysis_data['known_revenue'], '#27AE60'),
        ('Unknown/Aggregated', analysis_data['unknown_revenue'], '#E74C3C')
    ]

    y_pos = 0.50
    for i, (label, value, color) in enumerate(metrics):
        row = i // 2
        col = i % 2
        x_pos = 0.18 + col * 0.45
        y_current = y_pos - row * 0.13

        box = mpatches.FancyBboxPatch((x_pos - 0.10, y_current - 0.035), 0.32, 0.07,
                                      boxstyle="round,pad=0.01",
                                      facecolor=color, alpha=0.15,
                                      edgecolor=color, linewidth=2)
        ax.add_patch(box)

        fig.text(x_pos + 0.06, y_current + 0.01, label,
                ha='center', fontsize=10, color='#2C3E50', fontweight='bold')
        fig.text(x_pos + 0.06, y_current - 0.015, format_currency(value),
                ha='center', fontsize=15, color=color, fontweight='bold')

    # Bottom stats
    y_pos = 0.20
    fig.text(0.5, y_pos, 'CUSTOMER VISIBILITY METRICS',
             ha='center', fontsize=13, fontweight='bold', color='#2C3E50',
             bbox=dict(boxstyle='round,pad=0.5', facecolor='#ECF0F1', edgecolor='#95A5A6'))

    y_pos -= 0.05
    stats = [
        f"Total Identified Customers: {analysis_data['known_customers']}",
        f"Known Customer Revenue: {format_currency(analysis_data['known_revenue'])} ({analysis_data['known_pct']:.1f}%)",
        f"Revenue Attribution Gap: {format_currency(analysis_data['unknown_revenue'])} ({analysis_data['unknown_pct']:.1f}%)",
        f"Customer Concentration (Known): Top {analysis_data['customers_for_80pct']} = 80% of known revenue"
    ]

    for stat in stats:
        fig.text(0.5, y_pos, stat, ha='center', fontsize=10, color='#34495E', fontweight='bold')
        y_pos -= 0.03

    # Footer
    fig.text(0.5, 0.08, 'CONFIDENTIAL - FOR MANAGEMENT REVIEW ONLY',
             ha='center', fontsize=10, color='#95A5A6', style='italic')
    fig.text(0.5, 0.04, f'Generated: {datetime.now().strftime("%B %d, %Y at %I:%M %p")}',
             ha='center', fontsize=9, color='#BDC3C7')

    pdf.savefig(fig, bbox_inches='tight')
    plt.close()

def create_revenue_visibility_charts(pdf, df, analysis_data):
    """Create charts showing known vs unknown revenue breakdown"""
    fig = plt.figure(figsize=(14, 10))
    gs = fig.add_gridspec(2, 2, hspace=0.3, wspace=0.3)

    # 1. Revenue Attribution Pie Chart
    ax1 = fig.add_subplot(gs[0, 0])

    sizes = [analysis_data['known_revenue'], analysis_data['unknown_revenue']]
    labels = [f"Known Customers\n{format_currency(analysis_data['known_revenue'])}\n({analysis_data['known_pct']:.1f}%)",
              f"Unknown/Aggregated\n{format_currency(analysis_data['unknown_revenue'])}\n({analysis_data['unknown_pct']:.1f}%)"]
    colors = ['#27AE60', '#E74C3C']
    explode = (0.05, 0.1)

    wedges, texts, autotexts = ax1.pie(sizes, labels=labels, colors=colors, explode=explode,
                                         autopct='', startangle=90, textprops={'fontsize': 10, 'fontweight': 'bold'})

    ax1.set_title('Customer Revenue Attribution\n(Critical Visibility Gap)',
                  fontsize=12, fontweight='bold', color='#2C3E50', pad=20)

    # 2. Revenue breakdown by customer identification status
    ax2 = fig.add_subplot(gs[0, 1])

    categories = ['Total\nRevenue', 'Customer\nPayments', 'Known\nCustomers', 'Unknown/\nAggregated']
    values = [
        df['credit'].sum(),
        analysis_data['total_customer_revenue'],
        analysis_data['known_revenue'],
        analysis_data['unknown_revenue']
    ]
    colors_bar = ['#3498DB', '#9B59B6', '#27AE60', '#E74C3C']

    bars = ax2.bar(categories, values, color=colors_bar, alpha=0.7, width=0.6)
    ax2.set_ylabel('Revenue (₦)', fontsize=11, fontweight='bold')
    ax2.set_title('Revenue Breakdown & Attribution Gap', fontsize=12, fontweight='bold', pad=15)
    ax2.grid(axis='y', alpha=0.3)

    for bar, value in zip(bars, values):
        height = bar.get_height()
        ax2.text(bar.get_x() + bar.get_width()/2., height,
                f'{format_currency(value)}',
                ha='center', va='bottom', fontsize=9, fontweight='bold')

    # 3. Customer count visualization
    ax3 = fig.add_subplot(gs[1, 0])

    customer_categories = ['Total\nCustomers', 'Identified\nCustomers', 'In Aggregated\nSettlements']
    customer_counts = [
        analysis_data['total_customers'],
        analysis_data['known_customers'],
        analysis_data['total_customers'] - analysis_data['known_customers']
    ]
    colors_cust = ['#3498DB', '#27AE60', '#E74C3C']

    bars = ax3.bar(customer_categories, customer_counts, color=colors_cust, alpha=0.7, width=0.5)
    ax3.set_ylabel('Number of Customers', fontsize=11, fontweight='bold')
    ax3.set_title('Customer Identification Status', fontsize=12, fontweight='bold', pad=15)
    ax3.grid(axis='y', alpha=0.3)

    for bar, value in zip(bars, customer_counts):
        height = bar.get_height()
        ax3.text(bar.get_x() + bar.get_width()/2., height,
                f'{int(value):,}',
                ha='center', va='bottom', fontsize=10, fontweight='bold')

    # 4. Impact visualization
    ax4 = fig.add_subplot(gs[1, 1])
    ax4.axis('off')

    # Create impact metrics display
    y_pos = 0.95
    fig.text(0.75, y_pos, 'BUSINESS IMPACT', ha='center', fontsize=13,
             fontweight='bold', color='#2C3E50',
             bbox=dict(boxstyle='round,pad=0.4', facecolor='#F8F9F9', edgecolor='#34495E', linewidth=2))

    y_pos -= 0.12
    impacts = [
        ('Revenue at Risk', f"Cannot identify customers\nrepresenting {format_currency(analysis_data['unknown_revenue'])}", '#E74C3C'),
        ('Lost Opportunities', f"Cannot market to\n~{analysis_data['total_customers'] - analysis_data['known_customers']:,} potential customers", '#E67E22'),
        ('Retention Risk', "Cannot monitor churn\nfor 70% of revenue base", '#F39C12'),
        ('Growth Limitation', "Cannot build relationships\nwith majority of customers", '#E74C3C')
    ]

    for title, desc, color in impacts:
        # Box
        box = mpatches.FancyBboxPatch((0.52, y_pos - 0.06), 0.46, 0.10,
                                      boxstyle="round,pad=0.01",
                                      facecolor=color, alpha=0.15,
                                      edgecolor=color, linewidth=2)
        ax4.add_patch(box)

        fig.text(0.75, y_pos - 0.01, title, ha='center', fontsize=10,
                fontweight='bold', color=color)
        fig.text(0.75, y_pos - 0.04, desc, ha='center', fontsize=8, color='#2C3E50')

        y_pos -= 0.13

    plt.suptitle('REVENUE VISIBILITY CRISIS ANALYSIS', fontsize=16, fontweight='bold', y=0.98, color='#C0392B')
    pdf.savefig(fig, bbox_inches='tight')
    plt.close()

def create_customer_concentration_analysis(pdf, customer_data):
    """Create detailed customer concentration charts - known customers only"""
    fig = plt.figure(figsize=(14, 10))
    gs = fig.add_gridspec(2, 2, hspace=0.35, wspace=0.3)

    known_customers = customer_data[customer_data['Entity'] != 'UNKNOWN'].copy()
    total_known_revenue = known_customers['Total_Revenue'].sum()

    # 1. Top 20 Known Customers
    ax1 = fig.add_subplot(gs[0, :])

    top_20 = known_customers.head(20)
    bars = ax1.barh(range(len(top_20)), top_20['Total_Revenue'].values,
                    color='#3498DB', alpha=0.7)
    ax1.set_yticks(range(len(top_20)))
    ax1.set_yticklabels([f"{i+1}. {name[:30]}" for i, name in enumerate(top_20['Entity'].values)],
                         fontsize=9)
    ax1.set_xlabel('Revenue (₦)', fontsize=11, fontweight='bold')
    ax1.set_title('Top 20 Identified Customers by Revenue\n(Excluding Unknown/Aggregated)',
                  fontsize=13, fontweight='bold', pad=15)
    ax1.grid(axis='x', alpha=0.3)
    ax1.invert_yaxis()

    # Add value labels and percentage
    for i, (bar, value) in enumerate(zip(bars, top_20['Total_Revenue'].values)):
        pct = (value / total_known_revenue * 100)
        ax1.text(value, i, f' {format_currency(value)} ({pct:.1f}%)',
                va='center', fontsize=8, fontweight='bold')

    # 2. Pareto Chart - Known Customers Only
    ax2 = fig.add_subplot(gs[1, 0])

    cumulative_revenue = known_customers['Total_Revenue'].cumsum()
    cumulative_pct = (cumulative_revenue / total_known_revenue * 100)

    ax2.plot(range(1, len(cumulative_pct)+1), cumulative_pct.values,
            linewidth=2.5, color='#2980B9', marker='o', markersize=4, markevery=10)
    ax2.axhline(y=80, color='#E74C3C', linestyle='--', linewidth=2, alpha=0.7, label='80% threshold')
    ax2.axhline(y=50, color='#F39C12', linestyle='--', linewidth=2, alpha=0.7, label='50% threshold')
    ax2.fill_between(range(1, len(cumulative_pct)+1), cumulative_pct.values, alpha=0.2, color='#2980B9')

    ax2.set_xlabel('Number of Customers (ranked)', fontsize=10, fontweight='bold')
    ax2.set_ylabel('Cumulative Revenue %', fontsize=10, fontweight='bold')
    ax2.set_title('Customer Revenue Concentration\n(Known Customers Only)',
                  fontsize=12, fontweight='bold', pad=15)
    ax2.grid(alpha=0.3)
    ax2.legend(fontsize=9, loc='lower right')
    ax2.set_xlim(0, min(100, len(cumulative_pct)))
    ax2.set_ylim(0, 105)

    # Find concentration points
    customers_for_50pct = (cumulative_pct <= 50).sum()
    customers_for_80pct = (cumulative_pct <= 80).sum()

    if customers_for_50pct > 0:
        ax2.axvline(x=customers_for_50pct, color='#F39C12', linestyle=':', alpha=0.5, linewidth=2)
        ax2.text(customers_for_50pct, 55, f'{customers_for_50pct}\ncustomers',
                fontsize=8, fontweight='bold', color='#F39C12', ha='center',
                bbox=dict(boxstyle='round,pad=0.3', facecolor='white', alpha=0.8))

    if customers_for_80pct > 0:
        ax2.axvline(x=customers_for_80pct, color='#E74C3C', linestyle=':', alpha=0.5, linewidth=2)
        ax2.text(customers_for_80pct, 85, f'{customers_for_80pct}\ncustomers',
                fontsize=8, fontweight='bold', color='#E74C3C', ha='center',
                bbox=dict(boxstyle='round,pad=0.3', facecolor='white', alpha=0.8))

    # 3. Concentration metrics table
    ax3 = fig.add_subplot(gs[1, 1])
    ax3.axis('off')

    y_pos = 0.95
    fig.text(0.75, y_pos, 'CONCENTRATION METRICS', ha='center', fontsize=12,
             fontweight='bold', color='#2C3E50',
             bbox=dict(boxstyle='round,pad=0.4', facecolor='#E8F8F5', edgecolor='#27AE60', linewidth=2))

    y_pos -= 0.12

    # Calculate concentration metrics
    thresholds = [50, 80, 90, 95]
    metrics_data = []

    for threshold in thresholds:
        customers_at = (cumulative_pct <= threshold).sum()
        pct_of_base = (customers_at / len(known_customers) * 100) if len(known_customers) > 0 else 0
        revenue_at = cumulative_revenue[cumulative_pct <= threshold].iloc[-1] if customers_at > 0 else 0

        metrics_data.append({
            'threshold': threshold,
            'customers': customers_at,
            'pct': pct_of_base,
            'revenue': revenue_at
        })

        # Color code based on concentration
        if threshold == 80:
            if customers_at < 20:
                color = '#E74C3C'  # High concentration
                risk = 'HIGH RISK'
            elif customers_at < 50:
                color = '#F39C12'  # Medium concentration
                risk = 'MEDIUM RISK'
            else:
                color = '#27AE60'  # Good diversification
                risk = 'HEALTHY'
        else:
            color = '#34495E'
            risk = ''

        fig.text(0.55, y_pos, f"{threshold}% of revenue:", fontsize=10,
                fontweight='bold', color='#2C3E50')
        fig.text(0.55, y_pos - 0.03,
                f"{customers_at} customers ({pct_of_base:.1f}% of base)",
                fontsize=9, color=color, fontweight='bold')

        if threshold == 80 and risk:
            fig.text(0.95, y_pos - 0.015, risk, fontsize=8,
                    fontweight='bold', color=color, ha='right',
                    bbox=dict(boxstyle='round,pad=0.2', facecolor=color, alpha=0.2))

        y_pos -= 0.10

    # Add summary at bottom
    y_pos -= 0.05
    fig.text(0.75, y_pos, 'IMPORTANT NOTE:', ha='center', fontsize=10,
             fontweight='bold', color='#C0392B')
    y_pos -= 0.04
    fig.text(0.75, y_pos,
             'This analysis excludes ₦30M in unidentified\naggregated processor settlements',
             ha='center', fontsize=9, color='#7F8C8D', style='italic')

    plt.suptitle('CUSTOMER CONCENTRATION ANALYSIS (KNOWN CUSTOMERS)',
                 fontsize=16, fontweight='bold', y=0.98)
    pdf.savefig(fig, bbox_inches='tight')
    plt.close()

def create_unknown_revenue_deep_dive(pdf, df):
    """Deep dive into unknown/aggregated revenue patterns"""
    fig = plt.figure(figsize=(14, 10))
    gs = fig.add_gridspec(3, 2, hspace=0.4, wspace=0.3)

    # Filter customer transactions
    customer_txns = df[df['category'].isin(['CUSTOMER_PAYMENT', 'AUTOMATED_FUNDING'])].copy()
    customer_txns['entity'] = customer_txns['narration'].apply(extract_entity_name)

    unknown_txns = customer_txns[customer_txns['entity'] == 'UNKNOWN'].copy()
    known_txns = customer_txns[customer_txns['entity'] != 'UNKNOWN'].copy()

    # 1. Transaction count comparison
    ax1 = fig.add_subplot(gs[0, 0])

    categories = ['Known\nCustomers', 'Unknown/\nAggregated']
    counts = [len(known_txns), len(unknown_txns)]
    colors = ['#27AE60', '#E74C3C']

    bars = ax1.bar(categories, counts, color=colors, alpha=0.7, width=0.5)
    ax1.set_ylabel('Number of Transactions', fontsize=11, fontweight='bold')
    ax1.set_title('Transaction Volume: Known vs Unknown', fontsize=12, fontweight='bold')
    ax1.grid(axis='y', alpha=0.3)

    for bar, value in zip(bars, counts):
        height = bar.get_height()
        pct = (value / sum(counts) * 100)
        ax1.text(bar.get_x() + bar.get_width()/2., height,
                f'{int(value):,}\n({pct:.1f}%)',
                ha='center', va='bottom', fontsize=10, fontweight='bold')

    # 2. Average transaction size comparison
    ax2 = fig.add_subplot(gs[0, 1])

    avg_known = known_txns['credit'].mean() if len(known_txns) > 0 else 0
    avg_unknown = unknown_txns['credit'].mean() if len(unknown_txns) > 0 else 0

    bars = ax2.bar(categories, [avg_known, avg_unknown], color=colors, alpha=0.7, width=0.5)
    ax2.set_ylabel('Average Transaction Amount (₦)', fontsize=11, fontweight='bold')
    ax2.set_title('Average Transaction Size', fontsize=12, fontweight='bold')
    ax2.grid(axis='y', alpha=0.3)

    for bar, value in zip(bars, [avg_known, avg_unknown]):
        height = bar.get_height()
        ax2.text(bar.get_x() + bar.get_width()/2., height,
                format_currency(value),
                ha='center', va='bottom', fontsize=10, fontweight='bold')

    # 3. Time-based pattern of unknown transactions
    ax3 = fig.add_subplot(gs[1, :])

    unknown_txns['date_only'] = pd.to_datetime(unknown_txns['date']).dt.date
    daily_unknown = unknown_txns.groupby('date_only')['credit'].sum()

    known_txns['date_only'] = pd.to_datetime(known_txns['date']).dt.date
    daily_known = known_txns.groupby('date_only')['credit'].sum()

    ax3.plot(daily_unknown.index, daily_unknown.values, linewidth=2, color='#E74C3C',
            label='Unknown/Aggregated', alpha=0.7)
    ax3.fill_between(daily_unknown.index, daily_unknown.values, alpha=0.2, color='#E74C3C')

    ax3.plot(daily_known.index, daily_known.values, linewidth=2, color='#27AE60',
            label='Known Customers', alpha=0.7)
    ax3.fill_between(daily_known.index, daily_known.values, alpha=0.2, color='#27AE60')

    ax3.set_xlabel('Date', fontsize=11, fontweight='bold')
    ax3.set_ylabel('Daily Revenue (₦)', fontsize=11, fontweight='bold')
    ax3.set_title('Daily Revenue Trend: Known vs Unknown', fontsize=12, fontweight='bold')
    ax3.legend(fontsize=10, loc='upper left')
    ax3.grid(alpha=0.3)
    plt.setp(ax3.xaxis.get_majorticklabels(), rotation=45, ha='right', fontsize=8)

    # 4. Category breakdown of unknown transactions
    ax4 = fig.add_subplot(gs[2, 0])

    unknown_by_category = unknown_txns.groupby('category')['credit'].sum().sort_values(ascending=True)

    bars = ax4.barh(range(len(unknown_by_category)), unknown_by_category.values,
                    color='#E74C3C', alpha=0.7)
    ax4.set_yticks(range(len(unknown_by_category)))
    ax4.set_yticklabels(unknown_by_category.index, fontsize=9)
    ax4.set_xlabel('Revenue (₦)', fontsize=10, fontweight='bold')
    ax4.set_title('Unknown Revenue by Category', fontsize=11, fontweight='bold')
    ax4.grid(axis='x', alpha=0.3)

    for i, (bar, value) in enumerate(zip(bars, unknown_by_category.values)):
        ax4.text(value, i, f' {format_currency(value)}',
                va='center', fontsize=9, fontweight='bold')

    # 5. Subcategory breakdown
    ax5 = fig.add_subplot(gs[2, 1])

    unknown_by_subcat = unknown_txns.groupby('subcategory')['credit'].sum().sort_values(ascending=True).tail(6)

    bars = ax5.barh(range(len(unknown_by_subcat)), unknown_by_subcat.values,
                    color='#E67E22', alpha=0.7)
    ax5.set_yticks(range(len(unknown_by_subcat)))
    ax5.set_yticklabels([cat[:20] for cat in unknown_by_subcat.index], fontsize=9)
    ax5.set_xlabel('Revenue (₦)', fontsize=10, fontweight='bold')
    ax5.set_title('Unknown Revenue by Subcategory', fontsize=11, fontweight='bold')
    ax5.grid(axis='x', alpha=0.3)

    for i, (bar, value) in enumerate(zip(bars, unknown_by_subcat.values)):
        ax5.text(value, i, f' {format_currency(value)}',
                va='center', fontsize=9, fontweight='bold')

    plt.suptitle('DEEP DIVE: UNKNOWN/AGGREGATED REVENUE ANALYSIS',
                 fontsize=16, fontweight='bold', y=0.98, color='#C0392B')
    pdf.savefig(fig, bbox_inches='tight')
    plt.close()

def create_recommendations_page(pdf, analysis_data):
    """Create recommendations page focused on improving customer visibility"""
    fig, ax = plt.subplots(figsize=(11, 14))
    ax.axis('off')

    fig.text(0.5, 0.96, 'STRATEGIC RECOMMENDATIONS',
             ha='center', fontsize=20, fontweight='bold', color='#2C3E50')
    fig.text(0.5, 0.935, 'Priority: Improve Customer Revenue Attribution',
             ha='center', fontsize=13, color='#E74C3C', fontweight='bold')

    y_pos = 0.89

    # CRITICAL PRIORITY: Customer Visibility
    fig.text(0.5, y_pos, 'CRITICAL PRIORITY: FIX REVENUE ATTRIBUTION GAP',
             ha='center', fontsize=15, fontweight='bold', color='white',
             bbox=dict(boxstyle='round,pad=0.5', facecolor='#C0392B', edgecolor='#C0392B', linewidth=2))
    y_pos -= 0.05

    critical = [
        ('Action 1: Contact Payment Processor (THIS WEEK)', [
            f'• {analysis_data["unknown_pct"]:.1f}% of revenue ({format_currency(analysis_data["unknown_revenue"])}) has no customer attribution',
            '• Request detailed transaction data from Moniepoint/processor',
            '• Ask for breakdown of FND batch settlements into individual customers',
            '• Negotiate API access for real-time customer identification',
            '• Request historical data re-import with customer details',
            f'• Expected outcome: Identify customers behind ₦30M+ in revenue'
        ]),
        ('Action 2: Implement Customer ID Requirements (MONTH 1)', [
            '• Require customer name/email/phone at transaction initiation',
            '• Update payment flow to capture customer information',
            '• Build customer database linked to all transactions',
            '• Implement validation to prevent "unknown" transactions',
            '• Set up automated customer profile creation',
            '• Expected outcome: 100% customer identification going forward'
        ]),
        ('Action 3: Customer Data Integration (MONTH 2)', [
            '• Implement CRM system (HubSpot, Salesforce, or similar)',
            '• Create customer portal for self-service and data management',
            '• Set up customer segmentation based on transaction history',
            '• Enable automated customer communication workflows',
            '• Build customer analytics dashboard for account managers',
            '• Expected outcome: Complete customer lifecycle management'
        ])
    ]

    for title, items in critical:
        fig.text(0.08, y_pos, title, fontsize=11, fontweight='bold', color='#C0392B')
        y_pos -= 0.025
        for item in items:
            fig.text(0.10, y_pos, item, fontsize=9, color='#34495E')
            y_pos -= 0.020
        y_pos -= 0.015

    # HIGH PRIORITY: Known Customer Management
    fig.text(0.5, y_pos, 'HIGH PRIORITY: PROTECT & GROW KNOWN CUSTOMERS',
             ha='center', fontsize=14, fontweight='bold', color='white',
             bbox=dict(boxstyle='round,pad=0.5', facecolor='#E67E22', edgecolor='#E67E22', linewidth=2))
    y_pos -= 0.05

    high_priority = [
        ('Action 4: VIP Customer Program (IMMEDIATE)', [
            f'• Top {analysis_data["customers_for_80pct"]} known customers = 80% of identified revenue',
            f'• Total known customer revenue: {format_currency(analysis_data["known_revenue"])}',
            '• Assign dedicated account managers to top 20 customers',
            '• Weekly check-ins with top 10 customers',
            '• Offer volume-based discounts (1-2% for >₦500K transactions)',
            f'• Expected impact: Protect {format_currency(analysis_data["known_revenue"])} + 15% growth'
        ]),
        ('Action 5: Customer Retention Analysis (MONTH 1)', [
            '• Set up churn detection for known customers',
            '• Monitor transaction frequency and volume trends',
            '• Automated alerts for declining customer activity',
            '• Re-engagement campaigns for at-risk customers',
            '• Customer satisfaction surveys (NPS)',
            '• Expected outcome: Reduce churn by 20-30%'
        ])
    ]

    for title, items in high_priority:
        fig.text(0.08, y_pos, title, fontsize=11, fontweight='bold', color='#E67E22')
        y_pos -= 0.025
        for item in items:
            fig.text(0.10, y_pos, item, fontsize=9, color='#34495E')
            y_pos -= 0.020
        y_pos -= 0.015

    # MEDIUM PRIORITY: Business Intelligence
    fig.text(0.5, y_pos, 'MEDIUM PRIORITY: ENHANCED BUSINESS INTELLIGENCE',
             ha='center', fontsize=14, fontweight='bold', color='white',
             bbox=dict(boxstyle='round,pad=0.5', facecolor='#3498DB', edgecolor='#3498DB', linewidth=2))
    y_pos -= 0.05

    medium_priority = [
        ('Action 6: Advanced Analytics Platform (MONTHS 2-3)', [
            '• Build real-time customer analytics dashboard',
            '• Implement customer lifetime value (CLV) modeling',
            '• Set up cohort analysis and retention metrics',
            '• Create predictive churn models',
            '• Enable customer segmentation by behavior/value',
            '• Expected outcome: Data-driven customer strategy'
        ]),
        ('Action 7: Revenue Growth Initiatives (ONGOING)', [
            '• Expand payment channels (QR codes, e-commerce integrations)',
            '• Launch value-added services (premium analytics, API access)',
            '• Implement tiered pricing structure',
            '• Develop customer referral program',
            '• Create loyalty rewards for top customers',
            '• Expected outcome: 25-50% revenue growth over 12 months'
        ])
    ]

    for title, items in medium_priority:
        fig.text(0.08, y_pos, title, fontsize=11, fontweight='bold', color='#3498DB')
        y_pos -= 0.025
        for item in items:
            fig.text(0.10, y_pos, item, fontsize=9, color='#34495E')
            y_pos -= 0.020
        y_pos -= 0.010

    # Bottom summary
    y_pos -= 0.02
    fig.text(0.5, y_pos, 'EXPECTED IMPACT SUMMARY',
             ha='center', fontsize=12, fontweight='bold', color='#2C3E50',
             bbox=dict(boxstyle='round,pad=0.4', facecolor='#D5F4E6', edgecolor='#27AE60', linewidth=2))
    y_pos -= 0.04

    summary = [
        f'Revenue Visibility: 30% → 100% ({format_currency(analysis_data["unknown_revenue"])} identified)',
        f'Customer Relationships: {analysis_data["known_customers"]} → {analysis_data["total_customers"]}+ identified and managed',
        'Churn Reduction: Enable proactive retention (20-30% improvement expected)',
        'Revenue Growth: Better targeting and relationships = 25-50% growth potential',
        'Risk Mitigation: Reduce dependency on untracked revenue sources'
    ]

    for item in summary:
        fig.text(0.5, y_pos, f'• {item}', ha='center', fontsize=9,
                color='#27AE60', fontweight='bold')
        y_pos -= 0.025

    pdf.savefig(fig, bbox_inches='tight')
    plt.close()

def create_action_plan_page(pdf):
    """Create 90-day action plan focused on customer visibility"""
    fig, ax = plt.subplots(figsize=(11, 13))
    ax.axis('off')

    fig.text(0.5, 0.96, '90-DAY ACTION PLAN',
             ha='center', fontsize=20, fontweight='bold', color='#2C3E50')
    fig.text(0.5, 0.935, 'Focus: Solve the Customer Attribution Crisis',
             ha='center', fontsize=13, color='#C0392B', fontweight='bold')

    y_pos = 0.89

    # Week 1-2: CRITICAL
    fig.text(0.5, y_pos, 'WEEK 1-2: EMERGENCY RESPONSE (CRITICAL)',
             ha='center', fontsize=13, fontweight='bold', color='white',
             bbox=dict(boxstyle='round,pad=0.5', facecolor='#C0392B', edgecolor='#C0392B', linewidth=2))
    y_pos -= 0.05

    week1_2 = [
        '☐ Contact payment processor - request detailed customer data for aggregated settlements',
        '☐ Audit current transaction capture process - identify gaps in customer identification',
        '☐ Review all "UNKNOWN" transaction narrations - manually identify customers where possible',
        '☐ Call top 10 known customers - introduce account management and gather feedback',
        '☐ Begin documenting customer attribution requirements for system upgrade'
    ]

    for item in week1_2:
        fig.text(0.08, y_pos, item, fontsize=9, color='#34495E')
        y_pos -= 0.025
    y_pos -= 0.02

    # Week 3-4
    fig.text(0.5, y_pos, 'WEEK 3-4: FOUNDATION BUILDING',
             ha='center', fontsize=13, fontweight='bold', color='white',
             bbox=dict(boxstyle='round,pad=0.5', facecolor='#E67E22', edgecolor='#E67E22', linewidth=2))
    y_pos -= 0.05

    week3_4 = [
        '☐ Implement mandatory customer ID capture for all new transactions',
        '☐ Set up basic customer database with transaction history linkage',
        '☐ Assign account managers to top 20 known customers',
        '☐ Design VIP customer program benefits and communication plan',
        '☐ Create customer analytics dashboard (Phase 1 - basic metrics)'
    ]

    for item in week3_4:
        fig.text(0.08, y_pos, item, fontsize=9, color='#34495E')
        y_pos -= 0.025
    y_pos -= 0.02

    # Month 2
    fig.text(0.5, y_pos, 'MONTH 2: SYSTEM IMPLEMENTATION',
             ha='center', fontsize=13, fontweight='bold', color='white',
             bbox=dict(boxstyle='round,pad=0.5', facecolor='#F39C12', edgecolor='#F39C12', linewidth=2))
    y_pos -= 0.05

    month2 = [
        '☐ Complete processor data integration - import historical customer identifications',
        '☐ Launch CRM system with all known customers imported',
        '☐ Roll out VIP customer program to top 50 customers',
        '☐ Implement automated churn detection and alerts',
        '☐ Begin customer satisfaction survey program',
        '☐ Create customer segmentation model (high/medium/low value)',
        '☐ Set up weekly customer analytics review meetings'
    ]

    for item in month2:
        fig.text(0.08, y_pos, item, fontsize=9, color='#34495E')
        y_pos -= 0.025
    y_pos -= 0.02

    # Month 3
    fig.text(0.5, y_pos, 'MONTH 3: OPTIMIZATION & GROWTH',
             ha='center', fontsize=13, fontweight='bold', color='white',
             bbox=dict(boxstyle='round,pad=0.5', facecolor='#3498DB', edgecolor='#3498DB', linewidth=2))
    y_pos -= 0.05

    month3 = [
        '☐ Launch customer portal for self-service and profile management',
        '☐ Implement automated customer engagement workflows',
        '☐ Roll out tiered pricing based on customer value',
        '☐ Begin targeted marketing to newly identified customers',
        '☐ Launch customer referral program',
        '☐ Conduct business reviews with top 20 customers',
        '☐ Analyze results and plan next phase of customer strategy'
    ]

    for item in month3:
        fig.text(0.08, y_pos, item, fontsize=9, color='#34495E')
        y_pos -= 0.025
    y_pos -= 0.02

    # Success Metrics
    fig.text(0.5, y_pos, 'SUCCESS METRICS (90-Day Targets)',
             ha='center', fontsize=12, fontweight='bold', color='#2C3E50',
             bbox=dict(boxstyle='round,pad=0.4', facecolor='#D5F4E6', edgecolor='#27AE60', linewidth=2))
    y_pos -= 0.045

    metrics = [
        'Customer Attribution Rate: 30% → 100%',
        'Identified Customer Revenue: ₦13M → ₦43M+',
        'Customer Database Completeness: 0% → 95%+',
        'Top Customer Retention: 100% (zero churn in top 20)',
        'Customer Satisfaction Score (NPS): Baseline established, target >50',
        'Revenue from Known Customers: +15% growth',
        'Time to Customer Identification: <5 seconds per transaction'
    ]

    for metric in metrics:
        fig.text(0.5, y_pos, f'✓ {metric}', ha='center', fontsize=9,
                color='#27AE60', fontweight='bold')
        y_pos -= 0.025

    pdf.savefig(fig, bbox_inches='tight')
    plt.close()

def main():
    if len(sys.argv) < 2:
        print("Usage: python generate_bi_pdf_report_v2.py <path_to_ALL_TRANSACTIONS_categorized.csv>")
        sys.exit(1)

    input_csv = sys.argv[1]
    output_pdf = 'statements/BI_REPORT_CUSTOMER_VISIBILITY_ANALYSIS.pdf'

    print("="*70)
    print("BUSINESS INTELLIGENCE REPORT V2 - CUSTOMER VISIBILITY FOCUS")
    print("="*70)
    print(f"\nLoading data from {Path(input_csv).name}...")

    df = pd.read_csv(input_csv)
    print(f"✓ Loaded {len(df):,} transactions")

    print(f"\nAnalyzing customer revenue attribution...")

    # Analyze customer data
    customer_txns = df[df['category'].isin(['CUSTOMER_PAYMENT', 'AUTOMATED_FUNDING'])].copy()
    customer_txns['entity'] = customer_txns['narration'].apply(extract_entity_name)

    customer_summary = customer_txns.groupby('entity').agg({
        'credit': ['sum', 'count']
    }).reset_index()
    customer_summary.columns = ['Entity', 'Total_Revenue', 'Count']
    customer_summary = customer_summary.sort_values('Total_Revenue', ascending=False)

    # Calculate metrics
    total_customer_revenue = customer_summary['Total_Revenue'].sum()
    unknown_revenue = customer_summary[customer_summary['Entity'] == 'UNKNOWN']['Total_Revenue'].sum()
    known_revenue = total_customer_revenue - unknown_revenue

    unknown_pct = (unknown_revenue / total_customer_revenue * 100)
    known_pct = (known_revenue / total_customer_revenue * 100)

    known_customers = len(customer_summary[customer_summary['Entity'] != 'UNKNOWN'])
    total_customers = len(customer_summary)

    # Customer concentration (known only)
    known_customer_data = customer_summary[customer_summary['Entity'] != 'UNKNOWN'].copy()
    if len(known_customer_data) > 0:
        cumulative_revenue = known_customer_data['Total_Revenue'].cumsum()
        cumulative_pct = (cumulative_revenue / known_revenue * 100)
        customers_for_80pct = (cumulative_pct <= 80).sum()
    else:
        customers_for_80pct = 0

    analysis_data = {
        'total_customer_revenue': total_customer_revenue,
        'unknown_revenue': unknown_revenue,
        'known_revenue': known_revenue,
        'unknown_pct': unknown_pct,
        'known_pct': known_pct,
        'known_customers': known_customers,
        'total_customers': total_customers,
        'customers_for_80pct': customers_for_80pct
    }

    print(f"\n  ✓ Total customer revenue: {format_currency(total_customer_revenue)}")
    print(f"  ✓ Known customers: {known_customers} ({format_currency(known_revenue)}, {known_pct:.1f}%)")
    print(f"  ✓ Unknown/Aggregated: {format_currency(unknown_revenue)} ({unknown_pct:.1f}%)")
    print(f"  ✓ Customer concentration: Top {customers_for_80pct} = 80% of known revenue")

    print(f"\nGenerating comprehensive PDF report...")
    print("This may take 1-2 minutes...\n")

    with PdfPages(output_pdf) as pdf:
        print("  ✓ Creating cover page with critical findings...")
        create_cover_page(pdf, df, analysis_data)

        print("  ✓ Generating revenue visibility analysis charts...")
        create_revenue_visibility_charts(pdf, df, analysis_data)

        print("  ✓ Creating customer concentration analysis...")
        create_customer_concentration_analysis(pdf, customer_summary)

        print("  ✓ Building unknown revenue deep dive...")
        create_unknown_revenue_deep_dive(pdf, df)

        print("  ✓ Creating strategic recommendations...")
        create_recommendations_page(pdf, analysis_data)

        print("  ✓ Generating 90-day action plan...")
        create_action_plan_page(pdf)

        # Set PDF metadata
        d = pdf.infodict()
        d['Title'] = 'Business Intelligence Report V2 - Customer Visibility Analysis'
        d['Author'] = 'ARAFIS Analytics'
        d['Subject'] = 'Unknown Revenue Analysis & Customer Attribution Strategy'
        d['Keywords'] = 'Customer Visibility, Revenue Attribution, Business Intelligence'
        d['CreationDate'] = datetime.now()

    print(f"\n✓ PDF report saved to: {output_pdf}")
    print("\n" + "="*70)
    print("REPORT GENERATION COMPLETE")
    print("="*70)
    print(f"\nThis report includes:")
    print("  • Executive summary highlighting the ₦30M attribution gap")
    print("  • Revenue visibility crisis analysis with charts")
    print("  • Customer concentration analysis (known customers only)")
    print("  • Deep dive into unknown/aggregated revenue patterns")
    print("  • Strategic recommendations to fix customer visibility")
    print("  • 90-day action plan focused on customer attribution")
    print(f"\nCRITICAL: {unknown_pct:.1f}% of revenue lacks customer attribution!")
    print("Priority #1: Contact payment processor to get customer-level data")

if __name__ == '__main__':
    main()
