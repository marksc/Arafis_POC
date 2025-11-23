#!/usr/bin/env python3
"""
Natural Language Chat Interface for Restaurant BI
Simple CLI version - type questions, get answers!
"""

import duckdb
import os
from datetime import datetime, timedelta
import pandas as pd
from dotenv import load_dotenv

# Load environment variables from .env.local
load_dotenv('.env.local')

# Check if google-generativeai is installed
try:
    import google.generativeai as genai
except ImportError:
    print("ERROR: google-generativeai not installed!")
    print("Run: pip install google-generativeai")
    exit(1)

class RestaurantChatBot:
    def __init__(self, db_path='data/restaurant.duckdb'):
        """Initialize chat bot"""

        # Check if database exists
        if not os.path.exists(db_path):
            print(f"ERROR: Database not found at {db_path}")
            print("Run: python setup_database.py first")
            exit(1)

        # Connect to database
        self.con = duckdb.connect(db_path, read_only=True)
        print(f"✓ Connected to database: {db_path}")

        # Get API key from .env.local file
        api_key = os.getenv('GEMINI_API_KEY')
        if not api_key:
            print("\n" + "="*70)
            print("GEMINI API KEY NOT FOUND")
            print("="*70)
            print("\nPlease create a .env.local file with:")
            print("GEMINI_API_KEY=your-api-key-here")
            print("\nGet your free API key: https://makersuite.google.com/app/apikey")
            exit(1)

        # Configure Gemini
        genai.configure(api_key=api_key)
        self.model_name = 'gemini-2.5-flash'  # Latest model
        print("✓ Gemini API configured (using gemini-2.5-flash)")

        # Get current date for context
        self.today = datetime.now()

        # Conversation history
        self.conversation = []

    def get_schema_info(self):
        """Get database schema information"""
        schema = self.con.execute("""
            SELECT column_name, data_type
            FROM information_schema.columns
            WHERE table_name = 'transactions'
        """).df()

        return schema.to_string(index=False)

    def generate_sql(self, user_question):
        """Use Gemini to generate SQL from natural language"""

        schema = self.get_schema_info()

        prompt = f"""You are a SQL expert for a Nigerian restaurant business intelligence system.

CURRENT CONTEXT:
- Today's date: {self.today.strftime('%Y-%m-%d')}
- Current time: {self.today.strftime('%H:%M:%S')}
- Day of week: {self.today.strftime('%A')}

DATABASE SCHEMA:
Table: transactions
{schema}

COLUMN DESCRIPTIONS:
- date: Transaction timestamp (TIMESTAMP)
- credit: Money received/revenue (DECIMAL) - positive numbers
- debit: Money paid out/expenses (DECIMAL) - positive numbers
- narration: Transaction description (TEXT)
- category: Transaction category (TEXT)
- balance: Account balance after transaction (DECIMAL)
- flags: Fraud/alert flags (TEXT)

CURRENCY: Nigerian Naira (₦)

BUSINESS CONTEXT:
- This is a restaurant business
- "revenue" or "sales" = SUM of credit column where credit > 0
- "expenses" = SUM of debit column where debit > 0
- "last night" = yesterday ({(self.today - timedelta(days=1)).strftime('%Y-%m-%d')})
- "this week" = last 7 days
- "this month" = current month ({self.today.strftime('%Y-%m')})
- "yesterday" = {(self.today - timedelta(days=1)).strftime('%Y-%m-%d')}

CONVERSATION HISTORY:
{self._format_conversation_history()}

USER QUESTION: "{user_question}"

TASK:
Generate a DuckDB SQL query to answer the user's question.
Return ONLY the SQL query - no explanation, no markdown, no comments.
Make sure the query is syntactically correct for DuckDB.

If the question is unclear, generate a query for the most likely interpretation.

SQL QUERY:"""

        response = genai.GenerativeModel(self.model_name).generate_content(
            prompt,
            generation_config=genai.types.GenerationConfig(
                temperature=0.1,  # Low temperature for consistent SQL generation
            )
        )
        sql = response.text.strip()

        # Clean up SQL
        sql = sql.replace('```sql', '').replace('```', '').strip()

        # Remove any markdown or comments
        lines = sql.split('\n')
        sql = '\n'.join(line for line in lines if not line.strip().startswith('--'))

        return sql

    def execute_query(self, sql):
        """Execute SQL query and return results"""
        try:
            result = self.con.execute(sql).df()
            return {"success": True, "data": result}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def format_response(self, user_question, query_result):
        """Format query results as natural language"""

        if not query_result["success"]:
            return f"I encountered an error: {query_result['error']}"

        df = query_result["data"]

        # If empty result
        if len(df) == 0:
            return "I didn't find any matching records for that question."

        prompt = f"""You are a friendly business analyst helping a Nigerian restaurant owner.

USER ASKED: "{user_question}"

QUERY RESULTS:
{df.to_string(index=False)}

TASK:
Provide a clear, conversational answer based on the results.

GUIDELINES:
- Use Nigerian Naira (₦) for currency amounts
- Format large numbers with commas (e.g., ₦1,234,567)
- Be conversational and friendly
- Provide 2-3 sentences with key insights
- Add a brief business insight or recommendation if relevant
- If showing multiple rows, highlight the top items

RESPONSE:"""

        response = genai.GenerativeModel(self.model_name).generate_content(
            prompt,
            generation_config=genai.types.GenerationConfig(
                temperature=0.7,  # Higher temperature for natural responses
            )
        )
        return response.text.strip()

    def _format_conversation_history(self):
        """Format conversation history for context"""
        if not self.conversation:
            return "None"

        history = []
        for msg in self.conversation[-3:]:  # Last 3 exchanges
            history.append(f"{msg['role']}: {msg['content']}")
        return "\n".join(history)

    def chat(self, user_question):
        """Process user question and return answer"""

        print(f"\n{'='*70}")
        print(f"PROCESSING: {user_question}")
        print(f"{'='*70}")

        # Add to conversation history
        self.conversation.append({"role": "user", "content": user_question})

        # Generate SQL
        print("\n[1] Generating SQL query...")
        sql = self.generate_sql(user_question)
        print(f"\nGenerated SQL:\n{sql}")

        # Execute query
        print("\n[2] Executing query...")
        result = self.execute_query(sql)

        if result["success"]:
            print(f"✓ Query returned {len(result['data'])} row(s)")

            # Show raw data if small
            if len(result['data']) <= 10:
                print(f"\nRaw data:\n{result['data'].to_string(index=False)}")
        else:
            print(f"✗ Query failed: {result['error']}")

        # Format response
        print("\n[3] Generating natural language response...")
        answer = self.format_response(user_question, result)

        # Add to conversation history
        self.conversation.append({"role": "assistant", "content": answer})

        return answer

    def run_interactive(self):
        """Run interactive chat session"""

        print("\n" + "="*70)
        print("🍽️  RESTAURANT BUSINESS INTELLIGENCE CHAT")
        print("="*70)
        print("\nAsk me anything about your restaurant business!")
        print("\nExample questions:")
        print("  • How did I do last night?")
        print("  • Who are my top 5 customers?")
        print("  • Show me revenue for this month")
        print("  • Are there any suspicious transactions?")
        print("  • What was my best day last week?")
        print("\nType 'exit' or 'quit' to end the session")
        print("="*70 + "\n")

        while True:
            try:
                # Get user input
                user_input = input("\nYou: ").strip()

                if not user_input:
                    continue

                if user_input.lower() in ['exit', 'quit', 'q']:
                    print("\n👋 Thanks for using Restaurant BI Chat!")
                    break

                # Get answer
                answer = self.chat(user_input)

                # Display answer
                print(f"\n{'='*70}")
                print("ANSWER:")
                print(f"{'='*70}")
                print(f"\n{answer}\n")

            except KeyboardInterrupt:
                print("\n\n👋 Thanks for using Restaurant BI Chat!")
                break
            except Exception as e:
                print(f"\nERROR: {str(e)}")
                import traceback
                traceback.print_exc()

def main():
    """Main entry point"""

    # Quick test mode or interactive mode
    import sys

    bot = RestaurantChatBot()

    # If arguments provided, run in test mode
    if len(sys.argv) > 1:
        question = ' '.join(sys.argv[1:])
        answer = bot.chat(question)
        print(f"\n{'='*70}")
        print("ANSWER:")
        print(f"{'='*70}")
        print(f"\n{answer}\n")
    else:
        # Interactive mode
        bot.run_interactive()

if __name__ == "__main__":
    main()
