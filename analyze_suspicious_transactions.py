#!/usr/bin/env python3
"""
ARAFIS Suspicious Transaction Analyzer
Identifies and categorizes potentially fraudulent transactions

Usage: python analyze_suspicious_transactions.py <path_to_ALL_TRANSACTIONS_categorized.csv>
"""

import pandas as pd
import numpy as np
from datetime import datetime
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

def get_fraud_recommendation(fraud_category):
    """Get investigation recommendation based on fraud category"""
    recommendations = {
        'UNAUTHORIZED_PAYMENT': "Verify employee authorization and investigate system access logs",
        'INVOICE_INFLATION': "Compare against historical supplier prices and verify goods receipt",
        'GHOST_WORKER': "Cross-reference with HR employee database immediately",
        'UNAUTHORIZED_ACCESS': "Review access logs and verify transaction authorization",
        'SUSPICIOUS_UNCLASSIFIED': "Manually categorize and investigate source/recipient",
        'MULTIPLE_INDICATORS': "High-priority investigation - multiple red flags present",
        'DUPLICATE_TRANSACTION': "Verify if duplicate payment or legitimate repeated transaction",
        'VELOCITY_FRAUD': "Check for unauthorized rapid transactions from same account",
        'SINGLE_INDICATOR': "Review transaction details and verify legitimacy"
    }
    return recommendations.get(fraud_category, "Manual review recommended")

