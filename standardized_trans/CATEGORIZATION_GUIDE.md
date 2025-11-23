# Transaction Standardization & Categorization Guide

## Overview
The categorization system transforms raw bank statement narratives into standardized, business-meaningful categories suitable for fraud detection analysis.

## New Files Generated

### moniepoint_transactions_categorized.csv
**Size:** 39KB | **Records:** 166 transactions

**New Columns Added:**
- `category`: High-level transaction type (e.g., CUSTOMER_PAYMENT, STAFF_PAYMENT)
- `subcategory`: Specific transaction method (e.g., TRANSFER_IN, MOBILE_TRANSFER)
- `direction`: INBOUND or OUTBOUND
- `party_role`: Who the transaction is with (CUSTOMER, EMPLOYEE, SUPPLIER, etc.)
- `standardized_description`: Human-readable description
- `flags`: Business intelligence flags (LARGE_AMOUNT, OFF_HOURS, etc.)

### category_summary.csv
**Content:** Aggregate statistics by category
- Total debits and credits per category
- Transaction counts
- Quick financial overview

## Transaction Categories

### 1. CUSTOMER_PAYMENT (34 transactions, ₦705,160 total)
**Direction:** INBOUND
**Party Role:** CUSTOMER

Money coming in from customers for goods/services.

**Subcategories:**
- `TRANSFER_IN` - Direct bank transfers from customers
- `MOBILE_TRANSFER` - Mobile banking payments
- `APP_TRANSFER` - App-based payments (Moniepoint app)
- `NIP_TRANSFER` - NIP interbank transfers
- `ONB_TRANSFER` - Online banking transfers

**Example Standardized Descriptions:**
- "Payment received from customer: DANIEL THANKGOD EDEH"
- "Payment received from customer via mobile transfer"

**Use Case for Fraud Detection:**
- Look for duplicate customer names sending multiple payments
- Detect unusual payment patterns (amounts, timing)
- Identify customers who might be coordinating with insiders

---

### 2. AUTOMATED_FUNDING (100 transactions, ₦17.1M total)
**Direction:** INBOUND
**Party Role:** PAYMENT_PROCESSOR

Automated settlements from payment processors (likely POS/card settlements from Moniepoint).

**Subcategories:**
- `PROCESSOR_SETTLEMENT` - Batch settlements from payment gateway

**Example Standardized Description:**
- "Automated settlement from payment processor"

**Use Case for Fraud Detection:**
- Compare settlement amounts to expected revenue
- Detect missing settlements (potential diversion)
- Analyze settlement frequency patterns
- Cross-reference with POS transaction logs

**Important Note:** This is your PRIMARY revenue stream (59% of income)

---

### 3. INTERNAL_TRANSFER (4 transactions)
**Direction:** OUTBOUND (mostly)
**Party Role:** SELF

Transfers between business accounts (18 HOURS account to other accounts).

**Subcategories:**
- `ACCOUNT_SWEEP_OUT` - Transferring money out
- `ACCOUNT_FUNDING` - Bringing money in

**Example Standardized Descriptions:**
- "Transfer out to business account"
- "Transfer in from business account"

**Use Case for Fraud Detection:**
- **CRITICAL:** Flag for off-hours transfers (3 out of 4 were OFF_HOURS!)
- Verify all internal transfers are authorized
- Check for unauthorized account sweeps
- Ensure proper multi-signature requirements

**⚠️ Fraud Risk:** High - common method for insider fraud

---

### 4. STAFF_PAYMENT (2 transactions, ₦60,040 total)
**Direction:** OUTBOUND
**Party Role:** EMPLOYEE

Payments to staff members (salaries, wages, reimbursements).

**Subcategories:**
- `SALARY_WAGES` - Regular compensation
- `EXPENSE_REIMBURSEMENT` - (future enhancement)

**Example Standardized Description:**
- "Payment to staff/employee: DANLADI YAKUBU"

**Identified Staff:**
- DANLADI YAKUBU (₦40,020)
- FAVOUR EJIGA (₦20,020)

**Use Case for Fraud Detection:**
- Cross-reference with payroll records
- Flag ghost employees (payments to people not on payroll)
- Detect duplicate payments
- Check payment amounts against salary structure
- **Flag:** One payment was OFF_HOURS (5:11 AM) - investigate authorization

---

### 5. SUPPLIER_PAYMENT (1 transaction, ₦150,020)
**Direction:** OUTBOUND
**Party Role:** SUPPLIER

Payments to business suppliers/vendors.

**Subcategories:**
- `VENDOR_PAYMENT` - Payments to regular suppliers

**Example Standardized Description:**
- "Payment to supplier/vendor: GRACETV LIMITED"

**Identified Suppliers:**
- GRACETV LIMITED (₦150,020)

**Use Case for Fraud Detection:**
- Verify against purchase orders
- Check for shell companies
- Detect payments to unauthorized vendors
- Monitor for split payments (circumventing approval limits)

---

### 6. LARGE_DEPOSIT (1 transaction, ₦4.32M)
**Direction:** INBOUND
**Party Role:** BANK_TRANSFER

Unusually large deposits requiring special attention.

**Subcategories:**
- `INTERBANK_TRANSFER` - Large MIT/CRP transfers

**Example Standardized Description:**
- "Large deposit from: [Name]"

**Use Case for Fraud Detection:**
- **CRITICAL:** Verify source of large deposits
- Check for structuring (breaking up large amounts)
- Ensure proper documentation
- Flag for money laundering review
- Cross-reference with invoices/contracts

**⚠️ This is 15% of your total income - verify legitimacy**

---

