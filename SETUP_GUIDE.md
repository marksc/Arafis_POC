# 🚀 Complete Setup Guide: Python Functions + DuckDB Macros

## How It Works

### **Method 1: System Prompt** (What we did in v1)
```
Tell Gemini in the prompt:
"Available functions: get_top_customers(), get_revenue_trends()"

Gemini generates SQL or mentions function name
You parse the response and call appropriate function
```
**Problem:** Gemini might not use functions reliably

---

### **Method 2: Gemini Function Calling** ⭐ (What chat_bot_v2.py does)

```
Register functions with Gemini API:
tools = [
    {name: "get_top_customers", description: "...", parameters: {...}},
    {name: "execute_sql_query", description: "...", parameters: {...}}
]

model = genai.GenerativeModel(model_name, tools=tools)
```

**How it works:**

1. **User asks:** "Who are my top 20 customers?"

2. **Gemini analyzes** the question and available tools

3. **Gemini decides:** "I'll use get_top_customers(limit=20)"

4. **Gemini returns:** Function call object (not text!)
   ```json
   {
     "function_call": {
       "name": "get_top_customers",
       "args": {"limit": 20, "min_revenue": 0}
     }
   }
   ```

5. **Your code executes:**
   ```python
   result = bi.get_top_customers(limit=20, min_revenue=0)
   ```

6. **You send result back to Gemini:**
   ```python
   function_response = FunctionResponse(
       name="get_top_customers",
       response={"result": dataframe_as_string}
   )
   ```

7. **Gemini formats natural answer:**
   "Your top 20 customers are:
    1. Customer A: ₦1.2M (45 transactions)
    2. Customer B: ₦850K (32 transactions)
    ..."

**Advantage:** Gemini automatically chooses the right tool!

---

## Architecture

```
┌─────────────────────────────────────────────┐
│  User Question                              │
│  "Who are my top 20 customers?"             │
└─────────────────────────────────────────────┘
                  ↓
┌─────────────────────────────────────────────┐
│  Gemini 2.5 Flash (with registered tools)  │
│                                             │
│  Analyzes question + available tools        │
│  Decides: Use get_top_customers(20)         │
└─────────────────────────────────────────────┘
                  ↓
┌─────────────────────────────────────────────┐
│  Chat Bot (chat_bot_v2.py)                  │
│                                             │
│  Receives function call from Gemini         │
│  Executes: bi.get_top_customers(20)         │
└─────────────────────────────────────────────┘
                  ↓
         ┌────────┴────────┐
         ↓                 ↓
┌─────────────────┐ ┌──────────────────┐
│ Python Function │ │  DuckDB Macro    │
│                 │ │                  │
│ business_       │ │ SELECT * FROM    │
│ functions.py    │ │ get_top_         │
│                 │ │ customers(20)    │
│ • Smart entity  │ │                  │
│   extraction    │ │ • Fast SQL       │
│ • Complex logic │ │ • Persistent     │
└─────────────────┘ └──────────────────┘
         │                 │
         └────────┬────────┘
                  ↓
┌─────────────────────────────────────────────┐
│  DuckDB Database                            │
│  - transactions table                       │
│  - entities table                           │
└─────────────────────────────────────────────┘
                  ↓
┌─────────────────────────────────────────────┐
│  Results (DataFrame)                        │
│  customer_name, total_revenue, txn_count    │
└─────────────────────────────────────────────┘
                  ↓
┌─────────────────────────────────────────────┐
│  Back to Gemini                             │
│  Function response with data                │
└─────────────────────────────────────────────┘
                  ↓
┌─────────────────────────────────────────────┐
│  Gemini Generates Natural Language Answer  │
│  "Your top 20 customers are..."            │
└─────────────────────────────────────────────┘
                  ↓
┌─────────────────────────────────────────────┐
│  User sees friendly answer                  │
└─────────────────────────────────────────────┘
```

---

## Setup Steps

### **Step 1: Close Current Chat Bot**

```bash
# In your current terminal, press Ctrl+C to stop chat_bot.py
```

### **Step 2: Set Up DuckDB Macros**

```bash
python3 setup_entities_and_macros.py
```

This creates:
- `entities` table (from ALL_ENTITIES.csv)
- `transaction_entities` view (with entity extraction)
- SQL macros:
  - `get_top_customers(limit)`
  - `get_suspicious_transactions(min_risk_score)`
  - `get_daily_revenue(days_back)`
  - `get_revenue_by_category()`

### **Step 3: Test Python Functions**

```bash
python3 business_functions.py
```

Should show:
- Top 10 customers
- Suspicious transactions
- Revenue trends
- Customer cohorts

### **Step 4: Run Enhanced Chat Bot**

```bash
python3 chat_bot_v2.py
```

### **Step 5: Test It!**

```
You: Who are my top 20 customers?
You: Show me suspicious transactions
You: What's my revenue trend this month?
You: Segment my customers by spending
```

---

## Registered Tools

The chat bot knows about these tools:

### **Python Functions** (from business_functions.py)

