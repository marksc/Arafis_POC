# Handling Missing Functions: Complete Guide

## The Problem

User asks: **"What's my revenue on Sundays?"**

But you only have these functions:
- ✅ `get_top_customers()`
- ✅ `get_revenue_trends()`
- ✅ `get_suspicious_transactions()`
- ❌ No function for "day of week analysis"

**What should happen?**

---

## Four Approaches

### **Approach 1: SQL Fallback** ⭐⭐⭐ RECOMMENDED FOR MVP

**How it works:**
```python
# Always include execute_sql_query() as catch-all
tools = [
    {"name": "get_top_customers", ...},
    {"name": "execute_sql_query", ...},  # ← Fallback
]
```

**What happens:**
```
User: "Revenue on Sundays?"
  ↓
Gemini: No specific function... use execute_sql_query()
  ↓
Gemini generates SQL:
  SELECT SUM(credit)
  FROM transactions
  WHERE DAYNAME(date) = 'Sunday'
  ↓
Query executes successfully
  ↓
User gets answer: "₦2.4M on Sundays"
```

**Pros:**
- ✅ Handles ANY question
- ✅ No admin intervention needed
- ✅ Works immediately
- ✅ Already implemented in chat_bot_v2.py

**Cons:**
- ⚠️ Not optimized (generates SQL each time)
- ⚠️ No entity extraction or complex logic
- ⚠️ Slower than dedicated functions

**Best for:** MVP, small user base, testing

---

### **Approach 2: Log + Admin Review** ⭐⭐⭐⭐ RECOMMENDED FOR PRODUCTION

**How it works:**

1. **User asks question** → Uses SQL fallback
2. **System logs it** with timestamp, question, SQL generated
3. **Admin reviews logs** weekly/monthly
4. **Admin creates optimized function** for common patterns
5. **System improves over time**

**Implementation:**

```python
# In chat_bot_v2.py
from function_logger import FunctionLogger

logger = FunctionLogger()

def execute_function(self, function_name, function_args):
    # Execute function
    result = ...

    # Log usage
    logger.log_query(
        user_question=self.current_question,
        function_used=function_name,
        function_args=function_args,
        success=result['success'],
        result_count=len(result['data']) if result['success'] else None
    )

    return result
```

**Admin Report:**
```bash
python3 function_logger.py
```

**Output:**
```
FUNCTION USAGE ANALYSIS - ADMIN REPORT
======================================================================

Total Queries: 247
Fallback Queries: 89 (36.0%)

FUNCTION USAGE BREAKDOWN:
✓ get_top_customers: 78 (31.6%)
✓ get_revenue_trends: 42 (17.0%)
⚠️ FALLBACK execute_sql_query: 89 (36.0%)
✓ get_suspicious_transactions: 38 (15.4%)

SUGGESTED NEW FUNCTIONS:
----------------------------------------------------------------------

1. WEEKEND_ANALYSIS
   Frequency: 23 queries
   Examples:
     - What's my revenue on Sundays?
     - Compare weekend vs weekday sales
     - Show me Saturday transactions
   Recommendation: Create dedicated function for weekend analysis

2. HOURLY_ANALYSIS
   Frequency: 18 queries
   Examples:
     - Revenue by hour of day
     - What time is busiest?
     - Show me transactions after 8 PM
   Recommendation: Create dedicated function for hourly analysis
```

**Admin creates new functions:**
```python
# Add to business_functions.py
def get_weekend_analysis(self):
    """Compare weekend vs weekday revenue"""
    sql = """
    SELECT
        CASE
            WHEN DAYOFWEEK(date) IN (0,6) THEN 'Weekend'
            ELSE 'Weekday'
        END as period,
        SUM(credit) as revenue,
        COUNT(*) as transactions
    FROM transactions
    WHERE credit > 0
    GROUP BY period
    """
    return self.con.execute(sql).df()
```

**Register with Gemini:**
```python
tools.append({
    "name": "get_weekend_analysis",
    "description": "Compare weekend vs weekday revenue",
    "parameters": {}
})
```

**Pros:**
- ✅ System improves over time
- ✅ Data-driven function creation
- ✅ Optimized for actual user needs
- ✅ Safe (admin reviews)

