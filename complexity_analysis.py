#!/usr/bin/env python3
"""
ARAFIS Transaction Complexity Analysis
Advanced analytical techniques to uncover hidden patterns and anomalies

Includes:
- Benford's Law analysis (fraud detection)
- Entropy analysis (pattern randomness)
- Network complexity (transaction graph)
- Time series complexity
- Distribution analysis
- Zipf's law analysis

Usage: python complexity_analysis.py <path_to_ALL_TRANSACTIONS_categorized.csv>
"""

import pandas as pd
import numpy as np
from datetime import datetime
import sys
from pathlib import Path
import re
from collections import Counter
from scipy import stats
from scipy.stats import entropy, ks_2samp
import warnings
warnings.filterwarnings('ignore')

def format_currency(amount):
    """Format amount as Nigerian Naira"""
    return f"₦{amount:,.2f}"

def extract_entity_name(narration):
    """Extract entity name from transaction narration"""
    patterns = [
        r'from\s+([A-Z][A-Z\s\-\.]+?)(?:\s+AP_TRSF|\s+MIT|\s*$)',
        r'FROM\s+([A-Z][A-Z\s\-\.]+?)(?:\s+AP_TRSF|\s+MIT|\s*$)',
        r'Transfer from\s+([A-Z][A-Z\s\-\.]+?)(?=\s+AP_TRSF|\s*$)',
    ]

    for pattern in patterns:
        match = re.search(pattern, str(narration))
        if match:
            name = match.group(1).strip()
            if len(name) > 5:
                return name
    return "UNKNOWN"

def benfords_law_analysis(df):
    """
    Benford's Law Analysis - First digit distribution
    Natural data follows Benford's Law; fraudulent data often violates it
    """
    print("\n" + "="*70)
    print("BENFORD'S LAW ANALYSIS (Fraud Detection)")
    print("="*70)

    # Expected Benford's Law distribution
    benford_expected = {
        '1': 30.1, '2': 17.6, '3': 12.5, '4': 9.7, '5': 7.9,
        '6': 6.7, '7': 5.8, '8': 5.1, '9': 4.6
    }

    results = {}

    # Analyze different transaction types
    for txn_type, label in [('credit', 'Incoming'), ('debit', 'Outgoing')]:
        amounts = df[df[txn_type] > 0][txn_type]

        if len(amounts) == 0:
            continue

        # Extract first digits
        first_digits = amounts.apply(lambda x: str(int(x))[0])
        digit_counts = first_digits.value_counts()
        digit_pct = (digit_counts / len(first_digits) * 100).to_dict()

        print(f"\n{label} Transactions (n={len(amounts):,}):")
        print(f"{'Digit':<8} {'Expected':>10} {'Observed':>10} {'Difference':>12} {'Status'}")
        print("-" * 60)

        chi_square = 0
        max_deviation = 0

        for digit in '123456789':
            expected = benford_expected[digit]
            observed = digit_pct.get(digit, 0)
            diff = observed - expected
            max_deviation = max(max_deviation, abs(diff))

            # Chi-square contribution
            if expected > 0:
                chi_square += ((observed - expected) ** 2) / expected

            status = "✓" if abs(diff) < 5 else "⚠" if abs(diff) < 10 else "🔴"

            print(f"{digit:<8} {expected:>9.1f}% {observed:>9.1f}% {diff:>+11.1f}% {status:>8}")

        # Chi-square test (8 degrees of freedom, significance level 0.05)
        critical_value = 15.51  # Chi-square critical value for df=8, alpha=0.05

        print(f"\nChi-Square Statistic: {chi_square:.2f}")
        print(f"Critical Value (α=0.05): {critical_value:.2f}")
        print(f"Maximum Deviation: {max_deviation:.2f}%")

        if chi_square > critical_value:
            print(f"⚠️  ALERT: Significant deviation from Benford's Law (χ² = {chi_square:.2f})")
            print(f"   Possible indication of data manipulation or non-natural patterns")
            results[label] = 'SUSPICIOUS'
        else:
            print(f"✓ Follows Benford's Law (χ² = {chi_square:.2f})")
            results[label] = 'NORMAL'

        # Additional checks
        if max_deviation > 10:
            print(f"⚠️  WARNING: Maximum deviation {max_deviation:.1f}% exceeds threshold")
            print(f"   Digits with high deviation may indicate specific manipulation")

    return results

