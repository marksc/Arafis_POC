#!/usr/bin/env python3
"""
Moniepoint Transaction Categorizer
Adds standardized transaction types and direction to bank statement data
"""

import pandas as pd
import re
from datetime import datetime

# Transaction categorization rules
def categorize_transaction(row):
    """
    Categorize transaction based on narration, reference, and amount
    Returns: (category, subcategory, direction, party_role)
    """
    narration = str(row['narration']).upper()
    reference = str(row['reference']).upper()
    debit = float(row['debit'])
    credit = float(row['credit'])
    
    # Determine direction
    if credit > 0:
        direction = "INBOUND"
    elif debit > 0:
        direction = "OUTBOUND"
    else:
        direction = "UNKNOWN"
    
    # Categorize based on patterns
    
    # 1. Customer payments (incoming)
    if 'TRANSFER FROM' in narration and credit > 0:
        return 'CUSTOMER_PAYMENT', 'TRANSFER_IN', direction, 'CUSTOMER'
    
    # 2. Automated funding (incoming - from payment processor)
    if 'FND|' in narration and credit > 0:
        return 'AUTOMATED_FUNDING', 'PROCESSOR_SETTLEMENT', direction, 'PAYMENT_PROCESSOR'
    
    # 3. Mobile transfers from customers
    if ('MOB:' in narration or 'MOB/' in narration or 'MOBILE TRF' in narration) and credit > 0:
        return 'CUSTOMER_PAYMENT', 'MOBILE_TRANSFER', direction, 'CUSTOMER'
    
    # 4. App transfers from customers  
    if 'APP TO MONIEPOINT' in narration and credit > 0:
        return 'CUSTOMER_PAYMENT', 'APP_TRANSFER', direction, 'CUSTOMER'
    
    # 5. NIP transfers (incoming)
    if 'NIP TRANSFER TO 18 HOURS' in narration and credit > 0:
        return 'CUSTOMER_PAYMENT', 'NIP_TRANSFER', direction, 'CUSTOMER'
    
    # 6. ONB transfers (incoming)
    if 'ONB TRF FROM' in narration and credit > 0:
        return 'CUSTOMER_PAYMENT', 'ONB_TRANSFER', direction, 'CUSTOMER'
    
    # 7. Purchases/POS credits (cash back or refunds)
    if 'PURCHASE FOR' in narration and credit > 0:
        return 'REFUND', 'POS_REFUND', direction, 'MERCHANT'
    
    # 8. Payments to individuals (staff/suppliers)
    if any(name in narration for name in ['OLADAPO', 'SOPHIA', 'OLUWASEUN', 'SAMUEL', 'KALU', 
                                            'ANGELA', 'NJOKU', 'TERSEER', 'LAWAL', 'UMAR',
                                            'MFONISO', 'DANLADI', 'SYLVESTER', 'FAYOSE',
                                            'KENNETH', 'OBINNA', 'FAVOUR', 'CHINWE',
                                            'CHIGOZIE', 'ABISOYE']) and debit > 0:
        # Determine if staff payment or supplier payment based on amount and frequency
        if debit < 500000:  # Smaller amounts likely expenses/wages
            return 'STAFF_PAYMENT', 'SALARY_WAGES', direction, 'EMPLOYEE'
        else:
            return 'SUPPLIER_PAYMENT', 'LARGE_PAYMENT', direction, 'CONTRACTOR'
    
    # 9. Payments to businesses (suppliers/vendors)
    if any(biz in narration for biz in ['MAZM SEAFOOD', 'GRACETV', 'MOBIZ ELITE', 
                                          'JUSTFOOD', 'BATOS INVESTMENT']) and debit > 0:
        return 'SUPPLIER_PAYMENT', 'VENDOR_PAYMENT', direction, 'SUPPLIER'
    
    # 10. POS transfers (customer payment collection)
    if 'POS TRANSFER' in narration and debit > 0:
        return 'CUSTOMER_COLLECTION', 'POS_TRANSFER_OUT', direction, 'CUSTOMER'
    
    # 11. Business account self-transfers (18 HOURS)
    if '18 HOURS' in narration:
        if debit > 0:
            return 'INTERNAL_TRANSFER', 'ACCOUNT_SWEEP_OUT', direction, 'SELF'
        else:
            return 'INTERNAL_TRANSFER', 'ACCOUNT_FUNDING', direction, 'SELF'
    
    # 12. E-cash/transcash transfers
    if 'E TRANSCASH' in narration and debit > 0:
        return 'CASH_WITHDRAWAL', 'E_TRANSCASH', direction, 'ATM_SERVICE'
    
    # 13. MIT/CRP transfers (large deposits)
    if 'MIT|CRP' in reference and credit > 0:
        return 'LARGE_DEPOSIT', 'INTERBANK_TRANSFER', direction, 'BANK_TRANSFER'
    
    # 14. Purchase transactions (card payments to suppliers)
    if 'PURCHASE FOR' in narration and debit == 0 and credit > 0:
        return 'CARD_SETTLEMENT', 'MERCHANT_CREDIT', direction, 'CARD_PROCESSOR'
    
    # Default categories
    if credit > 0:
        return 'OTHER_INCOME', 'UNCLASSIFIED_CREDIT', direction, 'UNKNOWN'
    elif debit > 0:
        return 'OTHER_EXPENSE', 'UNCLASSIFIED_DEBIT', direction, 'UNKNOWN'
    else:
        return 'UNKNOWN', 'ZERO_AMOUNT', direction, 'UNKNOWN'

