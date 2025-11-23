# Solutions for Chat Bot + Common Business Queries

## Problem
The chat bot failed when asked "List top 20 customers" because it tried to use a non-existent column `standardized_description`.

## Three Solutions

---

### ✅ **Solution 1: DuckDB Macros (SQL Functions)** - RECOMMENDED

DuckDB supports creating reusable SQL macros (like stored procedures).

**Setup:**
```bash
# Close chat_bot.py first, then run:
python3 setup_entities_and_macros.py
```

**What it creates:**
- Imports `ALL_ENTITIES.csv` into database
- Creates `transaction_entities` view with entity extraction
- Creates SQL macros for common queries:
  - `get_top_customers(limit)`
  - `get_suspicious_transactions(min_risk_score)`
  - `get_daily_revenue(days_back)`
  - `get_revenue_by_category()`

**Usage in chat:**
User asks: "Show me top 20 customers"

Gemini generates: `SELECT * FROM get_top_customers(20)`

**Advantages:**
✅ Macros persist in database
✅ Can be called from SQL directly
✅ Fast (pure SQL)
✅ Gemini can easily generate calls to macros

**Disadvantages:**
❌ Limited to SQL logic only
❌ Can't do complex Python processing

---

### ✅ **Solution 2: Python Functions** - FLEXIBLE

Create Python functions that combine SQL + Python logic.

**File:** `business_functions.py`

**Available functions:**
```python
from business_functions import BusinessIntelligence

bi = BusinessIntelligence()

# Get top customers
customers = bi.get_top_customers(limit=20, min_revenue=0)

# Get suspicious transactions
suspicious = bi.get_suspicious_transactions(min_risk_score=60)

# Get revenue trends
trends = bi.get_revenue_trends(days_back=30, group_by='day')

# Get customer cohorts
cohorts = bi.get_customer_cohorts()
```

**Test it:**
```bash
python3 business_functions.py
```

**Results:**
```
[1] Top 10 Customers:
  MOBILE TRF TO MMF 18 HOURS: ₦1,023,392.50 (65 txns)
  Transfer from ABUBAKAR BALA: ₦308,562.50 (31 txns)
  ...

[2] Top 5 Suspicious Transactions:
  2025-10-15 03:24:52: ₦445,480.84 (risk: 65)
  ...

[4] Customer Cohorts:
  VIP (₦1M+): 1 customer, ₦1,023,392.50
  Regular (₦100K-500K): 24 customers, ₦4,049,781.00
  Occasional (₦50K-100K): 58 customers, ₦3,835,767.50
  One-time (<₦50K): 2,044 customers, ₦21,717,241.50
```

**Advantages:**
✅ Full Python capabilities
✅ Can do complex processing (ML, statistics)
✅ Easy to debug
✅ Can be integrated into chat bot

**Disadvantages:**
❌ Requires updating chat bot to call Python functions
❌ Slightly slower than pure SQL

---

### ✅ **Solution 3: Hybrid Approach** - BEST OF BOTH

Combine DuckDB macros + Python functions in the chat bot.

**How it works:**

1. **Update chat_bot.py prompt** to tell Gemini about available tools:
   ```
   AVAILABLE TOOLS:

   SQL Macros (use in SELECT statements):
   - get_top_customers(limit) - Get top customers by revenue
   - get_suspicious_transactions(min_risk) - Suspicious transactions
   - get_daily_revenue(days_back) - Revenue trends

   Python Functions (call via function_name(args)):
   - get_customer_cohorts() - Customer segmentation
   - analyze_fraud_patterns() - Advanced fraud detection
   ```

2. **Gemini chooses** which tool to use:
   - Simple queries → SQL macros
   - Complex analysis → Python functions

3. **Chat bot executes** the appropriate tool

**Example flow:**
```
User: "Show me top 20 customers"
→ Gemini: Use SQL macro
→ Generated: SELECT * FROM get_top_customers(20)
→ Execute & return

User: "Segment customers by spending behavior"
→ Gemini: Use Python function
→ Call: bi.get_customer_cohorts()
→ Execute & return
```

