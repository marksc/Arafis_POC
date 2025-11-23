#!/usr/bin/env python3
"""
Batch processor for multiple Moniepoint PDFs - NO ANONYMIZATION
Processes all PDFs, combines them, then optionally anonymizes at the end

Usage: python batch_process_combined.py <directory_with_pdfs>
"""

import sys
import subprocess
from pathlib import Path
import time
import pandas as pd
import re
import hashlib

def run_conversion(pdf_file):
    """Run just the PDF extraction without anonymization"""
    try:
        result = subprocess.run(
            ['python', 'moniepoint_converter.py', str(pdf_file)],
            capture_output=True,
            text=True,
            check=True
        )
        return True, result.stdout
    except subprocess.CalledProcessError as e:
        return False, e.stderr

def combine_csvs(csv_files, output_file):
    """Combine multiple CSV files into one master file"""
    all_data = []
    
    for csv_file in csv_files:
        df = pd.read_csv(csv_file)
        # Add source filename for tracking
        df['source_file'] = csv_file.stem.replace('_raw', '')
        all_data.append(df)
    
    combined = pd.concat(all_data, ignore_index=True)
    combined = combined.sort_values('date')
    
    combined.to_csv(output_file, index=False)
    return combined

def extract_all_entities(df):
    """Extract all unique persons and businesses across all transactions"""
    entities = set()
    
    patterns = [
        r'FROM\s+([A-Z][A-Z\s\-\.]+?)(?=\s+AP_TRSF|\s+MIT|\s*$)',
        r'Transfer from\s+([A-Z][A-Z\s\-\.]+?)(?=\s+AP_TRSF|\s*$)',
        r'^([A-Z][A-Z\s\-\.]+?)\|',
        r'\b([A-Z][A-Z\s&\-\.]{10,}?)\s*(?:\||TRF|AP_)',
    ]
    
    for _, row in df.iterrows():
        narration = str(row['narration'])
        for pattern in patterns:
            matches = re.findall(pattern, narration)
            for match in matches:
                name = match.strip()
                if len(name) > 5 and not re.match(r'^[A-Z0-9_]+$', name):
                    entities.add(name)
    
    return sorted(list(entities))

def create_master_mapping(entities):
    """Create consistent IDs across all PDFs"""
    name_map = {}
    businesses = []
    persons = []
    
    for entity in entities:
        if any(keyword in entity.upper() for keyword in 
               ['LIMITED', 'LTD', 'COMPANY', 'CO', 'RESOURCES', 'INVESTMENT']) or len(entity) > 30:
            businesses.append(entity)
        else:
            persons.append(entity)
    
    # Sort to ensure consistent IDs across runs
    persons.sort()
    businesses.sort()
    
    for i, person in enumerate(persons, 1):
        name_map[person] = f"PERSON_{i:03d}"
    
    for i, business in enumerate(businesses, 1):
        name_map[business] = f"BUSINESS_{i:03d}"
    
    return name_map

def anonymize_dataframe(df, name_map):
    """Anonymize entire dataframe with consistent mapping"""
    df_anon = df.copy()
    
    for idx, row in df_anon.iterrows():
        narration = str(row['narration'])
        
        # Replace names (longest first to avoid partial matches)
        for real_name in sorted(name_map.keys(), key=len, reverse=True):
            narration = narration.replace(real_name, name_map[real_name])
        
        # Anonymize account numbers
        narration = re.sub(r'\d{10,}', 
                          lambda m: 'ACCT_' + hashlib.md5(m.group().encode()).hexdigest()[:8].upper(), 
                          narration)
        
        # Anonymize phone numbers
        narration = re.sub(r'\b\d{11}\b', 'PHONE_XXXXX', narration)
        
        df_anon.at[idx, 'narration'] = narration
    
    return df_anon

