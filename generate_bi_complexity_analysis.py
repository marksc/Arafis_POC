#!/usr/bin/env python3
"""
Business Intelligence Complexity Analysis
Uses mathematical complexity measures to reveal business insights
"""

import pandas as pd
import numpy as np
from collections import Counter
from datetime import datetime
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import matplotlib.patches as mpatches
import seaborn as sns
from scipy import stats

# Set style
plt.style.use('seaborn-v0_8-darkgrid')
sns.set_palette("husl")

def load_data():
    """Load transaction data"""
    print("Loading transaction data...")
    df = pd.read_csv('statements/ALL_TRANSACTIONS_categorized.csv')

    # Parse dates
    df['date'] = pd.to_datetime(df['date'])
    df['hour'] = df['date'].dt.hour
    df['day_of_week'] = df['date'].dt.dayofweek
    df['week'] = df['date'].dt.isocalendar().week
    df['month'] = df['date'].dt.month

    return df

def calculate_benford_bi(df):
    """Benford's Law for pricing strategy analysis"""
    incoming = df[df['credit'] > 0]['credit']

    # Get first digits
    first_digits = [str(int(x))[0] for x in incoming if x > 0]
    digit_counts = Counter(first_digits)
    total = sum(digit_counts.values())

    distribution = {d: (digit_counts.get(d, 0) / total * 100) for d in '123456789'}

    # Expected Benford distribution
    benford_expected = {
        '1': 30.1, '2': 17.6, '3': 12.5, '4': 9.7, '5': 7.9,
        '6': 6.7, '7': 5.8, '8': 5.1, '9': 4.6
    }

    # Chi-square test
    observed = [distribution[d] for d in '123456789']
    expected = [benford_expected[d] for d in '123456789']
    chi_square = sum((o - e) ** 2 / e for o, e in zip(observed, expected))

    # Business interpretation
    if chi_square < 15.51:  # Critical value at α=0.05
        interpretation = "ORGANIC PRICING"
        insight = "Revenue shows natural distribution - diverse pricing, organic growth"
        color = '#27AE60'
    else:
        interpretation = "STRUCTURED PRICING"
        insight = "Revenue shows non-natural patterns - likely fixed tiers, packages, or standardized pricing"
        color = '#E67E22'

    return {
        'distribution': distribution,
        'expected': benford_expected,
        'chi_square': chi_square,
        'interpretation': interpretation,
        'insight': insight,
        'color': color
    }

def calculate_entropy_bi(df):
    """Entropy analysis for revenue predictability"""

    # Amount entropy (incoming)
    incoming = df[df['credit'] > 0]['credit']
    amount_bins = pd.cut(incoming, bins=50)
    amount_probs = amount_bins.value_counts(normalize=True)
    amount_entropy = -sum(p * np.log2(p) for p in amount_probs if p > 0)
    max_entropy = np.log2(len(amount_probs))
    normalized_amount = amount_entropy / max_entropy if max_entropy > 0 else 0

    # Category entropy
    categories = df[df['credit'] > 0]['category'].value_counts(normalize=True)
    category_entropy = -sum(p * np.log2(p) for p in categories if p > 0)
    max_cat_entropy = np.log2(len(categories))
    normalized_category = category_entropy / max_cat_entropy if max_cat_entropy > 0 else 0

    # Temporal entropy (day of week)
    dow = df['day_of_week'].value_counts(normalize=True)
    dow_entropy = -sum(p * np.log2(p) for p in dow if p > 0)
    max_dow_entropy = np.log2(7)
    normalized_dow = dow_entropy / max_dow_entropy

    # Hourly entropy
    hourly = df['hour'].value_counts(normalize=True)
    hourly_entropy = -sum(p * np.log2(p) for p in hourly if p > 0)
    max_hourly_entropy = np.log2(24)
    normalized_hourly = hourly_entropy / max_hourly_entropy

    # Business interpretation
    if normalized_amount < 0.3:
        amount_insight = "HIGHLY PREDICTABLE revenue - strong subscription/contract base"
        amount_color = '#27AE60'
    elif normalized_amount < 0.6:
        amount_insight = "MODERATELY VARIABLE revenue - mix of fixed and variable pricing"
        amount_color = '#F39C12'
    else:
        amount_insight = "HIGHLY VARIABLE revenue - diverse customer base, dynamic pricing"
        amount_color = '#3498DB'

    if normalized_category < 0.5:
        category_insight = "FOCUSED business model - revenue concentrated in few categories"
    else:
        category_insight = "DIVERSIFIED business model - revenue spread across categories"

    if normalized_dow > 0.9:
        temporal_insight = "CONSISTENT daily activity - stable operations"
    else:
        temporal_insight = "VARIABLE daily activity - potential weekend/weekday patterns"

    return {
        'amount_entropy': normalized_amount,
        'category_entropy': normalized_category,
        'dow_entropy': normalized_dow,
        'hourly_entropy': normalized_hourly,
        'amount_insight': amount_insight,
        'category_insight': category_insight,
        'temporal_insight': temporal_insight,
        'amount_color': amount_color
    }

