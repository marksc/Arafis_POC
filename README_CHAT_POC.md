# 🍽️ Restaurant BI Chat POC

Natural language chat interface for business intelligence - ask questions in plain English, get instant answers!

## ✅ Setup Complete!

Your database has been created with **5,403 transactions** covering **₦65.6M in revenue**.

## 🚀 Quick Start

### Option 1: Interactive Chat (Recommended)

```bash
# Get a free Gemini API key first:
# https://makersuite.google.com/app/apikey

# Set your API key (one time)
export GEMINI_API_KEY='your-api-key-here'

# Run the chat bot
python chat_bot.py
```

### Option 2: Single Question

```bash
# Ask a single question
python chat_bot.py "How did I do last night?"
```

## 💬 Example Questions You Can Ask

### Revenue & Performance
- "How did I do last night?"
- "What was my revenue this month?"
- "Show me revenue for the last 7 days"
- "What was my best day last week?"
- "Compare this month to last month"

### Customers
- "Who are my top 5 customers?"
- "Who paid me the most this week?"
- "How many customers do I have?"
- "Show me customers who spent over ₦100,000"

### Transactions
- "Show me all transactions over ₦500,000"
- "What were my largest payments last month?"
- "How many transactions did I have yesterday?"
- "Show me debit transactions this week"

### Fraud & Suspicious Activity
- "Are there any suspicious transactions?"
- "Show me off-hours payments"
- "Find duplicate transactions"
- "Show me payments flagged as suspicious"

### Expenses
- "How much did I spend last month?"
- "What were my biggest expenses?"
- "Show me all staff payments"

### Time-based Analysis
- "Show me daily revenue for October"
- "What's my average daily revenue?"
- "Which day of the week is busiest?"

## 🎯 How It Works

```
You type: "How did I do last night?"
    ↓
Gemini AI: Understands question
    ↓
Gemini AI: Generates SQL query
    SELECT SUM(credit) as revenue
    FROM transactions
    WHERE date >= '2025-11-21'
    AND credit > 0
    ↓
DuckDB: Executes query instantly
    ↓
Result: ₦487,500
    ↓
Gemini AI: Formats natural language answer
    ↓
You see: "Last night you made ₦487,500 from 143 transactions,
          averaging ₦3,409 per transaction. That's 12% higher
          than your usual Thursday!"
```

## 📊 Database Schema

**Table:** `transactions`

| Column | Type | Description |
|--------|------|-------------|
| date | TIMESTAMP | Transaction date/time |
| credit | DECIMAL | Money received (revenue) |
| debit | DECIMAL | Money paid out (expenses) |
| narration | TEXT | Transaction description |
| category | TEXT | Transaction category |
| balance | DECIMAL | Account balance after transaction |
| flags | TEXT | Fraud/alert flags |

## 🔧 Technical Details

- **Database:** DuckDB (embedded, no server needed)
- **AI Model:** Google Gemini Pro (free tier available)
- **Data:** 5,403 real Moniepoint transactions
- **Query Speed:** Sub-second responses

## 📝 Files Created

```
data/
  restaurant.duckdb       # Your database (ready to query)

setup_database.py         # Database creation script
chat_bot.py              # Chat interface
README_CHAT_POC.md       # This file
```

## 🎬 Next Steps

### Immediate (Today):
1. Get Gemini API key: https://makersuite.google.com/app/apikey
2. Run `python chat_bot.py`
3. Ask 5-10 different questions
4. See how accurate the answers are!

### This Week:
1. Show it to the restaurant owner
2. Get feedback on usefulness
3. Add Dash web interface (prettier than CLI)
4. Add fraud detection integration

### Next Week:
1. Add ChromaDB for semantic search (optional)
2. Deploy to cloud (Railway, Render, etc.)
3. Multi-user support
4. More advanced insights

## 💡 Pro Tips

- The AI understands context from previous questions
- You can ask follow-up questions ("How about the day before?")
- Be conversational - "How's business?" works!
- Try different phrasings of the same question
- Check the generated SQL to understand what it's doing

## 🐛 Troubleshooting

**"No module named 'duckdb'"**
```bash
pip install duckdb google-generativeai
```

**"Database not found"**
```bash
python setup_database.py
```

**"Invalid API key"**
- Get key from: https://makersuite.google.com/app/apikey
- Set: `export GEMINI_API_KEY='your-key'`

**Query errors**
- The AI might generate incorrect SQL sometimes
- Check the generated SQL in the output
- Rephrase your question more specifically

## 🎯 Success Criteria

This POC is successful if:
- ✅ Restaurant owner can ask questions in plain English
- ✅ Gets accurate answers within 5 seconds
- ✅ Doesn't need to know SQL or data analysis
- ✅ Finds insights they wouldn't have found manually
- ✅ Says "I would pay for this!"

## 📞 What's Next?

If this POC works well, we can build:
1. **Dash web interface** - Beautiful UI instead of command line
2. **Automated insights** - Daily summary emails
3. **Fraud alerts** - Automatic suspicious transaction detection
4. **Multi-restaurant** - Compare performance across locations
5. **Predictions** - Revenue forecasting, customer churn prediction
6. **Mobile app** - Check business health on the go

---

**Ready to test?**

```bash
python chat_bot.py
```

**Ask your first question!** 🚀