def main():
    if len(sys.argv) < 2:
        print("=" * 70)
        print("MONIEPOINT BATCH PROCESSOR - COMBINED MODE")
        print("=" * 70)
        print("\nUsage: python batch_process_combined.py <directory_with_pdfs>")
        print("\nThis will:")
        print("  1. Convert all PDFs to CSV (NO anonymization)")
        print("  2. Combine into one master CSV")
        print("  3. Track customers/employees consistently across all files")
        print("  4. Add fraud detection categories")
        print("  5. Optionally anonymize the combined data at the end")
        sys.exit(1)
    
    input_dir = Path(sys.argv[1])
    
    if not input_dir.exists():
        print(f"Error: Directory '{input_dir}' not found")
        sys.exit(1)
    
    pdf_files = sorted(input_dir.glob("*.pdf"))
    
    if not pdf_files:
        print(f"No PDF files found in {input_dir}")
        sys.exit(1)
    
    print("=" * 70)
    print("MONIEPOINT BATCH PROCESSOR - COMBINED MODE")
    print("=" * 70)
    print(f"\nDirectory: {input_dir.absolute()}")
    print(f"Found {len(pdf_files)} PDF files\n")
    
    for i, pdf_file in enumerate(pdf_files, 1):
        print(f"  {i}. {pdf_file.name}")
    
    print("\n" + "=" * 70)
    input("\nPress Enter to start processing (or Ctrl+C to cancel)...")
    print()
    
    start_time = time.time()
    success_count = 0
    raw_csv_files = []
    
    # Phase 1: Convert all PDFs
    print("\n" + "=" * 70)
    print("PHASE 1: Converting PDFs to CSV")
    print("=" * 70)
    
    for i, pdf_file in enumerate(pdf_files, 1):
        print(f"\n[{i}/{len(pdf_files)}] {pdf_file.name}")
        
        success, output = run_conversion(pdf_file)
        
        if success:
            raw_csv = pdf_file.parent / f"{pdf_file.stem}_raw.csv"
            if raw_csv.exists():
                raw_csv_files.append(raw_csv)
                success_count += 1
                print(f"   ✓ Extracted transactions")
            else:
                print(f"   ✗ CSV file not created")
        else:
            print(f"   ✗ Conversion failed")
            print(f"   {output}")
    
    if not raw_csv_files:
        print("\nNo CSVs were created. Exiting.")
        sys.exit(1)
    
    # Phase 2: Combine all CSVs
    print("\n" + "=" * 70)
    print("PHASE 2: Combining All Transactions")
    print("=" * 70)
    
    master_raw = input_dir / "ALL_TRANSACTIONS_raw.csv"
    print(f"\nCombining {len(raw_csv_files)} CSV files...")
    combined_df = combine_csvs(raw_csv_files, master_raw)
    
    print(f"✓ Created: {master_raw.name}")
    print(f"  Total transactions: {len(combined_df)}")
    print(f"  Date range: {combined_df['date'].min()} to {combined_df['date'].max()}")
    print(f"  Total credits: ₦{combined_df['credit'].sum():,.2f}")
    print(f"  Total debits: ₦{combined_df['debit'].sum():,.2f}")
    
    # Phase 3: Extract entities and create consistent mapping
    print("\n" + "=" * 70)
    print("PHASE 3: Identifying Customers & Employees")
    print("=" * 70)
    
    print("\nExtracting all unique names...")
    all_entities = extract_all_entities(combined_df)
    print(f"✓ Found {len(all_entities)} unique entities across all files")
    
    # Count transactions per entity
    entity_counts = {}
    for entity in all_entities:
        count = combined_df['narration'].str.contains(entity, regex=False).sum()
        entity_counts[entity] = count
    
    # Show top entities
    print("\nTop 10 most frequent:")
    sorted_entities = sorted(entity_counts.items(), key=lambda x: x[1], reverse=True)
    for entity, count in sorted_entities[:10]:
        print(f"  • {entity}: {count} transactions")
    
    # Save entity list
    entity_list_file = input_dir / "ALL_ENTITIES.csv"
    with open(entity_list_file, 'w', newline='', encoding='utf-8') as f:
        import csv
        writer = csv.writer(f)
        writer.writerow(['Entity_Name', 'Transaction_Count', 'Type'])
        for entity in all_entities:
            count = entity_counts[entity]
            entity_type = 'BUSINESS' if any(kw in entity.upper() for kw in 
                         ['LIMITED', 'LTD', 'COMPANY', 'RESOURCES']) else 'PERSON'
            writer.writerow([entity, count, entity_type])
    print(f"\n✓ Saved entity list: {entity_list_file.name}")
    
    # Phase 4: Add categories
    print("\n" + "=" * 70)
    print("PHASE 4: Adding Fraud Detection Categories")
    print("=" * 70)
    
    print("\nCategorizing transactions...")
    result = subprocess.run(
        ['python', 'categorize_transactions.py', str(master_raw)],
        capture_output=True,
        text=True
    )
    
    master_categorized = input_dir / "ALL_TRANSACTIONS_categorized.csv"
    if master_categorized.exists():
        print(f"✓ Created: {master_categorized.name}")
        
        # Show category summary
        cat_df = pd.read_csv(master_categorized)
        print("\nTransaction Category Summary:")
        summary = cat_df.groupby('category').agg({
            'debit': 'sum',
            'credit': 'sum',
            'date': 'count'
        }).round(2)
        summary.columns = ['Total_Debits', 'Total_Credits', 'Count']
        print(summary.to_string())
        
        # Show fraud flags
        flagged = cat_df[cat_df['flags'].notna() & (cat_df['flags'] != '')]
        if len(flagged) > 0:
            print(f"\n⚠️  Fraud Flags Found: {len(flagged)} transactions")
            flag_counts = flagged['flags'].value_counts()
            for flag, count in flag_counts.items():
                print(f"  • {flag}: {count}")
    
    # Phase 5: Optional anonymization
    print("\n" + "=" * 70)
    print("PHASE 5: Anonymization (Optional)")
    print("=" * 70)
    
    response = input("\nDo you want to create anonymized version? (y/n): ").lower()
    
    if response == 'y':
        print("\nCreating consistent anonymization mapping...")
        name_map = create_master_mapping(all_entities)
        
        # Anonymize the raw data
        print("Anonymizing combined transactions...")
        anon_df = anonymize_dataframe(combined_df, name_map)
        master_anon = input_dir / "ALL_TRANSACTIONS_anonymized.csv"
        anon_df.to_csv(master_anon, index=False)
        print(f"✓ Created: {master_anon.name}")
        
        # Anonymize the categorized data
        if master_categorized.exists():
            print("Anonymizing categorized transactions...")
            cat_df = pd.read_csv(master_categorized)
            anon_cat_df = anonymize_dataframe(cat_df, name_map)
            master_cat_anon = input_dir / "ALL_TRANSACTIONS_categorized_anonymized.csv"
            anon_cat_df.to_csv(master_cat_anon, index=False)
            print(f"✓ Created: {master_cat_anon.name}")
        
        # Save master mapping
        mapping_file = input_dir / "ALL_ENTITIES_mapping.csv"
        with open(mapping_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Original', 'Anonymized'])
            for real, anon in sorted(name_map.items()):
                writer.writerow([real, anon])
        print(f"✓ Created: {mapping_file.name}")
    else:
        print("Skipping anonymization.")
    
    # Summary
    elapsed_time = time.time() - start_time
    
    print("\n" + "=" * 70)
    print("PROCESSING COMPLETE!")
    print("=" * 70)
    print(f"\nResults:")
    print(f"  ✓ PDFs processed: {success_count}")
    print(f"  ✓ Total transactions: {len(combined_df)}")
    print(f"  ✓ Unique entities tracked: {len(all_entities)}")
    print(f"  ⏱  Total time: {elapsed_time:.1f} seconds")
    
    print(f"\nMaster files created in: {input_dir.absolute()}")
    print("  • ALL_TRANSACTIONS_raw.csv - Combined raw data")
    print("  • ALL_TRANSACTIONS_categorized.csv - With fraud flags")
    print("  • ALL_ENTITIES.csv - All customers/employees/suppliers")
    if response == 'y':
        print("  • ALL_TRANSACTIONS_anonymized.csv - Safe to share")
        print("  • ALL_ENTITIES_mapping.csv - Name mappings")
    
    print("\n💡 TIP: Use ALL_TRANSACTIONS_categorized.csv for ARAFIS training")
    print("   Customers and employees have consistent names across all months!")
    
    print("\n" + "=" * 70)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nProcessing cancelled by user")
        sys.exit(1)