def analyze_suspicious_transactions(input_csv):
    """Main analysis function"""
    
    print("="*70)
    print("ARAFIS SUSPICIOUS TRANSACTION ANALYZER")
    print("="*70)
    
    print(f"\nLoading transaction data from {Path(input_csv).name}...")
    df = pd.read_csv(input_csv)
    print(f"✓ Loaded {len(df):,} transactions")
    
    # Initialize suspicious transaction list
    suspicious_transactions = []
    
    print("\nAnalyzing fraud indicators...")
    
    # Convert date to datetime for hour extraction
    df['datetime'] = pd.to_datetime(df['date'])
    df['hour'] = df['datetime'].dt.hour
    df['date_only'] = df['datetime'].dt.date
    
    # 1. Existing flags
    flagged = df[df['flags'].notna() & (df['flags'] != '')]
    print(f"  ✓ Found {len(flagged)} already flagged transactions")
    
    # 2. Round amounts
    df['is_round'] = ((df['debit'] % 10000 == 0) & (df['debit'] >= 50000)) | \
                     ((df['credit'] % 10000 == 0) & (df['credit'] >= 50000))
    round_amount_txns = df[df['is_round']]
    print(f"  ✓ Found {len(round_amount_txns)} round amount transactions")
    
    # 3. Off-hours
    off_hours = df[(df['hour'] < 6) | (df['hour'] >= 23)]
    print(f"  ✓ Found {len(off_hours)} off-hours transactions")
    
    # 4. Large amounts
    large_amounts = df[(df['debit'] > 500000) | (df['credit'] > 500000)]
    print(f"  ✓ Found {len(large_amounts)} large transactions (>₦500K)")
    
    # 5. Duplicates
    duplicates = df[df.duplicated(subset=['date_only', 'debit', 'credit'], keep=False)]
    print(f"  ✓ Found {len(duplicates)} potential duplicate transactions")
    
    # 6. Unclassified high-value
    unclassified = df[df['category'].isin(['OTHER_EXPENSE', 'OTHER_INCOME', 'UNKNOWN']) & 
                     ((df['debit'] > 100000) | (df['credit'] > 100000))]
    print(f"  ✓ Found {len(unclassified)} unclassified high-value transactions")
    
    print("\nCategorizing suspicious transactions...")
    
    # Analyze each transaction
    for idx, row in df.iterrows():
        amount = row['credit'] if row['credit'] > 0 else row['debit']
        direction = "CREDIT" if row['credit'] > 0 else "DEBIT"
        
        fraud_types = []
        risk_score = 0
        
        # Check existing flags
        if pd.notna(row['flags']) and row['flags'] != '':
            if 'ROUND_AMOUNT' in row['flags']:
                fraud_types.append("ROUND_AMOUNT")
                risk_score += 30
            if 'OFF_HOURS' in row['flags']:
                fraud_types.append("OFF_HOURS")
                risk_score += 40
            if 'LARGE_AMOUNT' in row['flags']:
                fraud_types.append("LARGE_AMOUNT")
                risk_score += 20
        
        # Additional round amount check
        if amount >= 100000 and amount % 10000 == 0:
            if "ROUND_AMOUNT" not in fraud_types:
                fraud_types.append("ROUND_AMOUNT")
                risk_score += 30
        
        # Off-hours check
        if row['hour'] < 6 or row['hour'] >= 23:
            if "OFF_HOURS" not in fraud_types:
                fraud_types.append("OFF_HOURS")
                risk_score += 40
        
        # Large amount check
        if amount > 500000:
            if "LARGE_AMOUNT" not in fraud_types:
                fraud_types.append("LARGE_AMOUNT")
                risk_score += 20
        
        # Suspicious staff payment (round amounts)
        if row['category'] == 'STAFF_PAYMENT' and amount % 5000 == 0 and amount >= 50000:
            fraud_types.append("SUSPICIOUS_STAFF_PAYMENT")
            risk_score += 25
        
        # Unclassified high-value
        if row['category'] in ['OTHER_EXPENSE', 'OTHER_INCOME', 'UNKNOWN'] and amount > 100000:
            fraud_types.append("UNCLASSIFIED_TRANSACTION")
            risk_score += 15
        
        # Duplicate check
        if len(duplicates[duplicates.index == idx]) > 0:
            fraud_types.append("POTENTIAL_DUPLICATE")
            risk_score += 35
        
        # Only add if suspicious
        if fraud_types:
            # Extract entity
            entity = extract_entity_name(row['narration'])
            
            # Determine fraud category
            if "OFF_HOURS" in fraud_types and row['category'] == 'STAFF_PAYMENT':
                fraud_category = "UNAUTHORIZED_PAYMENT"
            elif "ROUND_AMOUNT" in fraud_types and row['category'] == 'SUPPLIER_PAYMENT':
                fraud_category = "INVOICE_INFLATION"
            elif "SUSPICIOUS_STAFF_PAYMENT" in fraud_types:
                fraud_category = "GHOST_WORKER"
            elif "POTENTIAL_DUPLICATE" in fraud_types:
                fraud_category = "DUPLICATE_TRANSACTION"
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
                'Entity': entity,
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
    
    print(f"✓ Identified {len(suspicious_transactions)} suspicious transactions")
    
    # Create DataFrame
    suspicious_df = pd.DataFrame(suspicious_transactions)
    
    # Sort by risk score (highest first)
    suspicious_df = suspicious_df.sort_values(['Risk_Score', 'Amount'], ascending=[False, False])
    
    # Generate output filename
    output_dir = Path(input_csv).parent
    output_file = output_dir / 'SUSPICIOUS_TRANSACTIONS_REPORT.csv'
    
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
    
    print(f"\nTop 10 Highest Risk Transactions:")
    top_10 = suspicious_df[['Date', 'Entity', 'Amount', 'Fraud_Category', 'Risk_Score']].head(10)
    for i, row in top_10.iterrows():
        print(f"\n  {i+1}. {row['Date']} | {row['Entity'][:30]:30s} | ₦{row['Amount']:>12,.2f}")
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
    print("INVESTIGATION PRIORITIES")
    print("="*70)
    
    priority_1 = suspicious_df[suspicious_df['Investigation_Priority'] == 1]
    priority_2 = suspicious_df[suspicious_df['Investigation_Priority'] == 2]
    
    print(f"\nPriority 1 (Critical): {len(priority_1)} transactions - ₦{priority_1['Amount'].sum():,.2f}")
    print(f"Priority 2 (High): {len(priority_2)} transactions - ₦{priority_2['Amount'].sum():,.2f}")
    
    print("\n" + "="*70)
    print("REPORT COMPLETE")
    print("="*70)
    print(f"\nFull report available at: {output_file}")
    
    return suspicious_df

def main():
    if len(sys.argv) < 2:
        print("Usage: python analyze_suspicious_transactions.py <path_to_ALL_TRANSACTIONS_categorized.csv>")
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