---

## Recommendation: Use All Three!

1. **Week 1:** Implement Solution 2 (Python functions) first
   - Easier to integrate
   - Full control
   - Good for testing

2. **Week 2:** Add Solution 1 (DuckDB macros)
   - For frequently used queries
   - Faster execution
   - Less code in chat bot

3. **Week 3:** Combine both (Solution 3)
   - Best performance
   - Maximum flexibility

---

## How to Update Chat Bot

### Option A: Tell Gemini About Python Functions

Update the prompt in `chat_bot.py`:

```python
AVAILABLE PYTHON FUNCTIONS:
You can call these functions instead of generating SQL:

1. get_top_customers(limit, min_revenue) - Returns DataFrame
2. get_suspicious_transactions(min_risk_score) - Returns DataFrame
3. get_revenue_trends(days_back, group_by) - Returns DataFrame
4. get_customer_cohorts() - Returns customer segments

To call a function, respond with:
FUNCTION_CALL: function_name(arg1, arg2)

Example:
User: "Show top 20 customers"
Response: FUNCTION_CALL: get_top_customers(20, 0)
```

Then parse the response:
```python
if response.text.startswith('FUNCTION_CALL:'):
    # Parse and execute Python function
    result = eval(response.text.replace('FUNCTION_CALL: ', ''))
else:
    # It's SQL, execute normally
    result = con.execute(response.text).df()
```

### Option B: Use Gemini Function Calling

```python
tools = [
    {
        "name": "get_top_customers",
        "description": "Get top customers by revenue",
        "parameters": {
            "type": "object",
            "properties": {
                "limit": {"type": "integer"},
                "min_revenue": {"type": "number"}
            }
        }
    },
    # ... more functions
]

model = genai.GenerativeModel('gemini-2.5-flash', tools=tools)
```

---

## Quick Fix for Your Current Issue

**Temporary solution** (until you implement above):

Update the chat bot system prompt to include entity extraction logic:

```python
ENTITY EXTRACTION GUIDE:
To extract customer names from narration field:
- "TRF FRM NAME|..." → Extract NAME
- "FROM NAME|..." → Extract NAME
- "Transfer from NAME" → Extract NAME
- Exclude: FND|..., 18 HOURS, card numbers

Example SQL:
SELECT
    CASE
        WHEN narration LIKE 'TRF FRM %'
            THEN TRIM(SPLIT_PART(SPLIT_PART(narration, 'TRF FRM ', 2), '|', 1))
        WHEN narration LIKE 'Transfer from %'
            THEN TRIM(SPLIT_PART(narration, 'Transfer from ', 2))
        ELSE TRIM(SPLIT_PART(narration, '|', 1))
    END AS customer_name,
    SUM(credit) as total
FROM transactions
WHERE credit > 0
GROUP BY customer_name
HAVING customer_name NOT LIKE 'FND|%'
ORDER BY total DESC
LIMIT 20
```

This way Gemini will generate correct SQL even without macros!

---

## Summary

| Solution | Speed | Flexibility | Ease of Use | Best For |
|----------|-------|-------------|-------------|----------|
| DuckDB Macros | ⚡⚡⚡ Fast | ⭐⭐ Limited | ⭐⭐⭐ Easy | Common queries |
| Python Functions | ⚡⚡ Medium | ⭐⭐⭐ Full | ⭐⭐ Moderate | Complex analysis |
| Hybrid | ⚡⚡⚡ Fast | ⭐⭐⭐ Full | ⭐ Complex | Production |

**Start with Python functions, add macros later!**

---

## Next Steps

1. ✅ Test `business_functions.py` - DONE
2. ⏳ Update chat bot to call Python functions
3. ⏳ Close chat bot, run `setup_entities_and_macros.py`
4. ⏳ Update chat bot prompt with macro info
5. ⏳ Test "List top 20 customers" query

Want me to implement the chat bot integration now?