**Cons:**
- ⚠️ Requires manual admin work
- ⚠️ New functions take time to add
- ⚠️ Users still use fallback initially

**Best for:** Production, growing user base, continuous improvement

---

### **Approach 3: Dynamic Function Creation** ⭐⭐ ADVANCED (Use with caution)

**How it works:**

AI generates Python code on-the-fly when no function exists.

```python
from dynamic_function_creator import DynamicFunctionCreator

creator = DynamicFunctionCreator()

# User asks new question
result = creator.create_function(
    user_question="Revenue on Sundays?",
    example_sql="SELECT SUM(credit) WHERE DAYNAME(date)='Sunday'"
)

if result['success']:
    # Validate for safety
    is_safe, issues = creator.validate_function(result['code'])

    if is_safe:
        # Save function
        # Add to available tools
        # Use for similar future questions
```

**Generated function:**
```python
def get_revenue_by_day_of_week(self, day_name):
    """
    Get revenue for a specific day of the week

    Args:
        day_name: Name of day (Monday, Tuesday, etc.)

    Returns:
        DataFrame with revenue data
    """
    sql = f"""
    SELECT
        SUM(credit) as total_revenue,
        COUNT(*) as transaction_count,
        AVG(credit) as avg_transaction
    FROM transactions
    WHERE DAYNAME(date) = '{day_name}'
      AND credit > 0
    """

    return self.con.execute(sql).df()
```

**Flow:**
```
User: "Revenue on Sundays?"
  ↓
No matching function found
  ↓
AI generates new function code
  ↓
Validate for safety (no DROP, DELETE, etc.)
  ↓
If safe: Execute and save
If unsafe: Use SQL fallback + alert admin
  ↓
Future "Sunday" questions use new function
```

**Pros:**
- ✅ Instant function creation
- ✅ No admin needed for common patterns
- ✅ System learns automatically

**Cons:**
- ❌ **Security risk** (executing AI-generated code)
- ❌ Generated code might have bugs
- ❌ Needs thorough validation
- ❌ Complex to implement safely

**Security measures required:**
```python
# 1. Sandbox execution
# 2. Code review before saving
# 3. Whitelist of allowed operations
# 4. Rate limiting
# 5. Admin approval for new functions
```

**Best for:** Experimental features, internal tools, research

**⚠️ NOT recommended for production without extensive safety measures**

---

### **Approach 4: Hybrid** ⭐⭐⭐⭐⭐ ULTIMATE SOLUTION

**Combine all approaches:**

```python
class SmartFunctionHandler:

    def handle_query(self, user_question):

        # 1. Try exact function match
        if exact_match := self.find_exact_function(user_question):
            logger.log_query(user_question, exact_match, ...)
            return self.execute_function(exact_match)

        # 2. Try similar function (fuzzy match)
        if similar := self.find_similar_function(user_question):
            logger.log_query(user_question, similar, ...)
            return self.execute_function(similar)

        # 3. Use SQL fallback
        logger.log_query(user_question, 'execute_sql_query', ...)
        sql = self.generate_sql(user_question)
        result = self.execute_sql(sql)

        # 4. Check if this pattern is frequent
        if self.is_frequent_pattern(user_question):
            # Alert admin
            self.notify_admin(f"Consider creating function for: {user_question}")

            # Optionally: Generate function suggestion
            suggestion = creator.create_function(user_question, sql)
            self.save_suggestion(suggestion)

        return result
```

**Decision Tree:**
```
User Question
    ↓
┌─────────────────┐
│ Exact function  │ → Use it (fast, optimized)
│ match exists?   │
└─────────────────┘
    ↓ No
┌─────────────────┐
│ Similar pattern │ → Use with modified params
│ exists?         │
└─────────────────┘
    ↓ No
┌─────────────────┐
│ Generate SQL    │ → Execute (works, slower)
│ fallback        │
└─────────────────┘
    ↓
┌─────────────────┐
│ Log query       │ → For admin review
│ Check frequency │
└─────────────────┘
    ↓
┌─────────────────┐
│ If frequent (3+)│ → Alert admin
│ → Create function│   (manual or AI-assisted)
└─────────────────┘
    ↓
┌─────────────────┐
│ Add to tools    │ → Future queries use it
└─────────────────┘
```

