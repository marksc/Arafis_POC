#!/usr/bin/env python3
"""
ARAFIS Employee Payment Analysis & Anomaly Detection
Identifies suspected employees, analyzes payment patterns, and detects irregularities

Usage: python analyze_employee_payments.py <path_to_ALL_TRANSACTIONS_categorized.csv>
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import sys
from pathlib import Path
import re
from collections import Counter

def format_currency(amount):
    """Format amount as Nigerian Naira"""
    return f"₦{amount:,.2f}"

def extract_employee_name(narration):
    """Extract potential employee name from transaction narration"""
    # Common employee name patterns
    patterns = [
        r'(?:TO|to)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,3})',  # TO Name Name
        r'([A-Z][A-Z\s]{10,})',  # All caps names
        r'Transfer.*?to\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,3})',  # Transfer to Name
    ]

    for pattern in patterns:
        match = re.search(pattern, str(narration))
        if match:
            name = match.group(1).strip()
            # Filter out common non-name patterns
            if len(name) > 5 and not re.match(r'^[A-Z0-9_]+$', name):
                # Clean up the name
                name = ' '.join(name.split())
                return name

    return None

def identify_employees(df):
    """Identify suspected employees from transaction data"""
    print("\n" + "="*70)
    print("EMPLOYEE IDENTIFICATION ANALYSIS")
    print("="*70)

    # Method 1: Transactions categorized as STAFF_PAYMENT
    staff_payments = df[df['category'] == 'STAFF_PAYMENT'].copy()

    print(f"\nMethod 1: Categorized STAFF_PAYMENT transactions")
    print(f"  Found: {len(staff_payments)} staff payment transactions")
    print(f"  Total amount: {format_currency(staff_payments['debit'].sum())}")

    # Extract employee names
    staff_payments['employee_name'] = staff_payments['narration'].apply(extract_employee_name)

    # Method 2: Look for recurring payments to individuals
    # Filter for debit transactions that might be salaries
    potential_salary = df[
        (df['debit'] > 0) &
        (df['debit'] < 1_000_000) &  # Reasonable salary range
        (df['category'].isin(['STAFF_PAYMENT', 'OTHER_EXPENSE', 'SUPPLIER_PAYMENT']))
    ].copy()

    potential_salary['employee_name'] = potential_salary['narration'].apply(extract_employee_name)

    # Aggregate by potential employee name
    employee_summary = potential_salary[potential_salary['employee_name'].notna()].groupby('employee_name').agg({
        'debit': ['sum', 'count', 'mean', 'std', 'min', 'max'],
        'date': ['min', 'max']
    }).reset_index()

    employee_summary.columns = ['Employee_Name', 'Total_Paid', 'Payment_Count',
                                'Avg_Payment', 'Std_Payment', 'Min_Payment', 'Max_Payment',
                                'First_Payment', 'Last_Payment']

    # Calculate payment regularity
    employee_summary['Days_Span'] = (
        pd.to_datetime(employee_summary['Last_Payment']) -
        pd.to_datetime(employee_summary['First_Payment'])
    ).dt.days + 1

    employee_summary['Avg_Days_Between'] = employee_summary['Days_Span'] / (employee_summary['Payment_Count'] - 1)
    employee_summary['Avg_Days_Between'] = employee_summary['Avg_Days_Between'].fillna(0)

    # Score employees based on multiple factors
    employee_summary['Employee_Confidence'] = 0

    # Factor 1: Regular payments (higher count = more likely employee)
    employee_summary.loc[employee_summary['Payment_Count'] >= 3, 'Employee_Confidence'] += 30
    employee_summary.loc[employee_summary['Payment_Count'] >= 5, 'Employee_Confidence'] += 20

    # Factor 2: Consistent payment amounts (lower std = more likely salary)
    employee_summary['Payment_CV'] = employee_summary['Std_Payment'] / employee_summary['Avg_Payment']
    employee_summary.loc[employee_summary['Payment_CV'] < 0.3, 'Employee_Confidence'] += 30

    # Factor 3: Regular intervals (payments at regular intervals)
    employee_summary.loc[
        (employee_summary['Avg_Days_Between'] >= 25) &
        (employee_summary['Avg_Days_Between'] <= 35),
        'Employee_Confidence'
    ] += 25  # Monthly payments

    employee_summary.loc[
        (employee_summary['Avg_Days_Between'] >= 12) &
        (employee_summary['Avg_Days_Between'] <= 16),
        'Employee_Confidence'
    ] += 25  # Bi-weekly payments

    # Factor 4: Categorized as STAFF_PAYMENT
    staff_names = set(staff_payments['employee_name'].dropna().unique())
    employee_summary.loc[
        employee_summary['Employee_Name'].isin(staff_names),
        'Employee_Confidence'
    ] += 50

    # Sort by confidence
    employee_summary = employee_summary.sort_values('Employee_Confidence', ascending=False)

    # Categorize confidence levels
    def confidence_level(score):
        if score >= 80:
            return 'HIGH'
        elif score >= 50:
            return 'MEDIUM'
        elif score >= 30:
            return 'LOW'
        else:
            return 'UNLIKELY'

    employee_summary['Confidence_Level'] = employee_summary['Employee_Confidence'].apply(confidence_level)

    # Filter to likely employees
    suspected_employees = employee_summary[employee_summary['Employee_Confidence'] >= 30].copy()

    print(f"\nMethod 2: Pattern-based identification")
    print(f"  Analyzed: {len(employee_summary)} unique payment recipients")
    print(f"  Suspected employees: {len(suspected_employees)}")

    print(f"\n  Confidence breakdown:")
    for level in ['HIGH', 'MEDIUM', 'LOW']:
        count = len(suspected_employees[suspected_employees['Confidence_Level'] == level])
        total_paid = suspected_employees[suspected_employees['Confidence_Level'] == level]['Total_Paid'].sum()
        print(f"    {level}: {count} employees, {format_currency(total_paid)} paid")

    return employee_summary, suspected_employees, staff_payments, potential_salary

def analyze_payment_patterns(suspected_employees, all_payments):
    """Analyze when and how regularly employees are paid"""
    print("\n" + "="*70)
    print("PAYMENT PATTERN ANALYSIS")
    print("="*70)

    # Filter to high/medium confidence employees
    likely_employees = suspected_employees[
        suspected_employees['Confidence_Level'].isin(['HIGH', 'MEDIUM'])
    ]['Employee_Name'].tolist()

    employee_payments = all_payments[
        all_payments['employee_name'].isin(likely_employees)
    ].copy()

    employee_payments['datetime'] = pd.to_datetime(employee_payments['date'])
    employee_payments['day_of_week'] = employee_payments['datetime'].dt.day_name()
    employee_payments['day_of_month'] = employee_payments['datetime'].dt.day
    employee_payments['hour'] = employee_payments['datetime'].dt.hour
    employee_payments['month'] = employee_payments['datetime'].dt.to_period('M')

    # Payment day of week analysis
    print(f"\nPayment Day Analysis:")
    day_counts = employee_payments['day_of_week'].value_counts()
    day_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']

    for day in day_order:
        if day in day_counts.index:
            count = day_counts[day]
            pct = (count / len(employee_payments) * 100)
            print(f"  {day:<10} {count:>3} payments ({pct:>5.1f}%)")

    # Payment day of month analysis
    print(f"\nPayment Day of Month (Top 10):")
    day_of_month_counts = employee_payments['day_of_month'].value_counts().head(10)
    for day, count in day_of_month_counts.items():
        pct = (count / len(employee_payments) * 100)
        print(f"  Day {day:>2} of month: {count:>3} payments ({pct:>5.1f}%)")

    # Payment hour analysis
    print(f"\nPayment Time Analysis:")
    hour_counts = employee_payments['hour'].value_counts().sort_index()
    for hour, count in hour_counts.items():
        pct = (count / len(employee_payments) * 100)
        time_str = f"{hour:02d}:00"
        print(f"  {time_str} - {count:>3} payments ({pct:>5.1f}%)")

    # Monthly payment analysis
    print(f"\nMonthly Payment Frequency:")
    monthly_counts = employee_payments.groupby('month').agg({
        'employee_name': 'count',
        'debit': 'sum'
    })
    monthly_counts.columns = ['Payment_Count', 'Total_Amount']

    for month, row in monthly_counts.iterrows():
        print(f"  {month}: {row['Payment_Count']:>3} payments, {format_currency(row['Total_Amount'])}")

    # Individual employee payment schedules
    print(f"\n" + "="*70)
    print("INDIVIDUAL EMPLOYEE PAYMENT SCHEDULES")
    print("="*70)

    for employee in likely_employees[:15]:  # Top 15 employees
        emp_data = employee_payments[employee_payments['employee_name'] == employee].sort_values('datetime')

        if len(emp_data) == 0:
            continue

        print(f"\n{employee}")
        print(f"  Total payments: {len(emp_data)}")
        print(f"  Total amount: {format_currency(emp_data['debit'].sum())}")
        print(f"  Average: {format_currency(emp_data['debit'].mean())}")
        print(f"  Period: {emp_data['datetime'].min().date()} to {emp_data['datetime'].max().date()}")

        # Calculate intervals
        if len(emp_data) > 1:
            emp_data['days_since_last'] = emp_data['datetime'].diff().dt.days
            avg_interval = emp_data['days_since_last'].mean()

            payment_schedule = "Unknown"
            if 25 <= avg_interval <= 35:
                payment_schedule = "Monthly"
            elif 12 <= avg_interval <= 16:
                payment_schedule = "Bi-weekly"
            elif 6 <= avg_interval <= 8:
                payment_schedule = "Weekly"

            print(f"  Payment schedule: {payment_schedule} (avg {avg_interval:.1f} days)")

        # Show payment history
        print(f"  Payment history:")
        for idx, row in emp_data.iterrows():
            date_str = row['datetime'].strftime('%Y-%m-%d %H:%M')
            amount_str = format_currency(row['debit'])
            print(f"    {date_str} - {amount_str}")

    return employee_payments

def detect_anomalies(suspected_employees, all_payments):
    """Detect suspicious patterns in employee payments"""
    print("\n" + "="*70)
    print("ANOMALY DETECTION")
    print("="*70)

    anomalies = []

    # Get likely employees
    likely_employees = suspected_employees[
        suspected_employees['Confidence_Level'].isin(['HIGH', 'MEDIUM'])
    ]

    # Anomaly 1: Off-hours payments
    all_payments['datetime'] = pd.to_datetime(all_payments['date'])
    all_payments['hour'] = all_payments['datetime'].dt.hour

    off_hours = all_payments[
        (all_payments['employee_name'].isin(likely_employees['Employee_Name'])) &
        ((all_payments['hour'] < 6) | (all_payments['hour'] >= 23))
    ]

    if len(off_hours) > 0:
        print(f"\n⚠ ANOMALY: Off-hours employee payments")
        print(f"  Found {len(off_hours)} payments made between 11PM-6AM")
        for idx, row in off_hours.iterrows():
            date_str = row['datetime'].strftime('%Y-%m-%d %H:%M')
            print(f"    {row['employee_name']}: {format_currency(row['debit'])} at {date_str}")
        anomalies.append({
            'type': 'OFF_HOURS_PAYMENT',
            'count': len(off_hours),
            'total_amount': off_hours['debit'].sum()
        })

    # Anomaly 2: Weekend payments
    all_payments['day_of_week'] = all_payments['datetime'].dt.day_name()
    weekend_payments = all_payments[
        (all_payments['employee_name'].isin(likely_employees['Employee_Name'])) &
        (all_payments['day_of_week'].isin(['Saturday', 'Sunday']))
    ]

    if len(weekend_payments) > 0:
        print(f"\n⚠ ANOMALY: Weekend employee payments")
        print(f"  Found {len(weekend_payments)} payments made on weekends")
        weekend_summary = weekend_payments.groupby('employee_name').agg({
            'debit': ['count', 'sum']
        }).reset_index()
        weekend_summary.columns = ['Employee', 'Count', 'Total']

        for idx, row in weekend_summary.iterrows():
            print(f"    {row['Employee']}: {int(row['Count'])} payments, {format_currency(row['Total'])}")

        anomalies.append({
            'type': 'WEEKEND_PAYMENT',
            'count': len(weekend_payments),
            'total_amount': weekend_payments['debit'].sum()
        })

    # Anomaly 3: Irregular payment amounts (high variance)
    for idx, emp in likely_employees.iterrows():
        if emp['Payment_CV'] > 0.5 and emp['Payment_Count'] >= 3:  # High coefficient of variation
            print(f"\n⚠ ANOMALY: Irregular payment amounts")
            print(f"  {emp['Employee_Name']}")
            print(f"    Payments vary from {format_currency(emp['Min_Payment'])} to {format_currency(emp['Max_Payment'])}")
            print(f"    Average: {format_currency(emp['Avg_Payment'])}, Std Dev: {format_currency(emp['Std_Payment'])}")
            print(f"    Coefficient of Variation: {emp['Payment_CV']:.2%}")

            anomalies.append({
                'type': 'IRREGULAR_AMOUNTS',
                'employee': emp['Employee_Name'],
                'cv': emp['Payment_CV']
            })

    # Anomaly 4: Round number payments (potential ghost employees)
    likely_employee_names = likely_employees['Employee_Name'].tolist()
    employee_payments = all_payments[all_payments['employee_name'].isin(likely_employee_names)].copy()

    round_payments = employee_payments[
        (employee_payments['debit'] % 10000 == 0) &
        (employee_payments['debit'] >= 50000)
    ]

    if len(round_payments) > 0:
        print(f"\n⚠ ANOMALY: Suspiciously round payment amounts")
        print(f"  Found {len(round_payments)} payments in exact multiples of ₦10,000")

        round_summary = round_payments.groupby('employee_name').agg({
            'debit': ['count', 'sum', 'mean']
        }).reset_index()
        round_summary.columns = ['Employee', 'Count', 'Total', 'Average']

        for idx, row in round_summary.iterrows():
            print(f"    {row['Employee']}: {int(row['Count'])} round payments, avg {format_currency(row['Average'])}")

        anomalies.append({
            'type': 'ROUND_AMOUNTS',
            'count': len(round_payments),
            'total_amount': round_payments['debit'].sum()
        })

    # Anomaly 5: Duplicate payments on same day
    employee_payments['date_only'] = employee_payments['datetime'].dt.date

    duplicates = employee_payments.groupby(['employee_name', 'date_only']).agg({
        'debit': ['count', 'sum']
    }).reset_index()
    duplicates.columns = ['Employee', 'Date', 'Count', 'Total']
    duplicates = duplicates[duplicates['Count'] > 1]

    if len(duplicates) > 0:
        print(f"\n⚠ ANOMALY: Multiple payments to same employee on same day")
        print(f"  Found {len(duplicates)} instances")

        for idx, row in duplicates.iterrows():
            print(f"    {row['Employee']} on {row['Date']}: {int(row['Count'])} payments totaling {format_currency(row['Total'])}")

        anomalies.append({
            'type': 'DUPLICATE_SAME_DAY',
            'count': len(duplicates)
        })

    # Summary
    print(f"\n" + "="*70)
    print(f"ANOMALY SUMMARY")
    print(f"="*70)
    print(f"Total anomalies detected: {len(anomalies)}")

    if len(anomalies) == 0:
        print("✓ No significant anomalies detected in employee payments")

    return anomalies

def generate_reports(employee_summary, suspected_employees):
    """Generate CSV reports"""
    print("\n" + "="*70)
    print("GENERATING REPORTS")
    print("="*70)

    # Report 1: All suspected employees
    output_file1 = 'statements/SUSPECTED_EMPLOYEES_LIST.csv'
    suspected_employees.to_csv(output_file1, index=False)
    print(f"\n✓ Suspected employees list: {output_file1}")
    print(f"  Total suspected employees: {len(suspected_employees)}")

    # Report 2: High confidence employees only
    high_confidence = suspected_employees[suspected_employees['Confidence_Level'] == 'HIGH']
    output_file2 = 'statements/HIGH_CONFIDENCE_EMPLOYEES.csv'
    high_confidence.to_csv(output_file2, index=False)
    print(f"\n✓ High confidence employees: {output_file2}")
    print(f"  Total high confidence: {len(high_confidence)}")

    # Report 3: All payment recipients (for manual review)
    output_file3 = 'statements/ALL_PAYMENT_RECIPIENTS.csv'
    employee_summary.to_csv(output_file3, index=False)
    print(f"\n✓ All payment recipients: {output_file3}")
    print(f"  Total recipients: {len(employee_summary)}")

def main():
    if len(sys.argv) < 2:
        print("Usage: python analyze_employee_payments.py <path_to_ALL_TRANSACTIONS_categorized.csv>")
        sys.exit(1)

    input_csv = sys.argv[1]

    print("="*70)
    print("ARAFIS EMPLOYEE PAYMENT ANALYSIS")
    print("="*70)
    print(f"\nLoading transaction data from {Path(input_csv).name}...")

    df = pd.read_csv(input_csv)
    print(f"✓ Loaded {len(df):,} transactions")

    # Step 1: Identify employees
    employee_summary, suspected_employees, staff_payments, potential_salary = identify_employees(df)

    # Step 2: Analyze payment patterns
    employee_payments = analyze_payment_patterns(suspected_employees, potential_salary)

    # Step 3: Detect anomalies
    anomalies = detect_anomalies(suspected_employees, potential_salary)

    # Step 4: Generate reports
    generate_reports(employee_summary, suspected_employees)

    print("\n" + "="*70)
    print("ANALYSIS COMPLETE")
    print("="*70)
    print(f"\nKey Findings:")
    print(f"  • Suspected employees: {len(suspected_employees)}")
    print(f"  • High confidence: {len(suspected_employees[suspected_employees['Confidence_Level'] == 'HIGH'])}")
    print(f"  • Total payroll: {format_currency(suspected_employees['Total_Paid'].sum())}")
    print(f"  • Anomalies detected: {len(anomalies)}")
    print(f"\nReview the generated CSV files for detailed employee lists.")

if __name__ == '__main__':
    main()
