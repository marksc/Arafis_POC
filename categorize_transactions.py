#!/usr/bin/env python3
"""
Moniepoint Transaction Categorizer
Usage: python categorize_transactions.py <raw_csv_file>
"""

import pandas as pd
import re
from datetime import datetime
import sys
from pathlib import Path

def categorize_transaction(row):
    """Categorize transaction based on narration, reference, and amount"""
    narration = str(row['narration']).upper()
    reference = str(row['reference']).upper()
    debit = float(row['debit'])
    credit = float(row['credit'])
    
    direction = "INBOUND" if credit > 0 else "OUTBOUND" if debit > 0 else "UNKNOWN"
    
    # 1. Customer payments (incoming)
    if 'TRANSFER FROM' in narration and credit > 0:
        return 'CUSTOMER_PAYMENT', 'TRANSFER_IN', direction, 'CUSTOMER'
    
    # 2. Automated funding
    if 'FND|' in narration and credit > 0:
        return 'AUTOMATED_FUNDING', 'PROCESSOR_SETTLEMENT', direction, 'PAYMENT_PROCESSOR'
    
    # 3. Mobile transfers from customers
    if ('MOB:' in narration or 'MOB/' in narration or 'MOBILE TRF' in narration) and credit > 0:
        return 'CUSTOMER_PAYMENT', 'MOBILE_TRANSFER', direction, 'CUSTOMER'
    
    # 4. App transfers from customers
    if 'APP TO MONIEPOINT' in narration and credit > 0:
        return 'CUSTOMER_PAYMENT', 'APP_TRANSFER', direction, 'CUSTOMER'
    
    # 5. NIP transfers
    if 'NIP TRANSFER TO 18 HOURS' in narration and credit > 0:
        return 'CUSTOMER_PAYMENT', 'NIP_TRANSFER', direction, 'CUSTOMER'
    
    # 6. ONB transfers
    if 'ONB TRF FROM' in narration and credit > 0:
        return 'CUSTOMER_PAYMENT', 'ONB_TRANSFER', direction, 'CUSTOMER'
    
    # 7. Purchases/POS credits
    if 'PURCHASE FOR' in narration and credit > 0:
        return 'REFUND', 'POS_REFUND', direction, 'MERCHANT'
    
    # 8. Payments to individuals (staff/suppliers)
    if any(name in narration for name in ['OLADAPO', 'SOPHIA', 'OLUWASEUN', 'SAMUEL', 'KALU', 
                                            'ANGELA', 'NJOKU', 'TERSEER', 'LAWAL', 'UMAR',
                                            'MFONISO', 'DANLADI', 'SYLVESTER', 'FAYOSE',
                                            'KENNETH', 'OBINNA', 'FAVOUR', 'CHINWE',
                                            'CHIGOZIE', 'ABISOYE']) and debit > 0:
        if debit < 500000:
            return 'STAFF_PAYMENT', 'SALARY_WAGES', direction, 'EMPLOYEE'
        else:
            return 'SUPPLIER_PAYMENT', 'LARGE_PAYMENT', direction, 'CONTRACTOR'
    
    # 9. Payments to businesses
    if any(biz in narration for biz in ['MAZM SEAFOOD', 'GRACETV', 'MOBIZ ELITE', 
                                          'JUSTFOOD', 'BATOS INVESTMENT']) and debit > 0:
        return 'SUPPLIER_PAYMENT', 'VENDOR_PAYMENT', direction, 'SUPPLIER'
    
    # 10. POS transfers
    if 'POS TRANSFER' in narration and debit > 0:
        return 'CUSTOMER_COLLECTION', 'POS_TRANSFER_OUT', direction, 'CUSTOMER'
    
    # 11. Business account self-transfers
    if '18 HOURS' in narration:
        if debit > 0:
            return 'INTERNAL_TRANSFER', 'ACCOUNT_SWEEP_OUT', direction, 'SELF'
        else:
            return 'INTERNAL_TRANSFER', 'ACCOUNT_FUNDING', direction, 'SELF'
    
    # 12. E-cash/transcash transfers
    if 'E TRANSCASH' in narration and debit > 0:
        return 'CASH_WITHDRAWAL', 'E_TRANSCASH', direction, 'ATM_SERVICE'
    
    # 13. MIT/CRP transfers
    if 'MIT|CRP' in reference and credit > 0:
        return 'LARGE_DEPOSIT', 'INTERBANK_TRANSFER', direction, 'BANK_TRANSFER'
    
    # 14. Purchase transactions
    if 'PURCHASE FOR' in narration and debit == 0 and credit > 0:
        return 'CARD_SETTLEMENT', 'MERCHANT_CREDIT', direction, 'CARD_PROCESSOR'
    
    # Default
    if credit > 0:
        return 'OTHER_INCOME', 'UNCLASSIFIED_CREDIT', direction, 'UNKNOWN'
    elif debit > 0:
        return 'OTHER_EXPENSE', 'UNCLASSIFIED_DEBIT', direction, 'UNKNOWN'
    else:
        return 'UNKNOWN', 'ZERO_AMOUNT', direction, 'UNKNOWN'