def calculate_customer_concentration(df):
    """Zipf's Law for customer concentration analysis"""

    # Extract customer transactions
    customer_txns = df[df['credit'] > 0].copy()

    # Simple entity extraction
    def extract_entity(narration):
        if pd.isna(narration):
            return "UNKNOWN"
        narration = str(narration).upper()
        if narration.startswith('FND|'):
            return "UNKNOWN"
        # Extract name after common prefixes
        for prefix in ['TRF FRM ', 'FROM ', 'TO ', 'TRF TO ']:
            if prefix in narration:
                parts = narration.split(prefix, 1)
                if len(parts) > 1:
                    # Get first few words
                    words = parts[1].split()[:3]
                    return ' '.join(words)
        return "UNKNOWN"

    customer_txns['entity'] = customer_txns['narration'].apply(extract_entity)

    # Group by entity
    entity_revenue = customer_txns.groupby('entity')['credit'].sum().sort_values(ascending=False)

    # Remove UNKNOWN for concentration analysis
    known_revenue = entity_revenue[entity_revenue.index != 'UNKNOWN']

    # Calculate concentration metrics
    total_known = known_revenue.sum()
    cumsum = known_revenue.cumsum()

    # Find customers for 80% revenue
    customers_80 = (cumsum <= total_known * 0.8).sum()
    pct_customers_80 = (customers_80 / len(known_revenue) * 100) if len(known_revenue) > 0 else 0

    # HHI (Herfindahl-Hirschman Index)
    market_shares = (known_revenue / total_known * 100) ** 2
    hhi = market_shares.sum()

    # Gini coefficient
    sorted_revenue = np.sort(known_revenue.values)
    n = len(sorted_revenue)
    index = np.arange(1, n + 1)
    gini = (2 * np.sum(index * sorted_revenue)) / (n * np.sum(sorted_revenue)) - (n + 1) / n

    # Business interpretation
    if pct_customers_80 < 10:
        concentration_level = "HIGHLY CONCENTRATED"
        concentration_insight = "Heavy reliance on few key accounts - high customer retention risk"
        concentration_color = '#E74C3C'
    elif pct_customers_80 < 25:
        concentration_level = "MODERATELY CONCENTRATED"
        concentration_insight = "Significant revenue from top customers - balance retention with diversification"
        concentration_color = '#F39C12'
    else:
        concentration_level = "WELL DIVERSIFIED"
        concentration_insight = "Revenue well distributed - lower customer retention risk"
        concentration_color = '#27AE60'

    if hhi > 2500:
        hhi_level = "HIGH CONCENTRATION"
    elif hhi > 1500:
        hhi_level = "MODERATE CONCENTRATION"
    else:
        hhi_level = "LOW CONCENTRATION"

    return {
        'customers_80': customers_80,
        'pct_customers_80': pct_customers_80,
        'total_customers': len(known_revenue),
        'hhi': hhi,
        'hhi_level': hhi_level,
        'gini': gini,
        'concentration_level': concentration_level,
        'concentration_insight': concentration_insight,
        'concentration_color': concentration_color,
        'top_10': known_revenue.head(10)
    }