def entropy_analysis(df):
    """
    Shannon Entropy Analysis - Measure transaction pattern randomness
    High entropy = unpredictable, random patterns
    Low entropy = predictable, regular patterns
    """
    print("\n" + "="*70)
    print("ENTROPY ANALYSIS (Pattern Randomness)")
    print("="*70)

    df['datetime'] = pd.to_datetime(df['date'])
    df['hour'] = df['datetime'].dt.hour
    df['day_of_week'] = df['datetime'].dt.dayofweek

    analyses = []

    # 1. Amount entropy
    print("\n1. TRANSACTION AMOUNT ENTROPY")
    for txn_type, label in [('credit', 'Incoming'), ('debit', 'Outgoing')]:
        amounts = df[df[txn_type] > 0][txn_type]

        if len(amounts) == 0:
            continue

        # Discretize amounts into bins
        bins = 20
        hist, _ = np.histogram(amounts, bins=bins)
        hist = hist / hist.sum()  # Normalize

        # Calculate entropy
        ent = entropy(hist[hist > 0], base=2)
        max_entropy = np.log2(bins)
        normalized_entropy = ent / max_entropy

        print(f"\n{label}:")
        print(f"  Entropy: {ent:.3f} bits")
        print(f"  Max possible: {max_entropy:.3f} bits")
        print(f"  Normalized: {normalized_entropy:.3f} (0=predictable, 1=random)")

        if normalized_entropy < 0.3:
            print(f"  ⚠️  LOW ENTROPY: Highly predictable amounts (potential pattern)")
        elif normalized_entropy > 0.8:
            print(f"  ✓ HIGH ENTROPY: Natural variation in amounts")
        else:
            print(f"  ✓ MODERATE ENTROPY: Some patterns present")

        analyses.append({
            'type': f'{label} Amount',
            'entropy': ent,
            'normalized': normalized_entropy
        })

    # 2. Time-based entropy
    print("\n2. TEMPORAL ENTROPY")

    # Hour entropy
    hour_dist = df['hour'].value_counts(normalize=True)
    hour_entropy = entropy(hour_dist, base=2)
    max_hour_entropy = np.log2(24)

    print(f"\nHourly Distribution:")
    print(f"  Entropy: {hour_entropy:.3f} bits")
    print(f"  Max possible: {max_hour_entropy:.3f} bits")
    print(f"  Normalized: {hour_entropy/max_hour_entropy:.3f}")

    if hour_entropy / max_hour_entropy < 0.5:
        print(f"  ⚠️  Transactions concentrated in specific hours")
    else:
        print(f"  ✓ Transactions spread across multiple hours")

    # Day of week entropy
    dow_dist = df['day_of_week'].value_counts(normalize=True)
    dow_entropy = entropy(dow_dist, base=2)
    max_dow_entropy = np.log2(7)

    print(f"\nDay of Week Distribution:")
    print(f"  Entropy: {dow_entropy:.3f} bits")
    print(f"  Max possible: {max_dow_entropy:.3f} bits")
    print(f"  Normalized: {dow_entropy/max_dow_entropy:.3f}")

    # 3. Category entropy
    print("\n3. CATEGORY ENTROPY")
    cat_dist = df['category'].value_counts(normalize=True)
    cat_entropy = entropy(cat_dist, base=2)
    max_cat_entropy = np.log2(len(cat_dist))

    print(f"  Entropy: {cat_entropy:.3f} bits")
    print(f"  Max possible: {max_cat_entropy:.3f} bits")
    print(f"  Normalized: {cat_entropy/max_cat_entropy:.3f}")

    if cat_entropy / max_cat_entropy < 0.5:
        print(f"  ⚠️  Transactions heavily concentrated in few categories")
        print(f"  Top 3 categories:")
        for cat, pct in cat_dist.head(3).items():
            print(f"    - {cat}: {pct*100:.1f}%")

    return analyses