def standardize_narrative(row):
    """Create standardized, human-readable description"""
    category = row['category']
    subcategory = row['subcategory']
    party_role = row['party_role']
    amount = row['credit'] if row['credit'] > 0 else row['debit']
    
    narration = str(row['narration'])
    
    # Extract party name
    party_name = None
    match = re.search(r'Transfer from\s+([A-Z][A-Za-z\s\-\.]+?)(?:\s+AP_TRSF|\s*$)', narration, re.IGNORECASE)
    if match:
        party_name = match.group(1).strip()
    
    if not party_name:
        match = re.search(r'FROM\s+([A-Z][A-Za-z\s\-\.]+?)(?:\s*-|\s*$)', narration, re.IGNORECASE)
        if match:
            party_name = match.group(1).strip()
    
    if not party_name:
        match = re.search(r'^([A-Z][A-Za-z\s\-\.]+?)\|', narration)
        if match:
            party_name = match.group(1).strip()
    
    if not party_name:
        match = re.search(r'\b([A-Z][A-Z\s&]{10,}?)\b', narration)
        if match:
            party_name = match.group(1).strip()
    
    # Build standardized narrative
    if category == 'CUSTOMER_PAYMENT':
        if party_name:
            return f"Payment received from customer: {party_name}"
        else:
            return f"Payment received from customer via {subcategory.replace('_', ' ').lower()}"
    
    elif category == 'AUTOMATED_FUNDING':
        return "Automated settlement from payment processor"
    
    elif category == 'STAFF_PAYMENT':
        if party_name:
            return f"Payment to staff/employee: {party_name}"
        else:
            return "Payment to staff/employee"
    
    elif category == 'SUPPLIER_PAYMENT':
        if party_name:
            return f"Payment to supplier/vendor: {party_name}"
        else:
            return "Payment to supplier/vendor"
    
    elif category == 'CUSTOMER_COLLECTION':
        return "POS payment collection from customer"
    
    elif category == 'INTERNAL_TRANSFER':
        if row['debit'] > 0:
            return "Transfer out to business account"
        else:
            return "Transfer in from business account"
    
    elif category == 'REFUND':
        return "Refund or reversal received"
    
    elif category == 'CASH_WITHDRAWAL':
        return "Cash withdrawal or e-cash transfer"
    
    elif category == 'LARGE_DEPOSIT':
        if party_name:
            return f"Large deposit from: {party_name}"
        else:
            return "Large deposit received"
    
    elif category == 'CARD_SETTLEMENT':
        return "Card transaction settlement"
    
    else:
        return row['narration']

