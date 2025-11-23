#!/usr/bin/env python3
"""
Enhanced Restaurant BI Chat Bot
Supports both Python functions and DuckDB macros
Uses Gemini function calling for intelligent tool selection
"""

import duckdb
import os
from datetime import datetime, timedelta
import pandas as pd
from dotenv import load_dotenv
import json

# Load environment variables
load_dotenv('.env.local')

# Check dependencies
try:
    import google.generativeai as genai
except ImportError:
    print("ERROR: google-generativeai not installed!")
    print("Run: pip install google-generativeai")
    exit(1)

from business_functions import BusinessIntelligence

class EnhancedChatBot:
    """Enhanced chat bot with function calling support"""

    def __init__(self, db_path='data/restaurant.duckdb'):
        """Initialize enhanced chat bot"""

        # Check database
        if not os.path.exists(db_path):
            print(f"ERROR: Database not found at {db_path}")
            print("Run: python setup_database.py first")
            exit(1)

        # Connect to database
        self.con = duckdb.connect(db_path, read_only=False)  # Read-write for macros
        print(f"✓ Connected to database: {db_path}")

        # Initialize BI functions (share the connection)
        self.bi = BusinessIntelligence(connection=self.con)
        print("✓ Business intelligence functions loaded")

        # Get API key
        api_key = os.getenv('GEMINI_API_KEY')
        if not api_key:
            print("\nERROR: GEMINI_API_KEY not found in .env.local")
            exit(1)

        # Configure Gemini
        genai.configure(api_key=api_key)
        self.model_name = 'gemini-2.5-flash'
        print(f"✓ Gemini API configured ({self.model_name})")

        # Current date for context
        self.today = datetime.now()

        # Conversation history
        self.conversation = []

        # Define available tools for Gemini
        self.tools = self._define_tools()
        print(f"✓ Registered {len(self.tools)} tools")

    def _define_tools(self):
        """Define available functions for Gemini to call"""

        return [
            # Python functions
            {
                "name": "get_top_customers",
                "description": "Get top customers by revenue with detailed analysis. Use this when user asks about customers, top payers, or who spent the most.",
                "parameters": {
                    "type_": "OBJECT",
                    "properties": {
                        "limit": {
                            "type_": "INTEGER",
                            "description": "Number of customers to return (default: 10)"
                        },
                        "min_revenue": {
                            "type_": "NUMBER",
                            "description": "Minimum revenue threshold in Naira (default: 0)"
                        }
                    }
                }
            },
            {
                "name": "get_suspicious_transactions",
                "description": "Get suspicious transactions with risk scoring. Use when user asks about fraud, suspicious activity, or unusual transactions.",
                "parameters": {
                    "type_": "OBJECT",
                    "properties": {
                        "min_risk_score": {
                            "type_": "INTEGER",
                            "description": "Minimum risk score 0-100 (default: 50). Higher = more suspicious."
                        },
                        "limit": {
                            "type_": "INTEGER",
                            "description": "Max number of results (default: 20)"
                        }
                    }
                }
            },
            {
                "name": "get_revenue_trends",
                "description": "Get revenue trends over time. Use for questions about revenue patterns, trends, or performance over periods.",
                "parameters": {
                    "type_": "OBJECT",
                    "properties": {
                        "days_back": {
                            "type_": "INTEGER",
                            "description": "Number of days to look back (default: 30)"
                        },
                        "group_by": {
                            "type_": "STRING",
                            "description": "How to group results: day, week, or month (default: day)"
                        }
                    }
                }
            },
            {
                "name": "get_customer_cohorts",
                "description": "Segment customers by spending brackets (VIP, Premium, Regular, Occasional, One-time). Use for customer segmentation questions.",
                "parameters": {
                    "type_": "OBJECT",
                    "properties": {}
                }
            },
            # DuckDB macros (called via SQL)
            {
                "name": "execute_sql_query",
                "description": "Execute a SQL query on the transactions database. Use for custom queries, aggregations, or when no specific function matches. Available tables: transactions, entities. Available macros: get_top_customers(), get_suspicious_transactions(), get_daily_revenue(), get_revenue_by_category().",
                "parameters": {
                    "type_": "OBJECT",
                    "properties": {
                        "sql_query": {
                            "type_": "STRING",
                            "description": "The SQL query to execute. Must be valid DuckDB SQL."
                        }
                    },
                    "required": ["sql_query"]
                }
            }
        ]

    def execute_function(self, function_name, function_args):
        """Execute a function call from Gemini"""

        print(f"\n🔧 Executing: {function_name}({json.dumps(function_args, indent=2)})")

        try:
            # Python BI functions
            if function_name == "get_top_customers":
                limit = function_args.get("limit", 10)
                min_revenue = function_args.get("min_revenue", 0)
                result = self.bi.get_top_customers(limit, min_revenue)
                return {"success": True, "data": result, "type": "dataframe"}

            elif function_name == "get_suspicious_transactions":
                min_risk = function_args.get("min_risk_score", 50)
                limit = function_args.get("limit", 20)
                result = self.bi.get_suspicious_transactions(min_risk, limit)
                return {"success": True, "data": result, "type": "dataframe"}

            elif function_name == "get_revenue_trends":
                days_back = function_args.get("days_back", 30)
                group_by = function_args.get("group_by", "day")
                result = self.bi.get_revenue_trends(days_back, group_by)
                return {"success": True, "data": result, "type": "dataframe"}

            elif function_name == "get_customer_cohorts":
                result = self.bi.get_customer_cohorts()
                return {"success": True, "data": result, "type": "dataframe"}

            # SQL query execution
            elif function_name == "execute_sql_query":
                sql = function_args.get("sql_query", "")
                result = self.con.execute(sql).df()
                return {"success": True, "data": result, "type": "dataframe"}

            else:
                return {"success": False, "error": f"Unknown function: {function_name}"}

        except Exception as e:
            return {"success": False, "error": str(e)}

    def chat(self, user_question):
        """Process user question with function calling"""

        print(f"\n{'='*70}")
        print(f"PROCESSING: {user_question}")
        print(f"{'='*70}")

        # Add to conversation
        self.conversation.append({
            "role": "user",
            "parts": [user_question]
        })

        # System context
        system_instruction = f"""You are a business intelligence assistant for a Nigerian restaurant.

TODAY'S DATE: {self.today.strftime('%Y-%m-%d')}

DATABASE SCHEMA:
- transactions table: date, credit (income), debit (expenses), narration, category, balance, flags
- entities table: Entity_Name, Transaction_Count, Type

CRITICAL INSTRUCTIONS:
You MUST use the available tools to answer questions. DO NOT just describe what you will do - actually call the appropriate function.

AVAILABLE TOOLS - USE THESE:
1. get_top_customers(limit, min_revenue) - For customer rankings
2. get_suspicious_transactions(min_risk_score, limit) - For fraud detection
3. get_revenue_trends(days_back, group_by) - For time-based analysis
4. get_customer_cohorts() - For customer segmentation
5. execute_sql_query(sql_query) - For custom queries

IMPORTANT:
- When user asks about customers, IMMEDIATELY call get_top_customers()
- When user asks about fraud/suspicious, IMMEDIATELY call get_suspicious_transactions()
- When user asks about trends/revenue over time, IMMEDIATELY call get_revenue_trends()
- DO NOT say "let me fetch" or "I'll get that" - just call the function
- After receiving function results, provide a natural language answer

RESPONSE STYLE:
- Use Nigerian Naira (₦) with comma formatting
- Provide insights and key findings
- Be specific with numbers
- Make actionable recommendations"""

        try:
            # Create model with tools
            model = genai.GenerativeModel(
                model_name=self.model_name,
                tools=self.tools,
                system_instruction=system_instruction
            )

            # Generate response
            print("\n[1] Calling Gemini with available tools...")
            chat = model.start_chat(history=self.conversation[:-1])
            response = chat.send_message(
                user_question,
                generation_config=genai.types.GenerationConfig(
                    temperature=0.1,  # Lower temperature for more deterministic function calling
                )
            )

            print(f"\n[DEBUG] Response candidates: {len(response.candidates)}")
            if response.candidates:
                print(f"[DEBUG] Parts in response: {len(response.candidates[0].content.parts)}")

            # Check if Gemini wants to call a function
            if response.candidates[0].content.parts:
                first_part = response.candidates[0].content.parts[0]

                print(f"[DEBUG] First part type: {type(first_part)}")
                print(f"[DEBUG] Has function_call: {hasattr(first_part, 'function_call')}")
                if hasattr(first_part, 'text'):
                    print(f"[DEBUG] Has text: True")
                if hasattr(first_part, 'function_call'):
                    print(f"[DEBUG] function_call value: {first_part.function_call}")

                # Function call
                if hasattr(first_part, 'function_call') and first_part.function_call:
                    function_call = first_part.function_call
                    function_name = function_call.name
                    function_args = dict(function_call.args)

                    print(f"\n[2] Gemini chose to call: {function_name}")

                    # Execute the function
                    result = self.execute_function(function_name, function_args)

                    if result["success"]:
                        df = result["data"]
                        print(f"\n[3] Function returned {len(df)} rows")

                        # Show preview
                        if len(df) <= 10:
                            print(f"\nData preview:\n{df.to_string(index=False)}")
                        else:
                            print(f"\nData preview (first 10):\n{df.head(10).to_string(index=False)}")

                        # Send function result back to Gemini for natural language response
                        print("\n[4] Generating natural language response...")

                        # Convert DataFrame to readable format
                        data_summary = df.to_string(index=False)

                        # Continue conversation with function result
                        function_response = genai.protos.Part(
                            function_response=genai.protos.FunctionResponse(
                                name=function_name,
                                response={"result": data_summary}
                            )
                        )

                        response = chat.send_message(function_response)
                        answer = response.text

                    else:
                        answer = f"I encountered an error: {result['error']}"

                # Text response (no function call)
                elif hasattr(first_part, 'text'):
                    answer = first_part.text
                else:
                    answer = "I'm not sure how to respond to that."

            else:
                answer = "I couldn't process that question."

            # Add to conversation
            self.conversation.append({
                "role": "model",
                "parts": [answer]
            })

            return answer

        except Exception as e:
            error_msg = f"Error: {str(e)}"
            print(f"\n❌ {error_msg}")
            import traceback
            traceback.print_exc()
            return error_msg

    def run_interactive(self):
        """Run interactive chat session"""

        print("\n" + "="*70)
        print("🍽️  RESTAURANT BI CHAT - ENHANCED WITH FUNCTION CALLING")
        print("="*70)
        print("\nAsk me anything about your restaurant business!")
        print("\nExample questions:")
        print("  • Who are my top 20 customers?")
        print("  • Show me suspicious transactions")
        print("  • What's my revenue trend for the last month?")
        print("  • Segment my customers by spending")
        print("  • Show me revenue by category")
        print("  • What were my 5 best days?")
        print("\nType 'exit' or 'quit' to end")
        print("="*70 + "\n")

        while True:
            try:
                user_input = input("\nYou: ").strip()

                if not user_input:
                    continue

                if user_input.lower() in ['exit', 'quit', 'q']:
                    print("\n👋 Thanks for using Restaurant BI Chat!")
                    break

                # Get answer
                answer = self.chat(user_input)

                # Display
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

    def close(self):
        """Clean up"""
        # bi.con is the same as self.con, so only close once
        self.con.close()


def main():
    """Main entry point"""
    import sys

    bot = EnhancedChatBot()

    # Single question mode
    if len(sys.argv) > 1:
        question = ' '.join(sys.argv[1:])
        answer = bot.chat(question)
        print(f"\n{'='*70}")
        print("ANSWER:")
        print(f"{'='*70}")
        print(f"\n{answer}\n")
        bot.close()
    else:
        # Interactive mode
        try:
            bot.run_interactive()
        finally:
            bot.close()


if __name__ == "__main__":
    main()