def zipf_analysis(df):
    """
    Zipf's Law Analysis - Frequency distribution of entities
    Natural language and many natural phenomena follow Zipf's law
    """
    print("\n" + "="*70)
    print("ZIPF'S LAW ANALYSIS (Entity Frequency Distribution)")
    print("="*70)

    # Extract entities
    df['entity'] = df['narration'].apply(extract_entity_name)

    # Analyze customer transactions
    customer_txns = df[df['category'].isin(['CUSTOMER_PAYMENT', 'AUTOMATED_FUNDING'])].copy()
    entity_counts = customer_txns['entity'].value_counts()

    if len(entity_counts) < 10:
        print("\nInsufficient data for Zipf's law analysis")
        return

    print(f"\nAnalyzing {len(entity_counts)} unique entities")
    print(f"Total transactions: {entity_counts.sum()}")

    # Calculate expected Zipf distribution
    ranks = np.arange(1, len(entity_counts) + 1)
    zipf_expected = entity_counts.iloc[0] / ranks

    # Calculate fit
    actual_log = np.log10(entity_counts.values[:min(50, len(entity_counts))])
    expected_log = np.log10(zipf_expected[:min(50, len(zipf_expected))])

    correlation = np.corrcoef(actual_log, expected_log)[0, 1]

    print(f"\nZipf's Law Correlation: {correlation:.4f}")

    if correlation > 0.95:
        print("✓ Strong adherence to Zipf's Law (natural distribution)")
    elif correlation > 0.85:
        print("✓ Moderate adherence to Zipf's Law")
    else:
        print("⚠️  Weak adherence - unusual entity distribution pattern")

    # Show top entities
    print(f"\nTop 10 Most Frequent Entities:")
    for rank, (entity, count) in enumerate(entity_counts.head(10).items(), 1):
        expected = zipf_expected[rank-1]
        ratio = count / expected if expected > 0 else 0
        status = "✓" if 0.5 < ratio < 2.0 else "⚠️"
        print(f"  {rank:>2}. {entity[:35]:<35} {count:>4} txns (exp: {expected:>5.1f}) {status}")

def round_number_analysis(df):
    """
    Round Number Analysis - Detect suspicious round amounts
    Natural transactions rarely end in exact thousands
    """
    print("\n" + "="*70)
    print("ROUND NUMBER ANALYSIS (Manipulation Detection)")
    print("="*70)

    for txn_type, label in [('credit', 'Incoming'), ('debit', 'Outgoing')]:
        amounts = df[df[txn_type] > 0][txn_type]

        if len(amounts) == 0:
            continue

        print(f"\n{label} Transactions (n={len(amounts):,}):")

        # Check various rounding levels
        round_levels = [
            (100000, '₦100K'),
            (50000, '₦50K'),
            (10000, '₦10K'),
            (5000, '₦5K'),
            (1000, '₦1K'),
            (100, '₦100')
        ]

        for divisor, label_round in round_levels:
            round_count = (amounts % divisor == 0).sum()
            round_pct = (round_count / len(amounts) * 100)

            # Expected percentage for random data
            expected_pct = (1.0 / divisor * 100) if divisor <= 1000 else (10.0 / divisor * 100)

            status = "✓"
            if round_pct > expected_pct * 5:  # 5x more than expected
                status = "⚠️"
            elif round_pct > expected_pct * 10:  # 10x more than expected
                status = "🔴"

            print(f"  {label_round} multiples: {round_count:>4} ({round_pct:>5.1f}%) {status}")

            if round_pct > expected_pct * 5 and divisor >= 10000:
                print(f"    ⚠️  Unusually high percentage of {label_round} multiples")
                print(f"    Expected: ~{expected_pct:.2f}%, Observed: {round_pct:.1f}%")

                # Show examples
                round_amts = amounts[amounts % divisor == 0].head(5)
                print(f"    Examples: {', '.join([format_currency(x) for x in round_amts])}")