1. **get_top_customers(limit, min_revenue)**
   - Smart entity extraction
   - Filters out system transactions
   - Returns customer ranking

2. **get_suspicious_transactions(min_risk_score, limit)**
   - Risk scoring algorithm
   - Multiple fraud indicators
   - Returns ranked suspicious transactions

3. **get_revenue_trends(days_back, group_by)**
   - Time-based analysis
   - Daily, weekly, or monthly grouping
   - Returns trend data

4. **get_customer_cohorts()**
   - Segments customers into 5 tiers
   - VIP, Premium, Regular, Occasional, One-time
   - Returns cohort analysis

### **DuckDB Macros** (via execute_sql_query)

Can be called in SQL:
```sql
SELECT * FROM get_top_customers(20)
SELECT * FROM get_suspicious_transactions(60)
SELECT * FROM get_daily_revenue(30)
SELECT * FROM get_revenue_by_category()
```

---

## How Gemini Chooses

Gemini automatically picks the best tool based on:

1. **Question type**
   - "top customers" → `get_top_customers()`
   - "suspicious" → `get_suspicious_transactions()`
   - "revenue trend" → `get_revenue_trends()`
   - "segment customers" → `get_customer_cohorts()`

2. **Custom queries** → `execute_sql_query()`
   - When no function matches
   - For complex aggregations
   - Can use DuckDB macros in the SQL

3. **Parameters extracted from question**
   - "top 20 customers" → limit=20
   - "last 30 days" → days_back=30
   - "highly suspicious" → min_risk_score=80

---

## Example Conversations

### **Example 1: Using Python Function**

```
You: List my top 20 customers and how much they've spent

[Gemini chooses: get_top_customers]
🔧 Executing: get_top_customers({"limit": 20, "min_revenue": 0})
✓ Function returned 20 rows

ANSWER:
Here are your top 20 customers by revenue:

1. 18 HOURS - ₦1,023,392.50 (65 transactions)
2. ABUBAKAR BALA - ₦308,562.50 (31 transactions)
3. DJ Payment - ₦300,000.00 (1 transaction)
...

Your top customer "18 HOURS" represents a significant portion
of revenue. Consider implementing a VIP program for your top tier!
```

### **Example 2: Using DuckDB Macro**

```
You: Show me revenue by category

[Gemini chooses: execute_sql_query]
🔧 Executing: execute_sql_query({
  "sql_query": "SELECT * FROM get_revenue_by_category()"
})
✓ Function returned 5 rows

ANSWER:
Your revenue breakdown by category:

1. AUTOMATED_FUNDING: ₦28.4M (157 transactions)
2. OTHER_INCOME: ₦17.2M (1,964 transactions)
3. CUSTOMER_PAYMENT: ₦14.8M (1,832 transactions)
...

Most revenue comes from automated funding, but customer
payments show the healthiest diversification.
```

### **Example 3: Complex Query**

```
You: Show me transactions over ₦500,000 from this month

[Gemini chooses: execute_sql_query]
🔧 Executing: execute_sql_query({
  "sql_query": "SELECT date, narration,
                CASE WHEN credit > 0 THEN credit ELSE debit END as amount
                FROM transactions
                WHERE (credit > 500000 OR debit > 500000)
                  AND MONTH(date) = MONTH(CURRENT_DATE)
                ORDER BY amount DESC"
})
✓ Function returned 8 rows

ANSWER:
This month you had 8 transactions over ₦500,000:

Largest: ₦4,320,000 on Nov 6 (deposit)
Second: ₦741,515 on Oct 12 (automated funding)
...
```

---

## Why This Is Better

### **Old Approach (chat_bot.py)**
```
User: "Top 20 customers"
→ Gemini generates SQL
→ SQL might be wrong (like using standardized_description)
→ Query fails
→ Bad user experience
```

### **New Approach (chat_bot_v2.py)**
```
User: "Top 20 customers"
→ Gemini calls get_top_customers(20)
→ Tested Python function with smart entity extraction
→ Always works correctly
→ Great user experience
```

---

## Troubleshooting

**"Database locked" error:**
```bash
# Close chat_bot.py first
# Then run setup_entities_and_macros.py
```

**"Function not found" error:**
```bash
# Make sure business_functions.py is in same directory
# Check that it imports correctly:
python3 -c "from business_functions import BusinessIntelligence; print('OK')"
```

**Gemini not calling functions:**
```bash
# Check API key is valid
# Check model version is gemini-2.5-flash
# Check tools are registered in _define_tools()
```

---

## Next Steps

Once running:

1. **Test all question types** to see how Gemini chooses tools
2. **Add more Python functions** for specific analyses
3. **Create more DuckDB macros** for common queries
4. **Build Dash web interface** on top of this
5. **Deploy to cloud** for restaurant owner to use

---

## Summary

✅ **Python Functions** - Complex logic, entity extraction, fraud detection
✅ **DuckDB Macros** - Fast SQL queries, persistent in database
✅ **Gemini Function Calling** - Automatic tool selection
✅ **Best of both worlds** - Flexible + Fast

The chat bot now intelligently chooses the right tool for each question!