def calculate_cv_stability(df):
    """Coefficient of Variation for revenue stream stability"""

    # Analyze by category
    category_stats = df[df['credit'] > 0].groupby('category')['credit'].agg(['mean', 'std', 'count'])
    category_stats = category_stats[category_stats['count'] >= 5]  # Minimum 5 transactions
    category_stats['cv'] = category_stats['std'] / category_stats['mean']
    category_stats = category_stats.sort_values('mean', ascending=False)

    # Classify stability
    def classify_stability(cv):
        if cv < 0.3:
            return ('HIGHLY STABLE', '#27AE60')
        elif cv < 0.7:
            return ('MODERATELY STABLE', '#3498DB')
        elif cv < 1.5:
            return ('VARIABLE', '#F39C12')
        else:
            return ('HIGHLY VARIABLE', '#E74C3C')

    category_stats[['stability', 'color']] = category_stats['cv'].apply(
        lambda x: pd.Series(classify_stability(x))
    )

    # Daily revenue CV
    daily_revenue = df[df['credit'] > 0].groupby(df['date'].dt.date)['credit'].sum()
    daily_cv = daily_revenue.std() / daily_revenue.mean()

    if daily_cv < 0.5:
        daily_insight = "STABLE daily revenue - predictable cash flow"
        daily_color = '#27AE60'
    elif daily_cv < 1.0:
        daily_insight = "MODERATE daily variation - typical business patterns"
        daily_color = '#F39C12'
    else:
        daily_insight = "HIGH daily variation - lumpy revenue patterns"
        daily_color = '#E74C3C'

    return {
        'category_stats': category_stats,
        'daily_cv': daily_cv,
        'daily_insight': daily_insight,
        'daily_color': daily_color
    }

def calculate_growth_patterns(df):
    """Time series analysis for growth and seasonality"""

    # Daily revenue
    daily_revenue = df[df['credit'] > 0].groupby(df['date'].dt.date)['credit'].sum().reset_index()
    daily_revenue.columns = ['date', 'revenue']
    daily_revenue['date'] = pd.to_datetime(daily_revenue['date'])
    daily_revenue = daily_revenue.sort_values('date')
    daily_revenue['day_num'] = range(len(daily_revenue))

    # Linear trend
    slope, intercept, r_value, p_value, std_err = stats.linregress(
        daily_revenue['day_num'], daily_revenue['revenue']
    )

    # Calculate growth rate
    first_week_avg = daily_revenue.head(7)['revenue'].mean()
    last_week_avg = daily_revenue.tail(7)['revenue'].mean()
    growth_rate = ((last_week_avg - first_week_avg) / first_week_avg * 100) if first_week_avg > 0 else 0

    # Trend interpretation
    if slope > 0 and r_value ** 2 > 0.3:
        trend_insight = f"STRONG GROWTH TREND: +{growth_rate:.1f}% - business expanding"
        trend_color = '#27AE60'
    elif slope > 0:
        trend_insight = f"MODERATE GROWTH: +{growth_rate:.1f}% - positive but variable"
        trend_color = '#3498DB'
    elif slope < 0:
        trend_insight = f"DECLINING TREND: {growth_rate:.1f}% - needs attention"
        trend_color = '#E74C3C'
    else:
        trend_insight = "STABLE REVENUE - no significant trend"
        trend_color = '#95A5A6'

    # Autocorrelation (day-to-day consistency)
    autocorr_1 = daily_revenue['revenue'].autocorr(lag=1)
    autocorr_7 = daily_revenue['revenue'].autocorr(lag=7)

    if autocorr_7 > 0.5:
        seasonality_insight = "STRONG WEEKLY PATTERNS - predictable cycles"
    elif autocorr_1 > 0.5:
        seasonality_insight = "DAY-TO-DAY CONSISTENCY - stable operations"
    else:
        seasonality_insight = "LOW AUTOCORRELATION - independent daily performance"

    return {
        'slope': slope,
        'r_squared': r_value ** 2,
        'growth_rate': growth_rate,
        'trend_insight': trend_insight,
        'trend_color': trend_color,
        'autocorr_1': autocorr_1,
        'autocorr_7': autocorr_7,
        'seasonality_insight': seasonality_insight,
        'daily_revenue': daily_revenue
    }