def digit_frequency_analysis(df):
    """
    Last Digit Analysis - Detect artificial patterns
    Natural amounts should have uniform last digit distribution
    """
    print("\n" + "="*70)
    print("LAST DIGIT FREQUENCY ANALYSIS")
    print("="*70)

    for txn_type, label in [('credit', 'Incoming'), ('debit', 'Outgoing')]:
        amounts = df[df[txn_type] > 0][txn_type]

        if len(amounts) == 0:
            continue

        print(f"\n{label} Transactions:")

        # Extract last digits (ones place)
        last_digits = amounts.apply(lambda x: int(x) % 10)
        digit_counts = last_digits.value_counts().sort_index()

        # Expected uniform distribution
        expected_pct = 10.0

        print(f"{'Digit':<8} {'Count':>8} {'Percentage':>12} {'Status'}")
        print("-" * 45)

        chi_square = 0
        for digit in range(10):
            count = digit_counts.get(digit, 0)
            pct = (count / len(amounts) * 100)
            expected_count = len(amounts) * 0.1

            chi_square += ((count - expected_count) ** 2) / expected_count

            diff = abs(pct - expected_pct)
            status = "✓" if diff < 3 else "⚠️" if diff < 6 else "🔴"

            print(f"{digit:<8} {count:>8} {pct:>11.1f}% {status:>8}")

        # Chi-square test
        critical_value = 16.92  # df=9, alpha=0.05

        print(f"\nChi-Square Statistic: {chi_square:.2f}")
        print(f"Critical Value (α=0.05): {critical_value:.2f}")

        if chi_square > critical_value:
            print(f"⚠️  ALERT: Non-uniform last digit distribution")
            print(f"   May indicate artificial or manipulated amounts")
        else:
            print(f"✓ Last digits follow uniform distribution")

def coefficient_of_variation_analysis(df):
    """
    Coefficient of Variation Analysis - Measure relative variability
    Helps identify categories with unusual consistency or variability
    """
    print("\n" + "="*70)
    print("COEFFICIENT OF VARIATION ANALYSIS")
    print("="*70)

    print("\nVariability by Transaction Category:")
    print(f"{'Category':<30} {'Mean':>15} {'Std Dev':>15} {'CV':>10} {'Status'}")
    print("-" * 75)

    # Analyze by category
    for category in df['category'].unique():
        cat_data = df[df['category'] == category]

        # Get amounts (credit or debit depending on category)
        if cat_data['credit'].sum() > cat_data['debit'].sum():
            amounts = cat_data[cat_data['credit'] > 0]['credit']
        else:
            amounts = cat_data[cat_data['debit'] > 0]['debit']

        if len(amounts) < 3:
            continue

        mean_amt = amounts.mean()
        std_amt = amounts.std()
        cv = (std_amt / mean_amt) if mean_amt > 0 else 0

        # Interpret CV
        if cv < 0.3:
            status = "⚠️ LOW (Very consistent)"
        elif cv < 0.7:
            status = "✓ MODERATE"
        elif cv < 1.5:
            status = "✓ HIGH (Variable)"
        else:
            status = "⚠️ VERY HIGH"

        print(f"{category[:30]:<30} {format_currency(mean_amt):>15} {format_currency(std_amt):>15} {cv:>9.2f} {status}")

    print("\nInterpretation:")
    print("  CV < 0.3: Highly consistent amounts (may indicate fixed rates/salaries)")
    print("  CV 0.3-1.5: Normal variation")
    print("  CV > 1.5: High variability (may indicate mixed transaction types)")