def standardize_narrative(row):
    """
    Create a standardized, human-readable description
    """
    category = row['category']
    subcategory = row['subcategory']
    party_role = row['party_role']
    amount = row['credit'] if row['credit'] > 0 else row['debit']
    
    # Extract party name if available
    narration = str(row['narration'])
    
    # Try to extract person/business name
    party_name = None
    
    # Pattern 1: "Transfer from NAME"
    match = re.search(r'Transfer from\s+([A-Z][A-Za-z\s\-\.]+?)(?:\s+AP_TRSF|\s*$)', narration, re.IGNORECASE)
    if match:
        party_name = match.group(1).strip()
    
    # Pattern 2: "FROM NAME"
    if not party_name:
        match = re.search(r'FROM\s+([A-Z][A-Za-z\s\-\.]+?)(?:\s*-|\s*$)', narration, re.IGNORECASE)
        if match:
            party_name = match.group(1).strip()
    
    # Pattern 3: Name at start followed by pipe
    if not party_name:
        match = re.search(r'^([A-Z][A-Za-z\s\-\.]+?)\|', narration)
        if match:
            party_name = match.group(1).strip()
    
    # Pattern 4: Business names (all caps with spaces)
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
        return row['narration']  # Keep original if we can't categorize

def add_business_context_flags(row):
    """
    Add flags to indicate likely business context
    """
    amount = row['credit'] if row['credit'] > 0 else row['debit']
    
    # Flag potentially suspicious patterns
    flags = []
    
    # Large round numbers
    if amount >= 100000 and amount % 10000 == 0:
        flags.append('ROUND_AMOUNT')
    
    # Off-hours transactions (before 6 AM or after 11 PM)
    try:
        dt = datetime.strptime(row['date'], '%Y-%m-%dT%H:%M:%S')
        hour = dt.hour
        if hour < 6 or hour >= 23:
            flags.append('OFF_HOURS')
    except:
        pass
    
    # Very large transactions
    if amount > 1000000:
        flags.append('LARGE_AMOUNT')
    
    # Same day multiple transactions to same party
    # (This would require grouping analysis - placeholder for now)
    
    return '|'.join(flags) if flags else ''

def main():
    print("=" * 70)
    print("MONIEPOINT TRANSACTION CATEGORIZATION")
    print("=" * 70)
    
    # Load raw transactions
    print("\n1. Loading raw transactions...")
    df = pd.read_csv('/mnt/user-data/outputs/moniepoint_transactions_raw.csv')
    print(f"   Loaded {len(df)} transactions")
    
    # Apply categorization
    print("\n2. Categorizing transactions...")
    df[['category', 'subcategory', 'direction', 'party_role']] = df.apply(
        lambda row: pd.Series(categorize_transaction(row)), axis=1
    )
    
    # Create standardized narrative
    print("\n3. Creating standardized descriptions...")
    df['standardized_description'] = df.apply(standardize_narrative, axis=1)
    
    # Add business context flags
    print("\n4. Adding business intelligence flags...")
    df['flags'] = df.apply(add_business_context_flags, axis=1)
    
    # Reorder columns
    columns_order = [
        'date',
        'category',
        'subcategory',
        'direction',
        'party_role',
        'standardized_description',
        'narration',
        'reference',
        'debit',
        'credit',
        'balance',
        'flags'
    ]
    
    df = df[columns_order]
    
    # Save categorized data
    print("\n5. Saving categorized transactions...")
    df.to_csv('/mnt/user-data/outputs/moniepoint_transactions_categorized.csv', index=False)
    print(f"   ✓ Saved to moniepoint_transactions_categorized.csv")
    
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
    category_stats.to_csv('/mnt/user-data/outputs/category_summary.csv')
    print(f"\n✓ Saved category summary to category_summary.csv")
    
    # Show sample standardized descriptions
    print("\n" + "=" * 70)
    print("SAMPLE STANDARDIZED DESCRIPTIONS")
    print("=" * 70)
    
    sample = df[['date', 'category', 'standardized_description', 'credit', 'debit']].head(10)
    for idx, row in sample.iterrows():
        amount = row['credit'] if row['credit'] > 0 else -row['debit']
        print(f"\n{row['date']}")
        print(f"  Category: {row['category']}")
        print(f"  Description: {row['standardized_description']}")
        print(f"  Amount: ₦{abs(amount):,.2f} ({'IN' if amount > 0 else 'OUT'})")
    
    print("\n" + "=" * 70)
    print("COMPLETE!")
    print("=" * 70)
    
    return df

if __name__ == "__main__":
    df = main()
