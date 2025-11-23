#!/usr/bin/env python3
"""
Function Usage Logger
Tracks which questions use fallback SQL vs dedicated functions
Helps admin identify frequently asked questions that need dedicated functions
"""

import json
import os
from datetime import datetime
from collections import Counter

class FunctionLogger:
    """Log function usage and identify missing functions"""

    def __init__(self, log_file='data/function_usage.jsonl'):
        self.log_file = log_file
        os.makedirs(os.path.dirname(log_file), exist_ok=True)

    def log_query(self, user_question, function_used, function_args, success, result_count=None):
        """Log each query"""

        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'question': user_question,
            'function_used': function_used,
            'function_args': function_args,
            'success': success,
            'result_count': result_count,
            'is_fallback': function_used == 'execute_sql_query'
        }

        # Append to log file
        with open(self.log_file, 'a') as f:
            f.write(json.dumps(log_entry) + '\n')

    def analyze_patterns(self):
        """Analyze usage patterns to identify missing functions"""

        if not os.path.exists(self.log_file):
            return {
                'total_queries': 0,
                'fallback_count': 0,
                'function_counts': {},
                'suggestions': []
            }

        # Read all log entries
        entries = []
        with open(self.log_file, 'r') as f:
            for line in f:
                if line.strip():
                    entries.append(json.loads(line))

        total_queries = len(entries)
        fallback_queries = [e for e in entries if e.get('is_fallback')]
        fallback_count = len(fallback_queries)

        # Count function usage
        function_usage = Counter(e['function_used'] for e in entries)

        # Analyze fallback queries for patterns
        suggestions = self._generate_function_suggestions(fallback_queries)

        return {
            'total_queries': total_queries,
            'fallback_count': fallback_count,
            'fallback_percentage': (fallback_count / total_queries * 100) if total_queries > 0 else 0,
            'function_counts': dict(function_usage),
            'recent_fallbacks': fallback_queries[-10:],  # Last 10 fallback queries
            'suggestions': suggestions
        }

    def _generate_function_suggestions(self, fallback_queries):
        """Analyze fallback queries and suggest new functions"""

        suggestions = []

        # Group similar queries
        query_patterns = {}
        for entry in fallback_queries:
            question = entry['question'].lower()

            # Detect patterns
            if 'sunday' in question or 'saturday' in question or 'weekend' in question:
                pattern = 'weekend_analysis'
            elif 'hour' in question or 'time' in question:
                pattern = 'hourly_analysis'
            elif 'category' in question and 'compare' in question:
                pattern = 'category_comparison'
            elif 'growth' in question or 'trend' in question:
                pattern = 'growth_analysis'
            elif 'average' in question or 'avg' in question:
                pattern = 'average_calculations'
            else:
                pattern = 'other'

            if pattern not in query_patterns:
                query_patterns[pattern] = []
            query_patterns[pattern].append(entry)

        # Generate suggestions for frequent patterns
        for pattern, queries in query_patterns.items():
            if len(queries) >= 3 and pattern != 'other':  # 3+ similar queries
                suggestions.append({
                    'pattern': pattern,
                    'frequency': len(queries),
                    'example_questions': [q['question'] for q in queries[:3]],
                    'recommendation': f"Create dedicated function for {pattern.replace('_', ' ')}"
                })

        return sorted(suggestions, key=lambda x: x['frequency'], reverse=True)

    def generate_admin_report(self):
        """Generate admin report with function suggestions"""

        analysis = self.analyze_patterns()

        print("\n" + "="*70)
        print("FUNCTION USAGE ANALYSIS - ADMIN REPORT")
        print("="*70)

        print(f"\nTotal Queries: {analysis['total_queries']}")
        print(f"Fallback Queries: {analysis['fallback_count']} ({analysis['fallback_percentage']:.1f}%)")

        print("\n" + "-"*70)
        print("FUNCTION USAGE BREAKDOWN:")
        print("-"*70)
        for func, count in sorted(analysis['function_counts'].items(), key=lambda x: x[1], reverse=True):
            percentage = (count / analysis['total_queries'] * 100) if analysis['total_queries'] > 0 else 0
            indicator = "⚠️ FALLBACK" if func == 'execute_sql_query' else "✓"
            print(f"{indicator} {func}: {count} ({percentage:.1f}%)")

        if analysis['suggestions']:
            print("\n" + "-"*70)
            print("SUGGESTED NEW FUNCTIONS:")
            print("-"*70)
            for i, suggestion in enumerate(analysis['suggestions'], 1):
                print(f"\n{i}. {suggestion['pattern'].upper()}")
                print(f"   Frequency: {suggestion['frequency']} queries")
                print(f"   Examples:")
                for example in suggestion['example_questions']:
                    print(f"     - {example}")
                print(f"   Recommendation: {suggestion['recommendation']}")

        if analysis.get('recent_fallbacks'):
            print("\n" + "-"*70)
            print("RECENT FALLBACK QUERIES:")
            print("-"*70)
            for entry in analysis['recent_fallbacks'][-5:]:
                print(f"\n  Question: {entry['question']}")
                print(f"  Time: {entry['timestamp']}")
                if 'function_args' in entry and 'sql_query' in entry['function_args']:
                    sql = entry['function_args']['sql_query']
                    # Truncate long SQL
                    sql_preview = sql[:100] + "..." if len(sql) > 100 else sql
                    print(f"  SQL: {sql_preview}")

        print("\n" + "="*70)

        # Save to file
        report_file = 'data/function_analysis_report.json'
        with open(report_file, 'w') as f:
            json.dump(analysis, f, indent=2)
        print(f"\nDetailed report saved to: {report_file}")


# Example usage
if __name__ == "__main__":
    logger = FunctionLogger()

    # Simulate some logged queries
    logger.log_query("Show me top customers", "get_top_customers", {"limit": 10}, True, 10)
    logger.log_query("What's my revenue on Sundays?", "execute_sql_query",
                    {"sql_query": "SELECT SUM(credit) FROM transactions WHERE DAYNAME(date)='Sunday'"},
                    True, 1)
    logger.log_query("Revenue by hour of day", "execute_sql_query",
                    {"sql_query": "SELECT HOUR(date), SUM(credit) FROM transactions GROUP BY HOUR(date)"},
                    True, 24)
    logger.log_query("Suspicious transactions", "get_suspicious_transactions", {"min_risk_score": 50}, True, 15)

    # Generate report
    logger.generate_admin_report()