def time_series_complexity(df):
    """
    Time Series Complexity Analysis - Detect patterns over time
    """
    print("\n" + "="*70)
    print("TIME SERIES COMPLEXITY ANALYSIS")
    print("="*70)

    df['datetime'] = pd.to_datetime(df['date'])
    df = df.sort_values('datetime')

    # Daily aggregation
    daily_credits = df.groupby(df['datetime'].dt.date)['credit'].sum()
    daily_debits = df.groupby(df['datetime'].dt.date)['debit'].sum()

    print("\n1. AUTOCORRELATION ANALYSIS")

    for series, label in [(daily_credits, 'Daily Incoming'), (daily_debits, 'Daily Outgoing')]:
        if len(series) < 7:
            continue

        # Calculate autocorrelation at lag 1 (day-to-day)
        autocorr_1 = series.autocorr(lag=1)

        # Calculate autocorrelation at lag 7 (week-to-week)
        autocorr_7 = series.autocorr(lag=7) if len(series) >= 14 else None

        print(f"\n{label}:")
        print(f"  Lag-1 autocorrelation: {autocorr_1:.3f}")

        if abs(autocorr_1) > 0.7:
            print(f"    ⚠️  Strong day-to-day correlation (highly predictable)")
        elif abs(autocorr_1) > 0.3:
            print(f"    ✓ Moderate day-to-day correlation")
        else:
            print(f"    ✓ Weak day-to-day correlation (more random)")

        if autocorr_7 is not None:
            print(f"  Lag-7 autocorrelation: {autocorr_7:.3f}")
            if abs(autocorr_7) > 0.5:
                print(f"    ⚠️  Strong weekly pattern detected")

    # 2. Trend analysis
    print("\n2. TREND ANALYSIS")

    for series, label in [(daily_credits, 'Incoming'), (daily_debits, 'Outgoing')]:
        if len(series) < 7:
            continue

        # Linear trend
        x = np.arange(len(series))
        y = series.values
        slope, intercept, r_value, p_value, std_err = stats.linregress(x, y)

        trend_pct = (slope * len(series) / series.mean() * 100) if series.mean() > 0 else 0

        print(f"\n{label}:")
        print(f"  Daily trend: {format_currency(slope)}/day")
        print(f"  Trend strength (R²): {r_value**2:.3f}")
        print(f"  Total trend: {trend_pct:+.1f}% over period")

        if abs(trend_pct) > 50:
            direction = "increasing" if trend_pct > 0 else "decreasing"
            print(f"    ⚠️  Strong {direction} trend detected")

def main():
    if len(sys.argv) < 2:
        print("Usage: python complexity_analysis.py <path_to_ALL_TRANSACTIONS_categorized.csv>")
        sys.exit(1)

    input_csv = sys.argv[1]

    print("="*70)
    print("ARAFIS TRANSACTION COMPLEXITY ANALYSIS")
    print("="*70)
    print(f"\nLoading transaction data from {Path(input_csv).name}...")

    df = pd.read_csv(input_csv)
    print(f"✓ Loaded {len(df):,} transactions")

    # Add amount column for convenience
    df['amount'] = df['credit'] + df['debit']

    print("\nPerforming multi-dimensional complexity analysis...")
    print("This will take 1-2 minutes...")

    # Run all analyses
    benford_results = benfords_law_analysis(df)
    entropy_results = entropy_analysis(df)
    zipf_analysis(df)
    round_number_analysis(df)
    digit_frequency_analysis(df)
    coefficient_of_variation_analysis(df)
    time_series_complexity(df)

    # Summary
    print("\n" + "="*70)
    print("COMPLEXITY ANALYSIS SUMMARY")
    print("="*70)

    print("\nKey Findings:")

    # Benford's Law
    suspicious_count = sum(1 for v in benford_results.values() if v == 'SUSPICIOUS')
    if suspicious_count > 0:
        print(f"  ⚠️  {suspicious_count} transaction type(s) violate Benford's Law")
        print(f"     (Possible indication of data manipulation)")
    else:
        print(f"  ✓ All transaction types follow Benford's Law")

    print("\nComplexity analysis reveals:")
    print("  • Natural vs. artificial pattern detection")
    print("  • Transaction predictability and randomness")
    print("  • Entity distribution characteristics")
    print("  • Temporal patterns and trends")
    print("  • Potential fraud indicators")

    print("\nUse these insights to:")
    print("  1. Identify unusual transaction patterns")
    print("  2. Detect potential fraud or manipulation")
    print("  3. Understand business transaction dynamics")
    print("  4. Improve forecasting and planning")

if __name__ == '__main__':
    main()