def generate_pdf_report(benford, entropy, concentration, stability, growth, df):
    """Generate comprehensive BI complexity report"""

    output_file = 'statements/BI_COMPLEXITY_INSIGHTS.pdf'

    with PdfPages(output_file) as pdf:

        # PAGE 1: Cover and Executive Summary
        fig = plt.figure(figsize=(8.5, 11))
        fig.suptitle('BUSINESS INTELLIGENCE\nCOMPLEXITY ANALYSIS',
                     fontsize=24, fontweight='bold', y=0.95)

        # Subtitle
        fig.text(0.5, 0.88, 'Advanced Mathematical Insights for Strategic Decision-Making',
                ha='center', fontsize=12, style='italic', color='#7F8C8D')

        fig.text(0.5, 0.82, f'Generated: {datetime.now().strftime("%Y-%m-%d %H:%M")}',
                ha='center', fontsize=10, color='#95A5A6')

        # Executive Summary
        fig.text(0.1, 0.75, 'EXECUTIVE SUMMARY', fontsize=14, fontweight='bold', color='#2C3E50')

        y_pos = 0.70
        summaries = [
            ('Revenue Model:', benford['interpretation'], benford['color']),
            ('Predictability:', entropy['amount_insight'].split(' - ')[0], entropy['amount_color']),
            ('Customer Risk:', concentration['concentration_level'], concentration['concentration_color']),
            ('Growth Trend:', growth['trend_insight'].split(':')[0], growth['trend_color']),
        ]

        for label, value, color in summaries:
            fig.text(0.12, y_pos, label, fontsize=11, fontweight='bold', color='#34495E')
            fig.text(0.35, y_pos, value, fontsize=11, color=color, fontweight='bold')
            y_pos -= 0.05

        # Key Metrics
        y_pos -= 0.03
        fig.text(0.1, y_pos, 'KEY METRICS', fontsize=14, fontweight='bold', color='#2C3E50')
        y_pos -= 0.05

        total_revenue = df[df['credit'] > 0]['credit'].sum()
        num_customers = concentration['total_customers']
        avg_transaction = df[df['credit'] > 0]['credit'].mean()

        metrics = [
            f"Total Revenue: ₦{total_revenue:,.0f}",
            f"Known Customers: {num_customers}",
            f"Average Transaction: ₦{avg_transaction:,.0f}",
            f"Customer Concentration: {concentration['customers_80']} customers = 80% revenue",
            f"Daily Revenue CV: {stability['daily_cv']:.2f} ({stability['daily_insight'].split(' - ')[0]})",
            f"Growth Rate: {growth['growth_rate']:+.1f}% (trend R² = {growth['r_squared']:.3f})",
        ]

        for metric in metrics:
            fig.text(0.12, y_pos, f"• {metric}", fontsize=10, color='#34495E')
            y_pos -= 0.04

        # Strategic Implications
        y_pos -= 0.03
        fig.text(0.1, y_pos, 'STRATEGIC IMPLICATIONS', fontsize=14, fontweight='bold', color='#2C3E50')
        y_pos -= 0.05

        implications = []

        # Benford implications
        if benford['interpretation'] == "ORGANIC PRICING":
            implications.append("✓ Diverse pricing strategy working well - maintain flexibility")
        else:
            implications.append("⚠ Consider dynamic pricing to capture more value variations")

        # Entropy implications
        if entropy['amount_entropy'] < 0.3:
            implications.append("✓ Predictable revenue enables accurate forecasting and planning")
        else:
            implications.append("⚠ High revenue variability - improve demand forecasting")

        # Concentration implications
        if concentration['pct_customers_80'] < 15:
            implications.append("⚠ HIGH PRIORITY: Reduce customer concentration risk")
            implications.append("  → Invest in customer acquisition and diversification")
        elif concentration['pct_customers_80'] < 25:
            implications.append("⚠ Balance key account management with new customer growth")
        else:
            implications.append("✓ Well-diversified customer base - sustainable growth foundation")

        # Growth implications
        if growth['slope'] > 0 and growth['r_squared'] > 0.3:
            implications.append("✓ Strong growth trajectory - scale operations accordingly")
        elif growth['slope'] < 0:
            implications.append("⚠ CRITICAL: Revenue decline requires immediate intervention")

        for implication in implications:
            fig.text(0.12, y_pos, implication, fontsize=9, color='#34495E',
                    fontweight='bold' if implication[0] in ['✓', '⚠'] else 'normal')
            y_pos -= 0.035

        plt.axis('off')
        pdf.savefig(fig, bbox_inches='tight')
        plt.close()

        # PAGE 2: Benford's Law - Pricing Strategy Analysis
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8.5, 11))
        fig.suptitle('BENFORD\'S LAW ANALYSIS\nPricing Strategy & Revenue Naturalness',
                     fontsize=16, fontweight='bold', y=0.98)

        # Chart 1: Distribution comparison
        digits = list('123456789')
        expected = [benford['expected'][d] for d in digits]
        observed = [benford['distribution'][d] for d in digits]

        x = np.arange(len(digits))
        width = 0.35

        bars1 = ax1.bar(x - width/2, expected, width, label='Natural (Benford)',
                       color='#95A5A6', alpha=0.7)
        bars2 = ax1.bar(x + width/2, observed, width, label='Your Revenue',
                       color=benford['color'], alpha=0.7)

        ax1.set_xlabel('First Digit', fontweight='bold')
        ax1.set_ylabel('Percentage (%)', fontweight='bold')
        ax1.set_title(f'Revenue First Digit Distribution\n{benford["interpretation"]} (χ² = {benford["chi_square"]:.2f})',
                     fontweight='bold', color=benford['color'])
        ax1.set_xticks(x)
        ax1.set_xticklabels(digits)
        ax1.legend()
        ax1.grid(True, alpha=0.3)

        # Chart 2: Deviation analysis
        deviations = [observed[i] - expected[i] for i in range(len(digits))]
        colors = ['#E74C3C' if abs(d) > 5 else '#3498DB' for d in deviations]

        bars = ax2.bar(digits, deviations, color=colors, alpha=0.7)
        ax2.axhline(y=0, color='black', linestyle='-', linewidth=0.8)
        ax2.axhline(y=5, color='red', linestyle='--', linewidth=0.8, alpha=0.5, label='±5% threshold')
        ax2.axhline(y=-5, color='red', linestyle='--', linewidth=0.8, alpha=0.5)
        ax2.set_xlabel('First Digit', fontweight='bold')
        ax2.set_ylabel('Deviation from Expected (%)', fontweight='bold')
        ax2.set_title('Deviation from Natural Distribution', fontweight='bold')
        ax2.legend()
        ax2.grid(True, alpha=0.3)

        plt.tight_layout()
        pdf.savefig(fig, bbox_inches='tight')
        plt.close()

        # PAGE 3: Entropy Analysis - Revenue Predictability
        fig = plt.figure(figsize=(8.5, 11))
        fig.suptitle('ENTROPY ANALYSIS\nRevenue Predictability & Business Diversity',
                     fontsize=16, fontweight='bold', y=0.96)

        # Create subplots
        gs = fig.add_gridspec(3, 2, hspace=0.4, wspace=0.3, top=0.90, bottom=0.08, left=0.1, right=0.95)

        # Plot 1: Entropy radar chart
        ax1 = fig.add_subplot(gs[0, :], projection='polar')

        categories = ['Amount\nVariability', 'Category\nDiversity', 'Daily\nDistribution', 'Hourly\nSpread']
        values = [entropy['amount_entropy'], entropy['category_entropy'],
                 entropy['dow_entropy'], entropy['hourly_entropy']]

        angles = np.linspace(0, 2 * np.pi, len(categories), endpoint=False).tolist()
        values += values[:1]
        angles += angles[:1]

        ax1.plot(angles, values, 'o-', linewidth=2, color='#3498DB', label='Your Business')
        ax1.fill(angles, values, alpha=0.25, color='#3498DB')
        ax1.set_xticks(angles[:-1])
        ax1.set_xticklabels(categories, size=9)
        ax1.set_ylim(0, 1)
        ax1.set_yticks([0.25, 0.5, 0.75, 1.0])
        ax1.set_yticklabels(['0.25', '0.5', '0.75', '1.0'], size=8)
        ax1.set_title('Normalized Entropy Scores\n(0=Predictable, 1=Random)',
                     fontweight='bold', pad=20)
        ax1.grid(True)

        # Plot 2: Amount entropy interpretation
        ax2 = fig.add_subplot(gs[1, :])
        ax2.axis('off')

        y_pos = 0.9
        ax2.text(0.5, y_pos, 'REVENUE PREDICTABILITY INSIGHTS',
                ha='center', fontsize=13, fontweight='bold', color='#2C3E50')
        y_pos -= 0.15

        insights = [
            ('Amount Variability:', entropy['amount_insight'], entropy['amount_color']),
            ('Category Diversity:', entropy['category_insight'], '#34495E'),
            ('Temporal Patterns:', entropy['temporal_insight'], '#34495E'),
        ]

        for label, insight, color in insights:
            ax2.text(0.05, y_pos, label, fontsize=10, fontweight='bold', color='#34495E')
            y_pos -= 0.12
            ax2.text(0.10, y_pos, insight, fontsize=9, color=color, style='italic',
                    bbox=dict(boxstyle='round,pad=0.5', facecolor='white', edgecolor=color, linewidth=1.5))
            y_pos -= 0.15

        # Plot 3: Business implications
        ax3 = fig.add_subplot(gs[2, :])
        ax3.axis('off')

        y_pos = 0.9
        ax3.text(0.5, y_pos, 'STRATEGIC APPLICATIONS',
                ha='center', fontsize=13, fontweight='bold', color='#2C3E50')
        y_pos -= 0.15

        applications = []
        if entropy['amount_entropy'] < 0.3:
            applications.append("✓ High predictability enables accurate cash flow forecasting")
            applications.append("✓ Consider subscription or contract-based model expansion")
        else:
            applications.append("⚠ Variable revenue - implement dynamic resource allocation")
            applications.append("⚠ Build cash reserves for volatility buffer")

        if entropy['category_entropy'] < 0.5:
            applications.append("⚠ Revenue concentrated - explore service diversification")
        else:
            applications.append("✓ Diversified revenue streams reduce risk")

        for app in applications:
            ax3.text(0.05, y_pos, app, fontsize=9, color='#34495E')
            y_pos -= 0.12

        pdf.savefig(fig, bbox_inches='tight')
        plt.close()

        # PAGE 4: Customer Concentration Risk
        fig = plt.figure(figsize=(8.5, 11))
        fig.suptitle('CUSTOMER CONCENTRATION ANALYSIS\nMarket Risk & Revenue Distribution',
                     fontsize=16, fontweight='bold', y=0.96)

        gs = fig.add_gridspec(3, 2, hspace=0.4, wspace=0.3, top=0.90, bottom=0.08, left=0.1, right=0.95)

        # Plot 1: Concentration metrics
        ax1 = fig.add_subplot(gs[0, :])
        ax1.axis('off')

        y_pos = 0.9
        ax1.text(0.5, y_pos, concentration['concentration_level'],
                ha='center', fontsize=14, fontweight='bold', color=concentration['concentration_color'],
                bbox=dict(boxstyle='round,pad=0.8', facecolor='white',
                         edgecolor=concentration['concentration_color'], linewidth=2))
        y_pos -= 0.25

        ax1.text(0.5, y_pos, concentration['concentration_insight'],
                ha='center', fontsize=10, style='italic', color='#34495E')
        y_pos -= 0.20

        metrics_text = [
            f"Customers for 80% Revenue: {concentration['customers_80']} of {concentration['total_customers']} ({concentration['pct_customers_80']:.1f}%)",
            f"HHI Score: {concentration['hhi']:.0f} ({concentration['hhi_level']})",
            f"Gini Coefficient: {concentration['gini']:.3f} (0=equal, 1=concentrated)"
        ]

        for text in metrics_text:
            ax1.text(0.5, y_pos, text, ha='center', fontsize=9, color='#34495E',
                    bbox=dict(boxstyle='round,pad=0.3', facecolor='#ECF0F1', alpha=0.7))
            y_pos -= 0.15

        # Plot 2: Top customers
        ax2 = fig.add_subplot(gs[1, :])

        top_10 = concentration['top_10'].head(10)
        colors_gradient = plt.cm.RdYlGn_r(np.linspace(0.3, 0.8, len(top_10)))

        y_pos = np.arange(len(top_10))
        bars = ax2.barh(y_pos, top_10.values, color=colors_gradient)
        ax2.set_yticks(y_pos)
        ax2.set_yticklabels([name[:30] for name in top_10.index], fontsize=8)
        ax2.set_xlabel('Revenue (₦)', fontweight='bold')
        ax2.set_title('Top 10 Customers by Revenue', fontweight='bold')
        ax2.grid(axis='x', alpha=0.3)

        # Add value labels
        for i, (bar, val) in enumerate(zip(bars, top_10.values)):
            ax2.text(val, i, f' ₦{val:,.0f}', va='center', fontsize=8)

        # Plot 3: Risk implications
        ax3 = fig.add_subplot(gs[2, :])
        ax3.axis('off')

        y_pos = 0.9
        ax3.text(0.5, y_pos, 'RISK MITIGATION STRATEGIES',
                ha='center', fontsize=13, fontweight='bold', color='#2C3E50')
        y_pos -= 0.15

        if concentration['pct_customers_80'] < 15:
            strategies = [
                "🎯 CRITICAL: Diversify customer base to reduce retention risk",
                "📊 Set targets: Add 20+ mid-tier customers in next quarter",
                "💼 Invest in customer acquisition marketing",
                "🔒 Implement key account retention programs",
                "📈 Track customer health scores for top accounts"
            ]
        elif concentration['pct_customers_80'] < 25:
            strategies = [
                "⚖️ Balance key account management with growth initiatives",
                "📊 Monitor churn risk for top 25% of customers",
                "💼 Expand into adjacent customer segments",
                "🔒 Strengthen relationships with mid-tier customers"
            ]
        else:
            strategies = [
                "✓ Well-diversified customer base provides stability",
                "📈 Focus on customer lifetime value optimization",
                "💼 Consider premium tier offerings for top customers",
                "🔄 Maintain healthy acquisition-to-retention balance"
            ]

        for strategy in strategies:
            ax3.text(0.05, y_pos, strategy, fontsize=9, color='#34495E')
            y_pos -= 0.12

        pdf.savefig(fig, bbox_inches='tight')
        plt.close()

        # PAGE 5: Revenue Stability & Growth
        fig = plt.figure(figsize=(8.5, 11))
        fig.suptitle('REVENUE STABILITY & GROWTH ANALYSIS\nTrend Detection & Forecasting Insights',
                     fontsize=16, fontweight='bold', y=0.96)

        gs = fig.add_gridspec(4, 1, hspace=0.4, top=0.90, bottom=0.08, left=0.1, right=0.95)

        # Plot 1: Daily revenue trend
        ax1 = fig.add_subplot(gs[0:2, 0])

        daily_data = growth['daily_revenue']
        ax1.plot(daily_data['date'], daily_data['revenue'],
                marker='o', markersize=3, linewidth=1, alpha=0.6, color='#3498DB', label='Daily Revenue')

        # Trend line
        trend_line = growth['slope'] * daily_data['day_num'] + daily_data['revenue'].mean()
        ax1.plot(daily_data['date'], trend_line,
                linewidth=2, color=growth['trend_color'], linestyle='--', label='Trend Line')

        # 7-day moving average
        daily_data['ma7'] = daily_data['revenue'].rolling(window=7).mean()
        ax1.plot(daily_data['date'], daily_data['ma7'],
                linewidth=2, color='#E74C3C', alpha=0.7, label='7-Day Avg')

        ax1.set_xlabel('Date', fontweight='bold')
        ax1.set_ylabel('Revenue (₦)', fontweight='bold')
        ax1.set_title(f'Daily Revenue Trend\n{growth["trend_insight"]}',
                     fontweight='bold', color=growth['trend_color'])
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        plt.setp(ax1.xaxis.get_majorticklabels(), rotation=45, ha='right')

        # Plot 2: Stability by category
        ax2 = fig.add_subplot(gs[2, 0])

        cat_stats = stability['category_stats'].head(8)
        colors = [row['color'] for _, row in cat_stats.iterrows()]

        y_pos = np.arange(len(cat_stats))
        bars = ax2.barh(y_pos, cat_stats['cv'], color=colors)
        ax2.set_yticks(y_pos)
        ax2.set_yticklabels([cat[:25] for cat in cat_stats.index], fontsize=8)
        ax2.set_xlabel('Coefficient of Variation (CV)', fontweight='bold')
        ax2.set_title('Revenue Stability by Category\n(Lower CV = More Stable)', fontweight='bold')
        ax2.axvline(x=0.3, color='#27AE60', linestyle='--', alpha=0.5, linewidth=1, label='Stable')
        ax2.axvline(x=1.5, color='#E74C3C', linestyle='--', alpha=0.5, linewidth=1, label='Variable')
        ax2.legend(fontsize=8)
        ax2.grid(axis='x', alpha=0.3)

        # Plot 3: Key insights
        ax3 = fig.add_subplot(gs[3, 0])
        ax3.axis('off')

        y_pos = 0.9
        ax3.text(0.5, y_pos, 'FORECASTING & PLANNING INSIGHTS',
                ha='center', fontsize=12, fontweight='bold', color='#2C3E50')
        y_pos -= 0.20

        insights_list = [
            f"Daily Revenue Variability: CV = {stability['daily_cv']:.2f} - {stability['daily_insight']}",
            f"Growth Trend: {growth['growth_rate']:+.1f}% - {growth['trend_insight'].split(' - ')[1]}",
            f"Week-over-Week Correlation: {growth['autocorr_7']:.2f} - {growth['seasonality_insight']}",
        ]

        for insight in insights_list:
            ax3.text(0.05, y_pos, f"• {insight}", fontsize=9, color='#34495E')
            y_pos -= 0.15

        # Recommendations
        y_pos -= 0.05
        ax3.text(0.05, y_pos, 'RECOMMENDATIONS:', fontsize=10, fontweight='bold', color='#2C3E50')
        y_pos -= 0.15

        recommendations = []
        if stability['daily_cv'] < 0.5:
            recommendations.append("✓ Stable revenue enables confident resource planning")
        else:
            recommendations.append("⚠ High variability - implement demand forecasting tools")

        if growth['slope'] > 0:
            recommendations.append("✓ Positive trend - prepare for scaling operational capacity")
        else:
            recommendations.append("⚠ Negative/flat trend - investigate growth constraints")

        if growth['autocorr_7'] > 0.5:
            recommendations.append("✓ Predictable patterns - optimize staffing for weekly cycles")

        for rec in recommendations:
            ax3.text(0.08, y_pos, rec, fontsize=8, color='#34495E')
            y_pos -= 0.12

        pdf.savefig(fig, bbox_inches='tight')
        plt.close()

    # Get file size after closing
    import os
    file_size = os.path.getsize(output_file) / 1024

    print(f"\n✓ BI Complexity Report generated: {output_file}")
    print(f"  Pages: 5")
    print(f"  Size: {file_size:.0f} KB")

