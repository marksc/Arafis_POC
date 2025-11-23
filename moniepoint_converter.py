#!/usr/bin/env python3
"""
Moniepoint Bank Statement PDF to CSV Converter
Usage: python moniepoint_converter.py <pdf_file>
"""

import pdfplumber
import csv
import re
from datetime import datetime
from pathlib import Path
import hashlib
import sys

def extract_transactions(pdf_path):
    """Extract all transactions from the PDF"""
    transactions = []
    
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            lines = text.split('\n')
            
            i = 0
            while i < len(lines):
                line = lines[i].strip()
                
                if not line or 'Date' in line:
                    i += 1
                    continue
                
                date_match = re.match(r'^(\d{4}-\d{2}-\d{2}T\d{2}):$', line)
                
                if date_match and i + 2 < len(lines):
                    date_part = date_match.group(1)
                    transaction_line = lines[i + 1].strip()
                    time_line = lines[i + 2].strip()
                    time_match = re.match(r'^(\d{2}:\d{2})$', time_line)
                    
                    if time_match:
                        time_part = time_match.group(1)
                        full_datetime = date_part + ':' + time_part
                        
                        parts = transaction_line.split()
                        
                        if len(parts) >= 4:
                            try:
                                balance = float(parts[-1].replace(',', ''))
                                credit = float(parts[-2].replace(',', ''))
                                debit = float(parts[-3].replace(',', ''))
                                
                                narr_ref = ' '.join(parts[:-3])
                                ref_match = re.search(r'((?:TRF|AP_TRSF|PUR|MIT|MOB|MOBILE|ONB|PURCHASE|MFDS)\|[^\s]+(?:\s+[^\s]+)*?)(?=\s+\d|\s*$)', narr_ref)
                                
                                if ref_match:
                                    reference = ref_match.group(1).strip()
                                    narration = narr_ref[:ref_match.start()].strip()
                                else:
                                    narration = narr_ref
                                    reference = ''
                                
                                transactions.append({
                                    'date': full_datetime,
                                    'narration': narration,
                                    'reference': reference,
                                    'debit': debit,
                                    'credit': credit,
                                    'balance': balance
                                })
                            except (ValueError, IndexError):
                                pass
                        
                        i += 3
                    else:
                        i += 1
                else:
                    i += 1
    
    return transactions

def extract_entities(transactions):
    """Extract person and business names"""
    entities = set()
    patterns = [
        r'FROM\s+([A-Z][A-Z\s\-\.]+?)(?=\s+AP_TRSF|\s+MIT|\s*$)',
        r'Transfer from\s+([A-Z][A-Z\s\-\.]+?)(?=\s+AP_TRSF|\s*$)',
        r'^([A-Z][A-Z\s\-\.]+?)\|',
        r'\b([A-Z][A-Z\s&\-\.]{10,}?)\s*(?:\||TRF|AP_)',
    ]
    
    for txn in transactions:
        for pattern in patterns:
            for match in re.findall(pattern, txn['narration']):
                name = match.strip()
                if len(name) > 5 and not re.match(r'^[A-Z0-9_]+$', name):
                    entities.add(name)
    return entities

def create_anonymization_maps(entities):
    """Create anonymization mappings"""
    name_map = {}
    businesses = [e for e in entities if any(k in e.upper() for k in ['LIMITED', 'LTD', 'COMPANY']) or len(e) > 30]
    persons = [e for e in entities if e not in businesses]
    
    for i, person in enumerate(sorted(persons), 1):
        name_map[person] = f"PERSON_{i:03d}"
    for i, business in enumerate(sorted(businesses), 1):
        name_map[business] = f"BUSINESS_{i:03d}"
    
    return name_map

def anonymize_transaction(txn, name_map):
    """Anonymize a transaction"""
    txn = txn.copy()
    narration = txn['narration']
    
    for real_name in sorted(name_map.keys(), key=len, reverse=True):
        narration = narration.replace(real_name, name_map[real_name])
    
    narration = re.sub(r'\d{10,}', lambda m: 'ACCT_' + hashlib.md5(m.group().encode()).hexdigest()[:8].upper(), narration)
    narration = re.sub(r'\b\d{11}\b', 'PHONE_XXXXX', narration)
    
    txn['narration'] = narration
    return txn

def save_to_csv(transactions, filename):
    """Save transactions to CSV"""
    if not transactions:
        return
    with open(filename, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['date', 'narration', 'reference', 'debit', 'credit', 'balance'])
        writer.writeheader()
        writer.writerows(transactions)

def save_mapping(name_map, filename):
    """Save anonymization mapping"""
    with open(filename, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['Original', 'Anonymized'])
        for real, anon in sorted(name_map.items()):
            writer.writerow([real, anon])

def main():
    if len(sys.argv) < 2:
        print("Usage: python moniepoint_converter.py <pdf_file>")
        sys.exit(1)
    
    pdf_path = Path(sys.argv[1])
    
    if not pdf_path.exists():
        print(f"Error: PDF not found: {pdf_path}")
        sys.exit(1)
    
    output_dir = pdf_path.parent
    base_name = pdf_path.stem
    
    raw_csv = output_dir / f"{base_name}_raw.csv"
    anon_csv = output_dir / f"{base_name}_anonymized.csv"
    mapping_csv = output_dir / f"{base_name}_mapping.csv"
    
    print(f"Processing: {pdf_path.name}")
    
    transactions = extract_transactions(str(pdf_path))
    if not transactions:
        print("  No transactions found")
        return
    
    save_to_csv(transactions, str(raw_csv))
    print(f"  Saved: {raw_csv.name}")
    
    entities = extract_entities(transactions)
    name_map = create_anonymization_maps(entities)
    anon_transactions = [anonymize_transaction(t, name_map) for t in transactions]
    
    save_to_csv(anon_transactions, str(anon_csv))
    save_mapping(name_map, str(mapping_csv))

if __name__ == "__main__":
    main()