**Pros:**
- ✅ Handles all scenarios
- ✅ Learns from usage
- ✅ Safe (admin approval)
- ✅ Optimizes over time
- ✅ Fallback always works

**Cons:**
- ⚠️ Complex to implement
- ⚠️ Requires monitoring

**Best for:** Mature product, large user base

---

## Recommendations by Stage

### **Stage 1: MVP (Week 1-4)**
✅ **Use Approach 1: SQL Fallback**
- Already implemented
- Fast to deploy
- Handles everything

```python
# chat_bot_v2.py already has this!
tools = [
    get_top_customers,
    get_revenue_trends,
    execute_sql_query  # ← Fallback
]
```

---

### **Stage 2: Beta (Month 2-3)**
✅ **Add Approach 2: Logging**

```python
# Add to chat_bot_v2.py
from function_logger import FunctionLogger
logger = FunctionLogger()

# Log every query
logger.log_query(question, function_used, args, success, count)

# Weekly admin review
python3 function_logger.py  # Check for patterns
```

**Create 2-3 new functions per week based on logs**

---

### **Stage 3: Production (Month 4+)**
✅ **Implement Approach 4: Hybrid**

- Exact match → Use function
- No match → SQL fallback + log
- Frequent patterns (3+) → Admin creates function
- Optionally: AI suggests implementation

---

### **Stage 4: Advanced (Month 6+)**
✅ **Consider Approach 3: Dynamic Functions**

**With strict safety:**
- Sandbox execution
- Admin approval required
- Code review process
- Security audit

---

## Immediate Implementation

Add to **chat_bot_v2.py** right now:

```python
from function_logger import FunctionLogger

class EnhancedChatBot:
    def __init__(self):
        # ... existing code ...
        self.logger = FunctionLogger()
        self.current_question = None

    def chat(self, user_question):
        self.current_question = user_question

        # ... existing Gemini call ...

        # After function execution:
        self.logger.log_query(
            user_question=user_question,
            function_used=function_name,
            function_args=function_args,
            success=result['success'],
            result_count=len(result['data']) if result['success'] else None
        )
```

**Then weekly:**
```bash
python3 function_logger.py  # Generate report
# Review suggestions
# Create 1-2 new functions
# Deploy update
```

---

## Example: Real Evolution

**Week 1:**
- User asks: "Revenue on Sundays?" → Uses SQL fallback ✅

**Week 2:**
- 3 more users ask about weekends
- Admin sees pattern in logs
- Creates `get_weekend_analysis()`

**Week 3:**
- User asks: "Revenue on Sundays?" → Uses `get_weekend_analysis()` ✅ (faster!)

**Week 4:**
- Users ask about hourly patterns (15 times)
- Admin creates `get_hourly_revenue()`

**Month 3:**
- 15 dedicated functions
- 80% of queries use optimized functions
- 20% use SQL fallback (edge cases)

**Month 6:**
- 30 dedicated functions
- 95% query coverage
- System very fast, very smart

---

## Summary Table

| Approach | Safety | Speed | Auto-improve | Complexity | Best For |
|----------|--------|-------|--------------|------------|----------|
| 1. SQL Fallback | ✅ Safe | ⚡ Fast | ❌ No | ⭐ Simple | MVP |
| 2. Log + Admin | ✅ Safe | ⚡⚡ Faster | ✅ Yes | ⭐⭐ Moderate | Production |
| 3. Dynamic Creation | ⚠️ Risky | ⚡⚡⚡ Fastest | ✅ Yes | ⭐⭐⭐⭐ Complex | Advanced |
| 4. Hybrid | ✅ Safe | ⚡⚡⚡ Fastest | ✅ Yes | ⭐⭐⭐ Moderate | Mature |

---

## My Recommendation

**Start with: Approach 1 + Approach 2**

1. ✅ **Ship now** with SQL fallback (chat_bot_v2.py)
2. ✅ **Add logging** this week (5 lines of code)
3. ✅ **Review weekly** and create 1-2 functions
4. ✅ **Iterate** based on actual usage

**After 3 months:**
- Evaluate Approach 4 (Hybrid)
- Consider Approach 3 (Dynamic) for internal use only

---

Want me to add the logging to chat_bot_v2.py right now?