def main():
    print("\n" + "="*70)
    print("BUSINESS INTELLIGENCE COMPLEXITY ANALYSIS")
    print("="*70)

    # Load data
    df = load_data()
    print(f"✓ Loaded {len(df):,} transactions\n")

    # Run analyses
    print("Running complexity analyses for BI insights...")

    benford = calculate_benford_bi(df)
    print(f"  ✓ Benford's Law: {benford['interpretation']}")

    entropy = calculate_entropy_bi(df)
    print(f"  ✓ Entropy Analysis: {entropy['amount_insight'].split(' - ')[0]}")

    concentration = calculate_customer_concentration(df)
    print(f"  ✓ Customer Concentration: {concentration['concentration_level']}")

    stability = calculate_cv_stability(df)
    print(f"  ✓ Revenue Stability: {stability['daily_insight'].split(' - ')[0]}")

    growth = calculate_growth_patterns(df)
    print(f"  ✓ Growth Analysis: {growth['trend_insight'].split(':')[0]}")

    # Generate report
    print("\nGenerating PDF report...")
    generate_pdf_report(benford, entropy, concentration, stability, growth, df)

    print("\n" + "="*70)
    print("ANALYSIS COMPLETE")
    print("="*70)
    print("\nKey BI Insights:")
    print(f"  • Revenue Model: {benford['interpretation']}")
    print(f"  • Predictability: {entropy['amount_insight']}")
    print(f"  • Customer Risk: {concentration['concentration_insight']}")
    print(f"  • Growth: {growth['trend_insight']}")
    print(f"  • Stability: {stability['daily_insight']}")
    print("\nReview the PDF for detailed strategic recommendations.")

if __name__ == "__main__":
    main()