### 7. OTHER_INCOME (22 transactions, ₦327,113)
**Direction:** INBOUND
**Party Role:** UNKNOWN

Unclassified credits (mostly card transaction settlements).

**Subcategories:**
- `UNCLASSIFIED_CREDIT` - Needs further classification

**Pattern Observed:** Many show masked card numbers (507880*********5155)

**Use Case for Fraud Detection:**
- Investigate unclassified income
- May indicate card refunds, chargebacks, or settlements
- Should be reclassified with more business context

---

### 8. OTHER_EXPENSE (2 transactions, ₦130,040)
**Direction:** OUTBOUND  
**Party Role:** UNKNOWN

Unclassified debits requiring investigation.

**Use Case for Fraud Detection:**
- High priority for investigation
- Unknown expenses are fraud red flags
- Should be reclassified immediately

---

## Business Intelligence Flags

### OFF_HOURS
**Trigger:** Transactions between 11 PM - 6 AM

**Flagged Transactions:**
- 3 internal transfers (account sweeps)
- 1 staff payment at 5:11 AM

**Fraud Implication:**
- Off-hours transactions bypass normal oversight
- Common in insider fraud
- May indicate unauthorized access
- **Action:** All OFF_HOURS transactions should require explanation

### LARGE_AMOUNT
**Trigger:** Transactions > ₦1,000,000

**Flagged Transactions:**
- The ₦4.32M large deposit

**Fraud Implication:**
- Require enhanced verification
- Check against approval authorities
- May need dual authorization

### ROUND_AMOUNT
**Trigger:** Exact multiples of ₦10,000

**Fraud Implication:**
- Natural transactions rarely in exact round numbers
- May indicate fabricated transactions
- Common in ghost employee schemes

---

## Fraud Detection Use Cases

### Use Case 1: Ghost Employee Detection
```python
# Find staff payments with no payroll match
staff_payments = df[df['category'] == 'STAFF_PAYMENT']
# Cross-reference with HR database
# Flag: Payments to non-existent employees
```

### Use Case 2: Revenue Diversion
```python
# Compare automated funding to expected POS revenue
automated = df[df['category'] == 'AUTOMATED_FUNDING']['credit'].sum()
# Compare to POS transaction logs
# Flag: Unexplained gaps in settlement amounts
```

### Use Case 3: Unauthorized Internal Transfers
```python
# Check all internal transfers
internal = df[df['category'] == 'INTERNAL_TRANSFER']
# Flag: OFF_HOURS transfers
# Verify: Authorization logs
```

### Use Case 4: Vendor Fraud
```python
# Check for new/unknown vendors
suppliers = df[df['category'] == 'SUPPLIER_PAYMENT']
# Cross-reference with approved vendor list
# Flag: Payments to shell companies
```

### Use Case 5: Customer Payment Patterns
```python
# Analyze customer payment frequencies
customers = df[df['category'] == 'CUSTOMER_PAYMENT']
# Flag: Same customer multiple payments same day
# Flag: Unusual amount patterns
```

---

## Integration with ARAFIS

### For Generator (Synthetic Fraud Creation):
Use the standardized categories to create realistic fraud scenarios:

- **Ghost Employee:** Add STAFF_PAYMENT to non-existent person
- **Revenue Diversion:** Reduce AUTOMATED_FUNDING amounts
- **Insider Collusion:** Add unauthorized INTERNAL_TRANSFER
- **Vendor Fraud:** Add SUPPLIER_PAYMENT to shell company

### For Discriminator (Fraud Detection):
Train on categorized patterns:

- Normal: CUSTOMER_PAYMENT during business hours
- Suspicious: STAFF_PAYMENT with OFF_HOURS flag
- Fraudulent: INTERNAL_TRANSFER to unknown account

### For RAG Memory:
Store fraud patterns as:

```
Pattern: "Staff payment off-hours"
Category: STAFF_PAYMENT
Flags: OFF_HOURS
Risk Level: HIGH
Similar Cases: [case_123, case_456]
```

---

## Sample Queries for Analysis

### Find all off-hours transactions:
```python
df[df['flags'].str.contains('OFF_HOURS', na=False)]
```

### Total by party role:
```python
df.groupby('party_role')['credit'].sum()
```

### Customer payment analysis:
```python
customers = df[df['category'] == 'CUSTOMER_PAYMENT']
customer_counts = customers['standardized_description'].value_counts()
# Repeat customers
customer_counts[customer_counts > 1]
```

### Revenue breakdown:
```python
revenue = df[df['direction'] == 'INBOUND']
revenue.groupby('category')['credit'].sum().sort_values(ascending=False)
```

---

## Next Steps for Enhancement

1. **Add merchant category codes** for supplier payments
2. **Extract receipt numbers** from references
3. **Link to POS terminal IDs** for automated funding
4. **Add customer ID extraction** for repeat customer tracking
5. **Implement velocity rules** (e.g., max transactions per hour)
6. **Add geographic analysis** if available in full statements

---

## Files for ARAFIS Integration

**For Training:**
- Use `moniepoint_transactions_categorized.csv` as ground truth
- Categories provide labels for supervised learning
- Flags indicate known fraud patterns

**For Testing:**
- Use `moniepoint_transactions_anonymized.csv` to test discrimination
- Standardized descriptions help evaluate LLM explanations
- Category summary provides baseline statistics

**For Production:**
- Real-time categorization can flag suspicious transactions
- Integration with approval workflows
- Automated alerts for high-risk categories + flags

---

**Generated:** November 15, 2025
**Script:** categorize_transactions.py
**Based on:** 18 HOURS Moniepoint Statement (Sept-Nov 2025)