def add_business_context_flags(row):
    """Add flags for suspicious patterns"""
    amount = row['credit'] if row['credit'] > 0 else row['debit']
    flags = []

    # Large round numbers
    if amount >= 100000 and amount % 10000 == 0:
        flags.append('ROUND_AMOUNT')

    # Off-hours transactions (ONLY for outgoing payments, not incoming customer payments)
    try:
        dt = datetime.strptime(row['date'], '%Y-%m-%dT%H:%M:%S')
        hour = dt.hour
        # Only flag if it's an outbound transaction (debit > 0)
        if (hour < 6 or hour >= 23) and row['debit'] > 0:
            flags.append('OFF_HOURS')
    except:
        pass

    # Very large transactions
    if amount > 1000000:
        flags.append('LARGE_AMOUNT')

    return '|'.join(flags) if flags else ''

def main():
    if len(sys.argv) < 2:
        print("Usage: python categorize_transactions.py <raw_csv_file>")
        sys.exit(1)
    
    input_csv = Path(sys.argv[1])
    
    if not input_csv.exists():
        print(f"Error: File not found: {input_csv}")
        sys.exit(1)
    
    print("=" * 70)
    print("MONIEPOINT TRANSACTION CATEGORIZATION")
    print("=" * 70)
    
    print(f"\n1. Loading raw transactions from {input_csv.name}...")
    df = pd.read_csv(input_csv)
    print(f"   Loaded {len(df)} transactions")
    
    print("\n2. Categorizing transactions...")
    df[['category', 'subcategory', 'direction', 'party_role']] = df.apply(
        lambda row: pd.Series(categorize_transaction(row)), axis=1
    )
    
    print("\n3. Creating standardized descriptions...")
    df['standardized_description'] = df.apply(standardize_narrative, axis=1)
    
    print("\n4. Adding business intelligence flags...")
    df['flags'] = df.apply(add_business_context_flags, axis=1)
    
    # Reorder columns
    columns_order = [
        'date', 'category', 'subcategory', 'direction', 'party_role',
        'standardized_description', 'narration', 'reference',
        'debit', 'credit', 'balance', 'flags'
    ]
    
    df = df[columns_order]
    
    # Save categorized data
    output_csv = input_csv.parent / f"{input_csv.stem.replace('_raw', '')}_categorized.csv"
    print(f"\n5. Saving categorized transactions to {output_csv.name}...")
    df.to_csv(output_csv, index=False)
    print(f"   ✓ Saved to {output_csv}")
    
    # Generate summary statistics
    print("\n6. Generating category statistics...")
    
    category_stats = df.groupby('category').agg({
        'debit': 'sum',
        'credit': 'sum',
        'date': 'count'
    }).round(2)
    category_stats.columns = ['Total_Debits', 'Total_Credits', 'Count']
    category_stats = category_stats.sort_values('Count', ascending=False)
    
    print("\n" + "=" * 70)
    print("TRANSACTION CATEGORY SUMMARY")
    print("=" * 70)
    print(category_stats.to_string())
    
    # Save summary
    summary_csv = input_csv.parent / f"{input_csv.stem.replace('_raw', '')}_category_summary.csv"
    category_stats.to_csv(summary_csv)
    print(f"\n✓ Saved category summary to {summary_csv.name}")
    
    # Show flagged transactions
    flagged = df[df['flags'].notna() & (df['flags'] != '')]
    if len(flagged) > 0:
        print("\n" + "=" * 70)
        print("FRAUD FLAGS DETECTED")
        print("=" * 70)
        print(f"\n⚠️  {len(flagged)} transactions flagged for review:")
        flag_counts = flagged['flags'].value_counts()
        for flag, count in flag_counts.items():
            print(f"  • {flag}: {count}")
    
    print("\n" + "=" * 70)
    print("COMPLETE!")
    print("=" * 70)
    
    return df

if __name__ == "__main__":
    df = main()
