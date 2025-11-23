#!/usr/bin/env python3
"""
ARAFIS Suspicious Transaction Analyzer - UPDATED VERSION
With improved duplicate detection (correct priority ordering)

Usage: python analyze_suspicious_transactions_v2.py <path_to_ALL_TRANSACTIONS_categorized.csv>
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import re
import sys
from pathlib import Path

def extract_entity_name(narration):
    """Extract entity name from transaction narration"""
    patterns = [
        r'FROM\s+([A-Z][A-Z\s\-\.]+?)(?=\s+AP_TRSF|\s+MIT|\s*$)',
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
    return "UNKNOWN"

def is_legitimate_paired_transaction(current, next_txn):
    """
    Check if two transactions are legitimate paired transactions
    (e.g., funding + account sweep, payment + internal transfer)
    Returns True if they are a legitimate pair (should NOT be flagged as duplicate)
    """
    
    same_second = (next_txn['datetime'] - current['datetime']).total_seconds() < 2
    same_amount = abs(current['amount'] - next_txn['amount']) < 0.01
    
    if not (same_second and same_amount):
        return False
    
    # Get directions
    current_credit = current['credit'] if pd.notna(current['credit']) else 0
    current_debit = current['debit'] if pd.notna(current['debit']) else 0
    next_credit = next_txn['credit'] if pd.notna(next_txn['credit']) else 0
    next_debit = next_txn['debit'] if pd.notna(next_txn['debit']) else 0
    
    current_direction = "CREDIT" if current_credit > 0 else "DEBIT"
    next_direction = "CREDIT" if next_credit > 0 else "DEBIT"
    
    # If opposite directions (one in, one out), check if legitimate pairing
    if current_direction != next_direction:
        
        # LEGITIMATE PAIRED CATEGORIES
        # Common automated accounting movements
        legitimate_category_pairs = [
            # Funding + Account Sweep (most common)
            ('AUTOMATED_FUNDING', 'INTERNAL_TRANSFER'),
            ('PROCESSOR_SETTLEMENT', 'ACCOUNT_SWEEP_OUT'),
            ('PROCESSOR_SETTLEMENT', 'ACCOUNT_SWEEP_IN'),
            
            # Customer payment + Internal transfer
            ('CUSTOMER_PAYMENT', 'INTERNAL_TRANSFER'),
            ('TRANSFER_IN', 'ACCOUNT_SWEEP_OUT'),
            
            # Any inbound payment + internal transfer sweep
            ('AUTOMATED_FUNDING', 'ACCOUNT_SWEEP_OUT'),
            ('CUSTOMER_PAYMENT', 'ACCOUNT_SWEEP_OUT'),
        ]
        
        current_cat = str(current['category'])
        current_subcat = str(current['subcategory'])
        next_cat = str(next_txn['category'])
        next_subcat = str(next_txn['subcategory'])
        
        # Check if categories match any legitimate pair (in either order)
        for cat1, cat2 in legitimate_category_pairs:
            if (cat1 in current_cat or cat1 in current_subcat) and \
               (cat2 in next_cat or cat2 in next_subcat):
                return True
            if (cat2 in current_cat or cat2 in current_subcat) and \
               (cat1 in next_cat or cat1 in next_subcat):
                return True
        
        # General rule: Any INBOUND (credit) + INTERNAL_TRANSFER (debit) is usually legitimate
        current_inbound = current_direction == 'CREDIT' and 'INTERNAL_TRANSFER' not in current_cat
        next_internal = 'INTERNAL_TRANSFER' in next_cat
        
        next_inbound = next_direction == 'CREDIT' and 'INTERNAL_TRANSFER' not in next_cat
        current_internal = 'INTERNAL_TRANSFER' in current_cat
        
        if (current_inbound and next_internal) or (next_inbound and current_internal):
            return True
    
    return False

def detect_duplicates_improved(df):
    """
    Improved 5-level duplicate detection with correct priority ordering
    EXCLUDES legitimate paired transactions (e.g., funding + sweep)
    Returns dict of duplicate flags by transaction index
    """
    print("\n" + "="*70)
    print("IMPROVED DUPLICATE DETECTION (5 LEVELS)")
    print("="*70)
    
    # Prepare data
    df['datetime'] = pd.to_datetime(df['date'])
    df['date_only'] = df['datetime'].dt.date
    df['entity'] = df['narration'].apply(extract_entity_name)
    df['amount'] = df['credit'].fillna(0) + df['debit'].fillna(0)
    
    duplicate_flags = {}  # Key: transaction index, Value: duplicate info
    
    # LEVEL 1: Sequential back-to-back (Within 5 minutes) - MOST CRITICAL
    # BUT exclude legitimate paired transactions
    print("\nLevel 1: Sequential Back-to-Back (Within 5 Minutes) - CRITICAL")
    print("  (Excluding legitimate paired transactions like funding+sweep)")
    df_sorted = df.sort_values('datetime').reset_index()
    sequential_count = 0
    paired_excluded = 0
    
    for i in range(len(df_sorted) - 1):
        current = df_sorted.iloc[i]
        next_txn = df_sorted.iloc[i + 1]
        
        time_diff_seconds = (next_txn['datetime'] - current['datetime']).total_seconds()
        amount_match = abs(current['amount'] - next_txn['amount']) < 0.01
        
        if time_diff_seconds <= 300 and amount_match and current['amount'] > 10000:
            
            # Check if this is a legitimate paired transaction
            if is_legitimate_paired_transaction(current, next_txn):
                paired_excluded += 1
                continue  # Skip flagging this one
            
            idx = next_txn['index']
            if idx not in duplicate_flags:
                duplicate_flags[idx] = {
                    'type': 'SEQUENTIAL_5MIN',
                    'risk_score': 45,
                    'description': f'Back-to-back transaction within {int(time_diff_seconds/60)} minutes, same amount'
                }
                sequential_count += 1
    
    print(f"  Found: {sequential_count} suspicious transactions")
    print(f"  Excluded: {paired_excluded} legitimate paired transactions")
    print(f"  Risk Score: +45 points (CRITICAL)")
    
    # LEVEL 2: Within 2 hours - CRITICAL
    print("\nLevel 2: Near Duplicates (Within 2 Hours) - CRITICAL")
    within_2hr_count = 0
    
    for entity in df['entity'].unique():
        if entity == "UNKNOWN":
            continue
            
        entity_txns = df[df['entity'] == entity].sort_values('datetime')
        
        if len(entity_txns) > 1:
            for i in range(len(entity_txns) - 1):
                current = entity_txns.iloc[i]
                next_txn = entity_txns.iloc[i + 1]
                
                time_diff_hours = (next_txn['datetime'] - current['datetime']).total_seconds() / 3600
                amount_match = abs(current['amount'] - next_txn['amount']) < 0.01
                
                # Only flag if within 2 hours but MORE than 5 minutes (to avoid double-counting Level 1)
                if 0.083 < time_diff_hours <= 2 and amount_match:  # 0.083 hours = 5 minutes
                    idx = next_txn.name
                    if idx not in duplicate_flags:
                        duplicate_flags[idx] = {
                            'type': 'DUPLICATE_2HR',
                            'risk_score': 40,
                            'description': f'Same entity, same amount within {time_diff_hours:.1f} hours'
                        }
                        within_2hr_count += 1
    
    print(f"  Found: {within_2hr_count} transactions")
    print(f"  Risk Score: +40 points (CRITICAL)")
    
    # LEVEL 3: Exact same-day duplicates (more than 2 hours apart) - HIGH
    print("\nLevel 3: Same-Day Duplicates (>2 Hours Apart) - HIGH")
    same_day_count = 0
    
    for entity in df['entity'].unique():
        if entity == "UNKNOWN":
            continue
            
        entity_txns = df[df['entity'] == entity].sort_values('datetime')
        
        if len(entity_txns) > 1:
            for i in range(len(entity_txns) - 1):
                current = entity_txns.iloc[i]
                for j in range(i + 1, len(entity_txns)):
                    next_txn = entity_txns.iloc[j]
                    
                    same_day = current['date_only'] == next_txn['date_only']
                    time_diff_hours = (next_txn['datetime'] - current['datetime']).total_seconds() / 3600
                    amount_match = abs(current['amount'] - next_txn['amount']) < 0.01
                    
                    # Only flag if same day but MORE than 2 hours apart
                    if same_day and time_diff_hours > 2 and amount_match:
                        idx = next_txn.name
                        if idx not in duplicate_flags:
                            duplicate_flags[idx] = {
                                'type': 'SAME_DAY_DUPLICATE',
                                'risk_score': 35,
                                'description': f'Same entity, same amount, same day ({time_diff_hours:.1f} hours apart)'
                            }
                            same_day_count += 1
    
    print(f"  Found: {same_day_count} transactions")
    print(f"  Risk Score: +35 points (HIGH)")
    
    # LEVEL 4: Within 7 days - MEDIUM-HIGH
    print("\nLevel 4: Repeated Payments (Within 7 Days) - MEDIUM-HIGH")
    within_7day_count = 0
    
    for entity in df['entity'].unique():
        if entity == "UNKNOWN":
            continue
            
        entity_txns = df[df['entity'] == entity].sort_values('datetime')
        
        if len(entity_txns) > 1:
            for i in range(len(entity_txns) - 1):
                current = entity_txns.iloc[i]
                next_txn = entity_txns.iloc[i + 1]
                
                days_diff = (next_txn['datetime'] - current['datetime']).days
                amount_match = abs(current['amount'] - next_txn['amount']) < 0.01
                
                # Within 7 days but more than 1 day apart, and high value
                if 1 < days_diff <= 7 and amount_match and current['amount'] > 50000:
                    idx = next_txn.name
                    if idx not in duplicate_flags:
                        duplicate_flags[idx] = {
                            'type': 'REPEATED_7DAY',
                            'risk_score': 25,
                            'description': f'Same entity, same amount within {days_diff} days (>₦50K)'
                        }
                        within_7day_count += 1
    
    print(f"  Found: {within_7day_count} transactions")
    print(f"  Risk Score: +25 points (MEDIUM-HIGH)")
    
    # LEVEL 5: Round amount pattern - MEDIUM
    print("\nLevel 5: Round Amount Duplicates - MEDIUM")
    round_pattern_count = 0
    
    # Find transactions with round amounts
    round_txns = df[(df['amount'] % 10000 == 0) & (df['amount'] >= 100000)]
    
    # Group by amount and category to find duplicates
    for (amount, category), group in round_txns.groupby(['amount', 'category']):
        if len(group) > 1:
            # Flag all except the first one
            for idx in group.index[1:]:
                if idx not in duplicate_flags:
                    duplicate_flags[idx] = {
                        'type': 'ROUND_AMOUNT_PATTERN',
                        'risk_score': 20,
                        'description': f'Multiple {category} transactions of exact amount ₦{amount:,.0f}'
                    }
                    round_pattern_count += 1
    
    print(f"  Found: {round_pattern_count} transactions")
    print(f"  Risk Score: +20 points (MEDIUM)")
    
    print("\n" + "="*70)
    print(f"TOTAL DUPLICATE FLAGS: {len(duplicate_flags)}")
    print("="*70)
    
    return duplicate_flags

def get_fraud_recommendation(fraud_category):
    """Get investigation recommendation based on fraud category"""
    recommendations = {
        'UNAUTHORIZED_PAYMENT': "Verify employee authorization and investigate system access logs",
        'INVOICE_INFLATION': "Compare against historical supplier prices and verify goods receipt",
        'GHOST_WORKER': "Cross-reference with HR employee database immediately",
        'UNAUTHORIZED_ACCESS': "Review access logs and verify transaction authorization",
        'SUSPICIOUS_UNCLASSIFIED': "Manually categorize and investigate source/recipient",
        'MULTIPLE_INDICATORS': "High-priority investigation - multiple red flags present",
        'DUPLICATE_TRANSACTION': "Verify if duplicate payment or legitimate repeated transaction - CHECK IMMEDIATELY",
        'VELOCITY_FRAUD': "Check for unauthorized rapid transactions from same account",
        'SEQUENTIAL_DUPLICATE': "URGENT - Back-to-back duplicate suggests active fraud or system error",
        'SINGLE_INDICATOR': "Review transaction details and verify legitimacy"
    }
    return recommendations.get(fraud_category, "Manual review recommended")

def analyze_suspicious_transactions(input_csv):
    """Main analysis function with improved duplicate detection"""
    
    print("=" * 70)
    print("ARAFIS SUSPICIOUS TRANSACTION ANALYZER V2")
    print("With Improved 5-Level Duplicate Detection")
    print("=" * 70)
    
    print(f"\nLoading transaction data from {Path(input_csv).name}...")
    df = pd.read_csv(input_csv)
    print(f"✓ Loaded {len(df):,} transactions")
    
    # Run improved duplicate detection
    duplicate_flags = detect_duplicates_improved(df)
    
    # Initialize suspicious transaction list
    suspicious_transactions = []
    
    print("\n" + "="*70)
    print("ANALYZING ALL FRAUD INDICATORS")
    print("="*70)
    
    # Convert date to datetime for hour extraction
    df['datetime'] = pd.to_datetime(df['date'])
    df['hour'] = df['datetime'].dt.hour
    df['date_only'] = df['datetime'].dt.date
    
    # Extract entity if not already done
    if 'entity' not in df.columns:
        df['entity'] = df['narration'].apply(extract_entity_name)
    
    if 'amount' not in df.columns:
        df['amount'] = df['credit'].fillna(0) + df['debit'].fillna(0)
    
    # Existing flags analysis
    flagged = df[df['flags'].notna() & (df['flags'] != '')]
    print(f"\n  ✓ Pre-flagged transactions: {len(flagged)}")
    
    # Off-hours (only outbound/DEBIT transactions)
    off_hours = df[((df['hour'] < 6) | (df['hour'] >= 23)) & (df['debit'] > 0)]
    print(f"  ✓ Off-hours OUTBOUND transactions: {len(off_hours)}")
    
    # Large amounts
    large_amounts = df[df['amount'] > 500000]
    print(f"  ✓ Large transactions (>₦500K): {len(large_amounts)}")
    
    # Round amounts
    round_amounts = df[(df['amount'] % 10000 == 0) & (df['amount'] >= 50000)]
    print(f"  ✓ Round amount transactions: {len(round_amounts)}")
    
    print("\n" + "="*70)
    print("CATEGORIZING SUSPICIOUS TRANSACTIONS")
    print("="*70)
    
    # Analyze each transaction
    for idx, row in df.iterrows():
        amount = row['amount']
        direction = "CREDIT" if row['credit'] > 0 else "DEBIT"
        
        fraud_types = []
        risk_score = 0
        
        # Check for duplicate flags FIRST (highest priority)
        if idx in duplicate_flags:
            dup_info = duplicate_flags[idx]
            fraud_types.append(dup_info['type'])
            risk_score += dup_info['risk_score']
        
        # Check existing flags
        if pd.notna(row['flags']) and row['flags'] != '':
            if 'ROUND_AMOUNT' in row['flags']:
                if 'ROUND_AMOUNT' not in str(fraud_types):
                    fraud_types.append("ROUND_AMOUNT")
                    risk_score += 30
            # Only flag OFF_HOURS for outbound (DEBIT) transactions
            if 'OFF_HOURS' in row['flags'] and direction == 'DEBIT':
                fraud_types.append("OFF_HOURS")
                risk_score += 40
            if 'LARGE_AMOUNT' in row['flags']:
                fraud_types.append("LARGE_AMOUNT")
                risk_score += 20

        # Additional checks
        if amount >= 100000 and amount % 10000 == 0:
            if "ROUND_AMOUNT" not in str(fraud_types):
                fraud_types.append("ROUND_AMOUNT")
                risk_score += 30

        # Only flag OFF_HOURS for outbound (DEBIT) transactions
        if (row['hour'] < 6 or row['hour'] >= 23) and direction == 'DEBIT':
            if "OFF_HOURS" not in str(fraud_types):
                fraud_types.append("OFF_HOURS")
                risk_score += 40
        
        if amount > 500000:
            if "LARGE_AMOUNT" not in str(fraud_types):
                fraud_types.append("LARGE_AMOUNT")
                risk_score += 20
        
        # Suspicious staff payment
        if row['category'] == 'STAFF_PAYMENT' and amount % 5000 == 0 and amount >= 50000:
            fraud_types.append("SUSPICIOUS_STAFF_PAYMENT")
            risk_score += 25
        
        # Unclassified high-value
        if row['category'] in ['OTHER_EXPENSE', 'OTHER_INCOME', 'UNKNOWN'] and amount > 100000:
            fraud_types.append("UNCLASSIFIED_TRANSACTION")
            risk_score += 15
        
        # Only add if suspicious
        if fraud_types:
            # Determine fraud category based on highest priority indicator
            if any('SEQUENTIAL' in ft for ft in fraud_types):
                fraud_category = "SEQUENTIAL_DUPLICATE"
            elif any('2HR' in ft for ft in fraud_types):
                fraud_category = "DUPLICATE_TRANSACTION"
            elif any('SAME_DAY' in ft for ft in fraud_types):
                fraud_category = "DUPLICATE_TRANSACTION"
            elif any('7DAY' in ft or 'PATTERN' in ft for ft in fraud_types):
                fraud_category = "DUPLICATE_TRANSACTION"
            elif "OFF_HOURS" in fraud_types and row['category'] == 'STAFF_PAYMENT':
                fraud_category = "UNAUTHORIZED_PAYMENT"
            elif "ROUND_AMOUNT" in fraud_types and row['category'] == 'SUPPLIER_PAYMENT':
                fraud_category = "INVOICE_INFLATION"
            elif "SUSPICIOUS_STAFF_PAYMENT" in fraud_types:
                fraud_category = "GHOST_WORKER"
            elif "OFF_HOURS" in fraud_types:
                fraud_category = "UNAUTHORIZED_ACCESS"
            elif "UNCLASSIFIED_TRANSACTION" in fraud_types:
                fraud_category = "SUSPICIOUS_UNCLASSIFIED"
            elif len(fraud_types) >= 2:
                fraud_category = "MULTIPLE_INDICATORS"
            else:
                fraud_category = "SINGLE_INDICATOR"
            
            # Determine risk level
            if risk_score >= 70:
                risk_level = "CRITICAL"
            elif risk_score >= 50:
                risk_level = "HIGH"
            elif risk_score >= 30:
                risk_level = "MEDIUM"
            else:
                risk_level = "LOW"
            
            suspicious_transactions.append({
                'Transaction_ID': idx,
                'Date': row['date'],
                'Time': row['datetime'].strftime('%H:%M:%S'),
                'Day_of_Week': row['datetime'].strftime('%A'),
                'Category': row['category'],
                'Subcategory': row['subcategory'],
                'Direction': direction,
                'Amount': amount,
                'Entity': row['entity'],
                'Party_Role': row['party_role'],
                'Fraud_Category': fraud_category,
                'Fraud_Indicators': '|'.join(fraud_types),
                'Risk_Score': risk_score,
                'Risk_Level': risk_level,
                'Narration': row['narration'],
                'Reference': row['reference'],
                'Standardized_Description': row['standardized_description'],
                'Original_Flags': row['flags'] if pd.notna(row['flags']) else '',
                'Investigation_Priority': 1 if risk_level == "CRITICAL" else 
                                        2 if risk_level == "HIGH" else 
                                        3 if risk_level == "MEDIUM" else 4,
                'Recommended_Action': get_fraud_recommendation(fraud_category)
            })
    
    print(f"\n✓ Identified {len(suspicious_transactions)} suspicious transactions")
    
    # Create DataFrame
    suspicious_df = pd.DataFrame(suspicious_transactions)
    
    # Sort by risk score (highest first)
    suspicious_df = suspicious_df.sort_values(['Risk_Score', 'Amount'], ascending=[False, False])
    
    # Generate output filename
    output_dir = Path(input_csv).parent
    output_file = output_dir / 'SUSPICIOUS_TRANSACTIONS_REPORT_V3.csv'
    
    # Save to CSV
    suspicious_df.to_csv(output_file, index=False)
    print(f"\n✓ Report saved to: {output_file}")
    
    # Generate summary statistics
    print("\n" + "="*70)
    print("SUSPICIOUS TRANSACTION SUMMARY")
    print("="*70)
    
    print(f"\nRisk Level Distribution:")
    print(suspicious_df['Risk_Level'].value_counts().to_string())
    
    print(f"\nFraud Category Distribution:")
    print(suspicious_df['Fraud_Category'].value_counts().to_string())
    
    print(f"\nDuplicate Detection Breakdown:")
    dup_types = suspicious_df[suspicious_df['Fraud_Indicators'].str.contains('DUPLICATE|SEQUENTIAL|PATTERN', na=False)]
    if len(dup_types) > 0:
        print(f"  Total duplicate-related flags: {len(dup_types)}")
        print(f"  Total amount in duplicates: ₦{dup_types['Amount'].sum():,.2f}")
        
        # Break down by duplicate type
        for dup_type in ['SEQUENTIAL_5MIN', 'DUPLICATE_2HR', 'SAME_DAY_DUPLICATE', 'REPEATED_7DAY', 'ROUND_AMOUNT_PATTERN']:
            count = suspicious_df['Fraud_Indicators'].str.contains(dup_type, na=False).sum()
            if count > 0:
                print(f"  - {dup_type}: {count} transactions")
    
    print(f"\nTop 10 Highest Risk Transactions:")
    top_10 = suspicious_df[['Date', 'Entity', 'Amount', 'Fraud_Category', 'Risk_Score']].head(10)
    for i, (idx, row) in enumerate(top_10.iterrows(), 1):
        print(f"\n  {i}. {row['Date']} | {row['Entity'][:30]:30s} | ₦{row['Amount']:>12,.2f}")
        print(f"     Category: {row['Fraud_Category']} | Risk Score: {row['Risk_Score']}")
    
    print(f"\n" + "="*70)
    print("FINANCIAL RISK ANALYSIS")
    print("="*70)
    
    critical_high = suspicious_df[suspicious_df['Risk_Level'].isin(['HIGH', 'CRITICAL'])]
    print(f"\nCritical/High Risk Transactions: {len(critical_high)}")
    print(f"Total Amount at Risk: ₦{critical_high['Amount'].sum():,.2f}")
    
    print(f"\nAll Suspicious Transactions: {len(suspicious_df)}")
    print(f"Total Amount Flagged: ₦{suspicious_df['Amount'].sum():,.2f}")
    
    percentage = (len(suspicious_df) / len(df)) * 100
    print(f"Percentage of Total Transactions: {percentage:.1f}%")
    
    print("\n" + "="*70)
    print("REPORT COMPLETE")
    print("="*70)
    print(f"\nFull report available at: {output_file}")
    
    return suspicious_df

def main():
    if len(sys.argv) < 2:
        print("Usage: python analyze_suspicious_transactions_v2.py <path_to_ALL_TRANSACTIONS_categorized.csv>")
        sys.exit(1)
    
    input_csv = sys.argv[1]
    
    if not Path(input_csv).exists():
        print(f"Error: File not found: {input_csv}")
        sys.exit(1)
    
    try:
        analyze_suspicious_transactions(input_csv)
    except Exception as e:
        print(f"\nError during analysis: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()
