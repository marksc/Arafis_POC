#!/usr/bin/env python3
"""
Dynamic Function Creator (Advanced)
Uses AI to generate new Python functions on-the-fly when needed
⚠️ USE WITH CAUTION - Security implications!
"""

import os
from dotenv import load_dotenv
import google.generativeai as genai
import ast
import hashlib
from datetime import datetime

load_dotenv('.env.local')

class DynamicFunctionCreator:
    """Creates new analysis functions on demand using AI"""

    def __init__(self, storage_dir='data/generated_functions'):
        self.storage_dir = storage_dir
        os.makedirs(storage_dir, exist_ok=True)

        # Configure Gemini
        api_key = os.getenv('GEMINI_API_KEY')
        if not api_key:
            raise ValueError("GEMINI_API_KEY not found")

        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel('gemini-2.5-flash')

    def create_function(self, user_question, example_sql=None):
        """
        Generate a Python function for a specific use case

        Args:
            user_question: The question user asked
            example_sql: Optional SQL that was generated as fallback

        Returns:
            dict with function code, name, description
        """

        prompt = f"""You are an expert Python developer creating reusable business intelligence functions.

USER QUESTION: "{user_question}"
{f'FALLBACK SQL GENERATED: {example_sql}' if example_sql else ''}

TASK:
Create a Python function that answers this type of question.

REQUIREMENTS:
1. Function should work with DuckDB connection (self.con)
2. Return a pandas DataFrame
3. Include proper error handling
4. Add docstring with description and parameters
5. Make it reusable (parameterize the question)
6. Follow this template:

```python
def function_name(self, param1, param2=default):
    \"\"\"
    Brief description

    Args:
        param1: Description
        param2: Description (default: value)

    Returns:
        DataFrame with results
    \"\"\"
    sql = \"\"\"
    SELECT ...
    FROM transactions
    WHERE ...
    \"\"\"

    return self.con.execute(sql).df()
```

IMPORTANT:
- Function name should be descriptive (snake_case)
- Only use safe SQL queries (no DROP, DELETE, UPDATE)
- Return DataFrame, not raw results
- Include parameter validation

Generate ONLY the function code, no explanation.
```python
[YOUR CODE HERE]
```
"""

        try:
            response = self.model.generate_content(prompt)
            code = response.text.strip()

            # Extract code from markdown
            if '```python' in code:
                code = code.split('```python')[1].split('```')[0].strip()
            elif '```' in code:
                code = code.split('```')[1].strip()

            # Validate syntax
            try:
                ast.parse(code)
            except SyntaxError as e:
                return {
                    'success': False,
                    'error': f'Generated code has syntax error: {e}'
                }

            # Extract function name and docstring
            tree = ast.parse(code)
            if not tree.body or not isinstance(tree.body[0], ast.FunctionDef):
                return {
                    'success': False,
                    'error': 'Generated code is not a valid function'
                }

            func_def = tree.body[0]
            function_name = func_def.name
            docstring = ast.get_docstring(func_def) or "Auto-generated function"

            # Save to file
            function_hash = hashlib.md5(code.encode()).hexdigest()[:8]
            filename = f"{function_name}_{function_hash}.py"
            filepath = os.path.join(self.storage_dir, filename)

            with open(filepath, 'w') as f:
                f.write(f"# Auto-generated: {datetime.now().isoformat()}\n")
                f.write(f"# Question: {user_question}\n\n")
                f.write(code)

            return {
                'success': True,
                'function_name': function_name,
                'code': code,
                'description': docstring,
                'filepath': filepath,
                'hash': function_hash
            }

        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }

    def validate_function(self, code):
        """
        Validate generated function for safety

        Returns:
            (is_safe, issues)
        """
        issues = []

        # Check for dangerous operations
        dangerous_keywords = [
            'DROP', 'DELETE', 'UPDATE', 'INSERT', 'ALTER',
            'exec(', 'eval(', '__import__', 'open(',
            'os.system', 'subprocess', 'shutil.rmtree'
        ]

        code_upper = code.upper()
        for keyword in dangerous_keywords:
            if keyword.upper() in code_upper:
                issues.append(f"Dangerous keyword found: {keyword}")

        # Check that it only has SELECT queries
        if 'SELECT' not in code_upper and 'DESCRIBE' not in code_upper:
            issues.append("Function doesn't appear to query data")

        # Must return DataFrame
        if '.df()' not in code:
            issues.append("Function doesn't return DataFrame")

        is_safe = len(issues) == 0
        return is_safe, issues

    def suggest_function_metadata(self, function_name, description):
        """Generate tool metadata for Gemini function calling"""

        prompt = f"""Create a function calling metadata for this function:

Function name: {function_name}
Description: {description}

Generate a JSON object with this structure:
{{
    "name": "function_name",
    "description": "Clear description of what the function does",
    "parameters": {{
        "type": "object",
        "properties": {{
            "param_name": {{
                "type": "integer|string|number",
                "description": "What this parameter means"
            }}
        }},
        "required": ["param1"]
    }}
}}

Return ONLY valid JSON.
"""

        try:
            response = self.model.generate_content(prompt)
            import json
            metadata = json.loads(response.text.strip())
            return metadata
        except:
            # Fallback metadata
            return {
                "name": function_name,
                "description": description,
                "parameters": {
                    "type": "object",
                    "properties": {}
                }
            }


# Example usage
if __name__ == "__main__":
    creator = DynamicFunctionCreator()

    # Test: Create function for a new question
    result = creator.create_function(
        user_question="What's my revenue on weekends vs weekdays?",
        example_sql="SELECT CASE WHEN DAYOFWEEK(date) IN (0,6) THEN 'Weekend' ELSE 'Weekday' END as period, SUM(credit) FROM transactions GROUP BY period"
    )

    if result['success']:
        print("✓ Function created successfully!")
        print(f"\nFunction name: {result['function_name']}")
        print(f"Description: {result['description']}")
        print(f"Saved to: {result['filepath']}")
        print(f"\nCode:\n{result['code']}")

        # Validate
        is_safe, issues = creator.validate_function(result['code'])
        if is_safe:
            print("\n✓ Function passed safety validation")
        else:
            print("\n⚠️ Safety issues found:")
            for issue in issues:
                print(f"  - {issue}")

        # Generate metadata
        metadata = creator.suggest_function_metadata(
            result['function_name'],
            result['description']
        )
        print(f"\nSuggested tool metadata:")
        import json
        print(json.dumps(metadata, indent=2))

    else:
        print(f"✗ Failed to create function: {result['error']}")
