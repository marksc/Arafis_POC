#!/usr/bin/env python3
"""
ARAFIS Employee Payment Analysis - Visual PDF Report
Creates comprehensive PDF with charts, timelines, and anomaly detection

Usage: python generate_employee_analysis_pdf.py <path_to_ALL_TRANSACTIONS_categorized.csv>
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.dates as mdates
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

def extract_employee_name(narration):
    """Extract employee name from transaction narration"""
    patterns = [
        r'(?:TO|to)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,3})',
        r'([A-Z][A-Z\s]{10,})',
        r'Transfer.*?to\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,3})',
    ]

    for pattern in patterns:
        match = re.search(pattern, str(narration))
        if match:
            name = match.group(1).strip()
            if len(name) > 5 and not re.match(r'^[A-Z0-9_]+$', name):
                name = ' '.join(name.split())
                return name
    return None

def create_cover_page(pdf, analysis_data):
    """Create executive summary cover page"""
    fig, ax = plt.subplots(figsize=(11, 8.5))
    ax.axis('off')

    # Title
    fig.text(0.5, 0.88, 'EMPLOYEE PAYMENT ANALYSIS',
             ha='center', fontsize=28, fontweight='bold', color='#2C3E50')
    fig.text(0.5, 0.84, 'Payroll Patterns, Anomaly Detection & Risk Assessment',
             ha='center', fontsize=14, color='#34495E')

    # Date range
    fig.text(0.5, 0.79, f"Analysis Period: {analysis_data['date_range']}",
             ha='center', fontsize=11, color='#7F8C8D')

    # Key metrics
    y_pos = 0.70
    metrics = [
        ('Suspected Employees', analysis_data['total_employees'], '#3498DB'),
        ('Total Payroll', format_currency(analysis_data['total_payroll']), '#27AE60'),
        ('Payment Transactions', analysis_data['total_payments'], '#9B59B6'),
        ('Anomalies Detected', analysis_data['anomaly_count'], '#E74C3C')
    ]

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
        fig.text(x_pos + 0.06, y_current - 0.015, str(value),
                ha='center', fontsize=16, color=color, fontweight='bold')

    # Risk assessment box
    y_pos = 0.40
    if analysis_data['anomaly_count'] > 0:
        risk_level = 'HIGH RISK'
        risk_color = '#C0392B'
        risk_bg = '#FADBD8'
    else:
        risk_level = 'LOW RISK'
        risk_color = '#27AE60'
        risk_bg = '#D5F4E6'

    risk_box = mpatches.FancyBboxPatch((0.15, y_pos - 0.08), 0.7, 0.10,
                                       boxstyle="round,pad=0.01",
                                       facecolor=risk_bg, alpha=0.9,
                                       edgecolor=risk_color, linewidth=3)
    ax.add_patch(risk_box)

    fig.text(0.5, y_pos, f'RISK ASSESSMENT: {risk_level}',
             ha='center', fontsize=14, fontweight='bold', color=risk_color)

    if analysis_data['anomaly_count'] > 0:
        fig.text(0.5, y_pos - 0.035,
                 f"{analysis_data['anomaly_count']} anomalies detected requiring investigation",
                 ha='center', fontsize=11, color='#2C3E50')
        fig.text(0.5, y_pos - 0.055,
                 'Including: Off-hours payments and irregular patterns',
                 ha='center', fontsize=10, color='#7F8C8D')

    # Employee confidence breakdown
    y_pos = 0.25
    fig.text(0.5, y_pos, 'EMPLOYEE CONFIDENCE BREAKDOWN',
             ha='center', fontsize=12, fontweight='bold', color='#2C3E50',
             bbox=dict(boxstyle='round,pad=0.4', facecolor='#ECF0F1', edgecolor='#95A5A6'))

    y_pos -= 0.05
    conf_data = [
        (f"High Confidence: {analysis_data['high_conf_count']} employees", '#27AE60'),
        (f"Medium Confidence: {analysis_data['med_conf_count']} employees", '#F39C12'),
        (f"Low Confidence: {analysis_data['low_conf_count']} employees", '#E67E22')
    ]

    for text, color in conf_data:
        fig.text(0.5, y_pos, text, ha='center', fontsize=10,
                color=color, fontweight='bold')
        y_pos -= 0.03

    # Footer
    fig.text(0.5, 0.08, 'CONFIDENTIAL - INTERNAL USE ONLY',
             ha='center', fontsize=10, color='#95A5A6', style='italic')
    fig.text(0.5, 0.04, f'Generated: {datetime.now().strftime("%B %d, %Y at %I:%M %p")}',
             ha='center', fontsize=9, color='#BDC3C7')

    pdf.savefig(fig, bbox_inches='tight')
    plt.close()

def create_payment_timeline_chart(pdf, employee_payments, suspected_employees):
    """Create timeline visualization of all employee payments"""
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 10), height_ratios=[2, 1])

    # Prepare data
    employee_payments['datetime'] = pd.to_datetime(employee_payments['date'])
    employee_payments = employee_payments.sort_values('datetime')

    # Get top employees
    top_employees = suspected_employees.head(6)['Employee_Name'].tolist()

    # Filter to top employees
    plot_data = employee_payments[employee_payments['employee_name'].isin(top_employees)].copy()

    # Chart 1: Timeline scatter plot
    colors = plt.cm.Set3(range(len(top_employees)))
    color_map = dict(zip(top_employees, colors))

    for employee in top_employees:
        emp_data = plot_data[plot_data['employee_name'] == employee]

        if len(emp_data) == 0:
            continue

        # Plot payments
        ax1.scatter(emp_data['datetime'], emp_data['debit'],
                   s=emp_data['debit']/1000, alpha=0.6,
                   color=color_map[employee], label=employee,
                   edgecolors='black', linewidths=1)

        # Connect with lines
        ax1.plot(emp_data['datetime'], emp_data['debit'],
                color=color_map[employee], alpha=0.3, linewidth=1.5)

    ax1.set_ylabel('Payment Amount (₦)', fontsize=11, fontweight='bold')
    ax1.set_title('Employee Payment Timeline (Size = Amount)\n',
                  fontsize=13, fontweight='bold')
    ax1.legend(loc='upper left', fontsize=9, ncol=2)
    ax1.grid(alpha=0.3)
    ax1.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d'))
    plt.setp(ax1.xaxis.get_majorticklabels(), rotation=45, ha='right')

    # Highlight off-hours payments
    off_hours = plot_data[(plot_data['hour'] < 6) | (plot_data['hour'] >= 23)]
    if len(off_hours) > 0:
        ax1.scatter(off_hours['datetime'], off_hours['debit'],
                   s=200, facecolors='none', edgecolors='red',
                   linewidths=3, label='OFF-HOURS')

        for idx, row in off_hours.iterrows():
            ax1.annotate('OFF-HOURS',
                        xy=(row['datetime'], row['debit']),
                        xytext=(10, 10), textcoords='offset points',
                        fontsize=8, color='red', fontweight='bold',
                        bbox=dict(boxstyle='round,pad=0.3', facecolor='yellow', alpha=0.7),
                        arrowprops=dict(arrowstyle='->', color='red', lw=2))

    # Chart 2: Daily payment volume
    daily_payments = plot_data.groupby(plot_data['datetime'].dt.date).agg({
        'debit': 'sum',
        'employee_name': 'count'
    }).reset_index()
    daily_payments.columns = ['date', 'total_amount', 'count']

    ax2.bar(daily_payments['date'], daily_payments['total_amount'],
           color='#3498DB', alpha=0.6, label='Total Amount')
    ax2_twin = ax2.twinx()
    ax2_twin.plot(daily_payments['date'], daily_payments['count'],
                 color='#E74C3C', marker='o', linewidth=2,
                 markersize=6, label='Payment Count')

    ax2.set_xlabel('Date', fontsize=11, fontweight='bold')
    ax2.set_ylabel('Total Amount (₦)', fontsize=10, fontweight='bold', color='#3498DB')
    ax2_twin.set_ylabel('Payment Count', fontsize=10, fontweight='bold', color='#E74C3C')
    ax2.set_title('Daily Payment Activity', fontsize=12, fontweight='bold')
    ax2.grid(alpha=0.3)
    ax2.tick_params(axis='y', labelcolor='#3498DB')
    ax2_twin.tick_params(axis='y', labelcolor='#E74C3C')

    # Format x-axis
    ax2.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d'))
    plt.setp(ax2.xaxis.get_majorticklabels(), rotation=45, ha='right')

    # Legends
    lines1, labels1 = ax2.get_legend_handles_labels()
    lines2, labels2 = ax2_twin.get_legend_handles_labels()
    ax2.legend(lines1 + lines2, labels1 + labels2, loc='upper left', fontsize=9)

    plt.suptitle('EMPLOYEE PAYMENT TIMELINE ANALYSIS', fontsize=16, fontweight='bold', y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.97])
    pdf.savefig(fig, bbox_inches='tight')
    plt.close()

def create_payment_patterns_chart(pdf, employee_payments):
    """Create charts showing payment patterns"""
    fig = plt.figure(figsize=(14, 10))
    gs = fig.add_gridspec(2, 2, hspace=0.35, wspace=0.3)

    employee_payments['datetime'] = pd.to_datetime(employee_payments['date'])
    employee_payments['day_of_week'] = employee_payments['datetime'].dt.day_name()
    employee_payments['hour'] = employee_payments['datetime'].dt.hour
    employee_payments['day_of_month'] = employee_payments['datetime'].dt.day

    # 1. Payment by day of week
    ax1 = fig.add_subplot(gs[0, 0])

    day_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    day_counts = employee_payments['day_of_week'].value_counts().reindex(day_order, fill_value=0)

    colors_day = ['#27AE60' if day in ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
                  else '#E74C3C' for day in day_order]

    bars = ax1.bar(range(len(day_order)), day_counts.values, color=colors_day, alpha=0.7)
    ax1.set_xticks(range(len(day_order)))
    ax1.set_xticklabels([d[:3] for d in day_order], fontsize=9)
    ax1.set_ylabel('Number of Payments', fontsize=10, fontweight='bold')
    ax1.set_title('Payments by Day of Week', fontsize=12, fontweight='bold')
    ax1.grid(axis='y', alpha=0.3)

    for i, (bar, value) in enumerate(zip(bars, day_counts.values)):
        if value > 0:
            ax1.text(i, value, str(int(value)), ha='center', va='bottom',
                    fontsize=9, fontweight='bold')

    # 2. Payment by hour
    ax2 = fig.add_subplot(gs[0, 1])

    hour_counts = employee_payments['hour'].value_counts().sort_index()

    # Color code: red for off-hours, green for business hours
    colors_hour = ['#E74C3C' if (h < 6 or h >= 23) else
                   '#F39C12' if (h < 8 or h >= 18) else
                   '#27AE60' for h in hour_counts.index]

    bars = ax2.bar(hour_counts.index, hour_counts.values, color=colors_hour, alpha=0.7)
    ax2.set_xlabel('Hour of Day', fontsize=10, fontweight='bold')
    ax2.set_ylabel('Number of Payments', fontsize=10, fontweight='bold')
    ax2.set_title('Payments by Hour (Red=Off-Hours, Yellow=Extended, Green=Business)',
                  fontsize=11, fontweight='bold')
    ax2.grid(axis='y', alpha=0.3)
    ax2.set_xticks(range(0, 24, 3))

    for bar, value in zip(bars, hour_counts.values):
        if value > 0:
            ax2.text(bar.get_x() + bar.get_width()/2, value, str(int(value)),
                    ha='center', va='bottom', fontsize=8, fontweight='bold')

    # 3. Payment day of month heatmap
    ax3 = fig.add_subplot(gs[1, 0])

    day_month_counts = employee_payments['day_of_month'].value_counts().sort_index()

    bars = ax3.barh(range(len(day_month_counts)), day_month_counts.values,
                    color='#9B59B6', alpha=0.7)
    ax3.set_yticks(range(len(day_month_counts)))
    ax3.set_yticklabels([f"Day {int(d)}" for d in day_month_counts.index], fontsize=8)
    ax3.set_xlabel('Number of Payments', fontsize=10, fontweight='bold')
    ax3.set_title('Payments by Day of Month', fontsize=12, fontweight='bold')
    ax3.grid(axis='x', alpha=0.3)
    ax3.invert_yaxis()

    for i, (bar, value) in enumerate(zip(bars, day_month_counts.values)):
        ax3.text(value, i, f' {int(value)}', va='center',
                fontsize=8, fontweight='bold')

    # 4. Summary statistics table
    ax4 = fig.add_subplot(gs[1, 1])
    ax4.axis('off')

    y_pos = 0.95
    fig.text(0.75, y_pos, 'PAYMENT PATTERN SUMMARY', ha='center', fontsize=12,
             fontweight='bold', color='#2C3E50',
             bbox=dict(boxstyle='round,pad=0.4', facecolor='#ECF0F1', edgecolor='#34495E'))

    y_pos -= 0.12

    # Calculate stats
    business_hours = employee_payments[(employee_payments['hour'] >= 8) & (employee_payments['hour'] < 18)]
    off_hours = employee_payments[(employee_payments['hour'] < 6) | (employee_payments['hour'] >= 23)]
    weekday = employee_payments[~employee_payments['day_of_week'].isin(['Saturday', 'Sunday'])]
    weekend = employee_payments[employee_payments['day_of_week'].isin(['Saturday', 'Sunday'])]

    stats = [
        ('Total Payments:', f"{len(employee_payments)}", '#3498DB'),
        ('Business Hours (8AM-6PM):', f"{len(business_hours)} ({len(business_hours)/len(employee_payments)*100:.0f}%)", '#27AE60'),
        ('Off-Hours (11PM-6AM):', f"{len(off_hours)} ({len(off_hours)/len(employee_payments)*100:.0f}%)", '#E74C3C'),
        ('Weekday Payments:', f"{len(weekday)} ({len(weekday)/len(employee_payments)*100:.0f}%)", '#27AE60'),
        ('Weekend Payments:', f"{len(weekend)} ({len(weekend)/len(employee_payments)*100:.0f}%)", '#E74C3C'),
        ('', '', 'white'),
        ('Most Common Day:', employee_payments['day_of_week'].mode()[0] if len(employee_payments) > 0 else 'N/A', '#9B59B6'),
        ('Most Common Hour:', f"{int(employee_payments['hour'].mode()[0])}:00" if len(employee_payments) > 0 else 'N/A', '#9B59B6'),
    ]

    for label, value, color in stats:
        if label:
            fig.text(0.55, y_pos, label, fontsize=9, fontweight='bold', color='#2C3E50')
            fig.text(0.95, y_pos, value, fontsize=9, fontweight='bold', color=color, ha='right')
        y_pos -= 0.08

    plt.suptitle('PAYMENT PATTERN ANALYSIS', fontsize=16, fontweight='bold', y=0.98)
    pdf.savefig(fig, bbox_inches='tight')
    plt.close()

def create_employee_profiles_page(pdf, suspected_employees, employee_payments):
    """Create detailed employee profiles"""
    fig = plt.figure(figsize=(11, 14))
    gs = fig.add_gridspec(6, 1, hspace=0.6)

    fig.text(0.5, 0.97, 'TOP EMPLOYEE PROFILES', ha='center',
             fontsize=18, fontweight='bold', color='#2C3E50')

    employee_payments['datetime'] = pd.to_datetime(employee_payments['date'])

    top_employees = suspected_employees.head(6)

    for i, (idx, emp) in enumerate(top_employees.iterrows()):
        ax = fig.add_subplot(gs[i])
        ax.axis('off')

        emp_name = emp['Employee_Name']
        emp_data = employee_payments[employee_payments['employee_name'] == emp_name].sort_values('datetime')

        y_pos = 0.85

        # Header
        conf_colors = {'HIGH': '#27AE60', 'MEDIUM': '#F39C12', 'LOW': '#E67E22'}
        conf_color = conf_colors.get(emp['Confidence_Level'], '#95A5A6')

        fig.text(0.08, y_pos, f"{i+1}. {emp_name}", fontsize=12, fontweight='bold',
                color='#2C3E50', transform=ax.transAxes)
        fig.text(0.92, y_pos, emp['Confidence_Level'], fontsize=10, fontweight='bold',
                color='white', ha='right', transform=ax.transAxes,
                bbox=dict(boxstyle='round,pad=0.3', facecolor=conf_color))

        y_pos -= 0.15

        # Metrics
        metrics_text = f"""
        Total Paid: {format_currency(emp['Total_Paid'])}  |  Payments: {int(emp['Payment_Count'])}  |  Avg: {format_currency(emp['Avg_Payment'])}
        Period: {emp['First_Payment'][:10]} to {emp['Last_Payment'][:10]}
        """

        fig.text(0.08, y_pos, metrics_text.strip(), fontsize=9, color='#34495E',
                transform=ax.transAxes, verticalalignment='top')

        y_pos -= 0.25

        # Payment history mini-timeline
        if len(emp_data) > 0:
            # Create mini timeline
            mini_ax = fig.add_axes([0.08, y_pos - 0.15, 0.84, 0.12], transform=ax.transAxes)

            mini_ax.scatter(emp_data['datetime'], emp_data['debit'],
                          s=emp_data['debit']/500, alpha=0.6,
                          color='#3498DB', edgecolors='black', linewidths=1)
            mini_ax.plot(emp_data['datetime'], emp_data['debit'],
                        color='#3498DB', alpha=0.3, linewidth=1.5)

            # Highlight off-hours
            off_hours_emp = emp_data[(emp_data['hour'] < 6) | (emp_data['hour'] >= 23)]
            if len(off_hours_emp) > 0:
                mini_ax.scatter(off_hours_emp['datetime'], off_hours_emp['debit'],
                              s=150, facecolors='none', edgecolors='red', linewidths=2)

            mini_ax.set_ylabel('Amount', fontsize=8)
            mini_ax.grid(alpha=0.3, linewidth=0.5)
            mini_ax.tick_params(labelsize=7)
            mini_ax.xaxis.set_major_formatter(mdates.DateFormatter('%m-%d'))

    pdf.savefig(fig, bbox_inches='tight')
    plt.close()

def create_anomaly_detection_page(pdf, anomalies, employee_payments):
    """Create anomaly detection summary page"""
    fig, ax = plt.subplots(figsize=(11, 13))
    ax.axis('off')

    fig.text(0.5, 0.96, 'ANOMALY DETECTION & RISK ASSESSMENT',
             ha='center', fontsize=20, fontweight='bold', color='#C0392B')

    y_pos = 0.90

    if len(anomalies) == 0:
        fig.text(0.5, 0.5, 'NO ANOMALIES DETECTED',
                ha='center', fontsize=24, fontweight='bold', color='#27AE60')
        fig.text(0.5, 0.45, 'All employee payments follow expected patterns',
                ha='center', fontsize=14, color='#7F8C8D')
    else:
        # Anomaly 1: Off-hours payments
        employee_payments['datetime'] = pd.to_datetime(employee_payments['date'])
        employee_payments['hour'] = employee_payments['datetime'].dt.hour
        off_hours = employee_payments[(employee_payments['hour'] < 6) | (employee_payments['hour'] >= 23)]

        if len(off_hours) > 0:
            fig.text(0.5, y_pos, 'CRITICAL: OFF-HOURS PAYMENTS',
                    ha='center', fontsize=14, fontweight='bold', color='white',
                    bbox=dict(boxstyle='round,pad=0.5', facecolor='#C0392B'))
            y_pos -= 0.06

            fig.text(0.08, y_pos, f'Found {len(off_hours)} payments made between 11PM-6AM',
                    fontsize=11, fontweight='bold', color='#E74C3C')
            y_pos -= 0.04

            for idx, row in off_hours.iterrows():
                date_str = row['datetime'].strftime('%Y-%m-%d %H:%M')
                fig.text(0.10, y_pos,
                        f"• {row['employee_name']}: {format_currency(row['debit'])} at {date_str}",
                        fontsize=10, color='#34495E')
                y_pos -= 0.03

            y_pos -= 0.03
            fig.text(0.08, y_pos, 'Risk: Unauthorized access or processing outside business hours',
                    fontsize=10, color='#E74C3C', style='italic')
            y_pos -= 0.03
            fig.text(0.08, y_pos, 'Action: Review system access logs and verify authorization',
                    fontsize=10, color='#34495E', fontweight='bold')
            y_pos -= 0.06

        # Other anomalies
        for anomaly in anomalies:
            if anomaly['type'] == 'OFF_HOURS_PAYMENT':
                continue  # Already handled above

            if anomaly['type'] == 'ROUND_AMOUNTS':
                fig.text(0.5, y_pos, 'WARNING: ROUND NUMBER PAYMENTS',
                        ha='center', fontsize=13, fontweight='bold', color='white',
                        bbox=dict(boxstyle='round,pad=0.4', facecolor='#E67E22'))
                y_pos -= 0.05

                fig.text(0.08, y_pos,
                        f"Found {anomaly['count']} payments in exact multiples of ₦10,000",
                        fontsize=10, fontweight='bold', color='#E67E22')
                y_pos -= 0.03
                fig.text(0.08, y_pos,
                        f"Total amount: {format_currency(anomaly['total_amount'])}",
                        fontsize=10, color='#34495E')
                y_pos -= 0.03
                fig.text(0.08, y_pos,
                        'Risk: Potential ghost employees or expense padding',
                        fontsize=10, color='#E67E22', style='italic')
                y_pos -= 0.06

        # Recommendations section
        y_pos -= 0.02
        fig.text(0.5, y_pos, 'IMMEDIATE ACTIONS REQUIRED',
                ha='center', fontsize=13, fontweight='bold', color='#2C3E50',
                bbox=dict(boxstyle='round,pad=0.4', facecolor='#FEF5E7', edgecolor='#F39C12'))
        y_pos -= 0.06

        actions = [
            '1. Investigate all off-hours payments - verify authorization and business purpose',
            '2. Review system access logs for payment processing activities at suspicious times',
            '3. Implement dual authorization for all employee payments >₦100K',
            '4. Restrict payment processing to business hours (8AM-6PM) via system controls',
            '5. Cross-reference employee names with HR records to verify legitimacy',
            '6. Audit payment approvals for the flagged transactions',
            '7. Set up automated alerts for future off-hours payment attempts'
        ]

        for action in actions:
            fig.text(0.08, y_pos, action, fontsize=10, color='#34495E')
            y_pos -= 0.04

    pdf.savefig(fig, bbox_inches='tight')
    plt.close()

def main():
    if len(sys.argv) < 2:
        print("Usage: python generate_employee_analysis_pdf.py <path_to_ALL_TRANSACTIONS_categorized.csv>")
        sys.exit(1)

    input_csv = sys.argv[1]
    output_pdf = 'statements/EMPLOYEE_PAYMENT_ANALYSIS_REPORT.pdf'

    print("="*70)
    print("EMPLOYEE PAYMENT ANALYSIS - PDF REPORT GENERATOR")
    print("="*70)
    print(f"\nLoading data from {Path(input_csv).name}...")

    df = pd.read_csv(input_csv)
    print(f"✓ Loaded {len(df):,} transactions")

    # Analyze employee payments
    print("\nAnalyzing employee payment patterns...")

    # Identify employees
    potential_payments = df[
        (df['debit'] > 0) &
        (df['debit'] < 1_000_000) &
        (df['category'].isin(['STAFF_PAYMENT', 'OTHER_EXPENSE', 'SUPPLIER_PAYMENT']))
    ].copy()

    potential_payments['employee_name'] = potential_payments['narration'].apply(extract_employee_name)
    employee_payments = potential_payments[potential_payments['employee_name'].notna()].copy()

    # Load suspected employees from CSV
    try:
        suspected_employees = pd.read_csv('statements/SUSPECTED_EMPLOYEES_LIST.csv')
    except:
        print("Error: SUSPECTED_EMPLOYEES_LIST.csv not found. Run analyze_employee_payments.py first.")
        sys.exit(1)

    # Calculate anomalies
    employee_payments['datetime'] = pd.to_datetime(employee_payments['date'])
    employee_payments['hour'] = employee_payments['datetime'].dt.hour

    anomalies = []
    off_hours = employee_payments[(employee_payments['hour'] < 6) | (employee_payments['hour'] >= 23)]
    if len(off_hours) > 0:
        anomalies.append({'type': 'OFF_HOURS_PAYMENT', 'count': len(off_hours)})

    # Prepare analysis data
    analysis_data = {
        'date_range': f"{df['date'].min()[:10]} to {df['date'].max()[:10]}",
        'total_employees': len(suspected_employees),
        'total_payroll': suspected_employees['Total_Paid'].sum(),
        'total_payments': len(employee_payments),
        'anomaly_count': len(anomalies),
        'high_conf_count': len(suspected_employees[suspected_employees['Confidence_Level'] == 'HIGH']),
        'med_conf_count': len(suspected_employees[suspected_employees['Confidence_Level'] == 'MEDIUM']),
        'low_conf_count': len(suspected_employees[suspected_employees['Confidence_Level'] == 'LOW'])
    }

    print(f"  ✓ Suspected employees: {analysis_data['total_employees']}")
    print(f"  ✓ Total payroll: {format_currency(analysis_data['total_payroll'])}")
    print(f"  ✓ Anomalies detected: {analysis_data['anomaly_count']}")

    print(f"\nGenerating PDF report...")

    with PdfPages(output_pdf) as pdf:
        print("  ✓ Creating cover page...")
        create_cover_page(pdf, analysis_data)

        print("  ✓ Generating payment timeline...")
        create_payment_timeline_chart(pdf, employee_payments, suspected_employees)

        print("  ✓ Creating payment pattern analysis...")
        create_payment_patterns_chart(pdf, employee_payments)

        print("  ✓ Building employee profiles...")
        create_employee_profiles_page(pdf, suspected_employees, employee_payments)

        print("  ✓ Generating anomaly detection page...")
        create_anomaly_detection_page(pdf, anomalies, employee_payments)

        # Set metadata
        d = pdf.infodict()
        d['Title'] = 'Employee Payment Analysis Report'
        d['Author'] = 'ARAFIS Analytics'
        d['Subject'] = 'Payroll Analysis, Pattern Detection & Anomaly Detection'
        d['CreationDate'] = datetime.now()

    print(f"\n✓ PDF report saved to: {output_pdf}")
    print("\n" + "="*70)
    print("REPORT GENERATION COMPLETE")
    print("="*70)
    print(f"\nThe report includes:")
    print("  • Executive summary with risk assessment")
    print("  • Payment timeline visualization with anomaly highlighting")
    print("  • Payment pattern analysis (day, hour, frequency)")
    print("  • Top 6 employee profiles with mini-timelines")
    print("  • Anomaly detection summary with action items")

if __name__ == '__main__':
    main()
