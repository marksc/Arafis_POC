#!/usr/bin/env python3
"""
Generate Business Overview PDF
Executive summary for non-technical stakeholders
"""

import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import matplotlib.patches as mpatches
from datetime import datetime

def create_business_pdf():
    """Generate business overview for stakeholders"""

    output_file = 'statements/BUSINESS_OVERVIEW.pdf'

    with PdfPages(output_file) as pdf:

        # PAGE 1: Cover Page
        fig = plt.figure(figsize=(8.5, 11))
        fig.patch.set_facecolor('white')

        # Title
        fig.text(0.5, 0.75, 'AI-POWERED BUSINESS INTELLIGENCE',
                ha='center', fontsize=22, fontweight='bold', color='#2C3E50')

        fig.text(0.5, 0.70, 'FOR SMALL BUSINESSES',
                ha='center', fontsize=18, fontweight='bold', color='#3498DB')

        # Tagline
        fig.text(0.5, 0.62, '"Just Ask Your Data Anything"',
                ha='center', fontsize=14, style='italic', color='#7F8C8D')

        # Value proposition
        fig.text(0.5, 0.53, 'Business Intelligence + Fraud Detection',
                ha='center', fontsize=12, color='#34495E')
        fig.text(0.5, 0.50, 'Powered by Artificial Intelligence',
                ha='center', fontsize=12, color='#34495E')

        # Date
        fig.text(0.5, 0.42, f'{datetime.now().strftime("%B %Y")}',
                ha='center', fontsize=10, color='#95A5A6')

        # Document type badge
        fig.text(0.5, 0.36, 'BUSINESS OVERVIEW',
                ha='center', fontsize=12, fontweight='bold', color='white',
                bbox=dict(boxstyle='round,pad=0.8', facecolor='#27AE60', linewidth=2))

        # Key highlights
        y_pos = 0.26
        fig.text(0.5, y_pos, 'KEY HIGHLIGHTS',
                ha='center', fontsize=11, fontweight='bold', color='#2C3E50')
        y_pos -= 0.04

        highlights = [
            'No technical skills required - just ask questions in plain English',
            'Automatic fraud detection saves businesses thousands monthly',
            'Accessible BI for businesses that can\'t afford Power BI or Tableau',
            '97% gross margins with AI-powered automation',
            '$2.4B addressable market (40M+ small businesses worldwide)'
        ]

        for highlight in highlights:
            fig.text(0.5, y_pos, f'• {highlight}',
                    ha='center', fontsize=9, color='#34495E')
            y_pos -= 0.035

        plt.axis('off')
        pdf.savefig(fig, bbox_inches='tight')
        plt.close()

        # PAGE 2: The Problem
        fig = plt.figure(figsize=(8.5, 11))
        fig.suptitle('THE PROBLEM: BI TOOLS FAIL SMALL BUSINESSES',
                     fontsize=16, fontweight='bold', y=0.96)

        ax = fig.add_subplot(111)
        ax.axis('off')

        y_pos = 0.88

        # Problem statement
        problem_text = (
            "Small business owners are drowning in transaction data but have no way to "
            "understand it. Existing business intelligence tools are designed for analysts, "
            "not business owners."
        )

        ax.text(0.5, y_pos, problem_text,
               ha='center', fontsize=11, color='#34495E', wrap=True,
               transform=ax.transAxes, style='italic',
               bbox=dict(boxstyle='round,pad=1', facecolor='#ECF0F1', alpha=0.8))

        y_pos -= 0.15

        # Pain points
        ax.text(0.1, y_pos, 'CURRENT PAIN POINTS',
               fontsize=13, fontweight='bold', color='#E74C3C',
               transform=ax.transAxes)
        y_pos -= 0.06

        pain_points = [
            {
                'title': '1. Existing BI Tools Are Too Complex',
                'points': [
                    '• Power BI, Tableau, Looker require weeks of training',
                    '• Small business owners don\'t have time to learn SQL or pivot tables',
                    '• Hiring an analyst costs $60K-$100K/year - unaffordable for most',
                    '• Result: Data exists but goes unused'
                ]
            },
            {
                'title': '2. BI Tools Are Too Expensive',
                'points': [
                    '• Tableau: $70/user/month',
                    '• Power BI: $10-20/user/month (but requires Microsoft ecosystem)',
                    '• Looker: Enterprise pricing starts at $3,000/month',
                    '• QuickBooks: $30-200/month, but limited analytics',
                    '• Result: Priced out of reach for businesses under $1M revenue'
                ]
            },
            {
                'title': '3. No Fraud Detection',
                'points': [
                    '• Small businesses lose 5% of revenue to fraud annually (US Chamber)',
                    '• For $500K revenue business, that\'s $25,000/year lost',
                    '• BI tools show data, but don\'t flag suspicious patterns',
                    '• Dedicated fraud detection software costs $500+/month',
                    '• Result: Fraud goes undetected until it\'s too late'
                ]
            },
            {
                'title': '4. Business Owners Want Answers, Not Dashboards',
                'points': [
                    '• Traditional BI: "Here\'s 50 charts, figure it out yourself"',
                    '• What owners actually want: "Why did revenue drop last week?"',
                    '• Current tools require formulating the right question in SQL',
                    '• Result: Questions go unasked, insights undiscovered'
                ]
            }
        ]

        for pain_point in pain_points:
            ax.text(0.12, y_pos, pain_point['title'],
                   fontsize=11, fontweight='bold', color='#2C3E50',
                   transform=ax.transAxes)
            y_pos -= 0.04

            for point in pain_point['points']:
                ax.text(0.15, y_pos, point,
                       fontsize=9, color='#34495E',
                       transform=ax.transAxes)
                y_pos -= 0.03

            y_pos -= 0.02

        # Market size
        y_pos -= 0.02
        ax.text(0.1, y_pos, 'MARKET REALITY',
               fontsize=13, fontweight='bold', color='#3498DB',
               transform=ax.transAxes)
        y_pos -= 0.05

        market_facts = [
            '• 33.2 million small businesses in the US alone',
            '• 90% of them have NO business intelligence tools',
            '• They generate transaction data daily but can\'t analyze it',
            '• Most rely on basic accounting software + Excel spreadsheets',
            '• This represents a massive untapped market'
        ]

        for fact in market_facts:
            ax.text(0.12, y_pos, fact,
                   fontsize=10, color='#34495E',
                   transform=ax.transAxes, fontweight='bold')
            y_pos -= 0.04

        pdf.savefig(fig, bbox_inches='tight')
        plt.close()

        # PAGE 3: The Solution
        fig = plt.figure(figsize=(8.5, 11))
        fig.suptitle('OUR SOLUTION: BI FOR EVERYONE',
                     fontsize=16, fontweight='bold', y=0.96)

        ax = fig.add_subplot(111)
        ax.axis('off')

        y_pos = 0.88

        # Solution overview
        solution_text = (
            "An AI-powered business intelligence platform that lets business owners "
            "ask questions in plain English and get instant answers with visualizations. "
            "Built-in fraud detection protects their business automatically."
        )

        ax.text(0.5, y_pos, solution_text,
               ha='center', fontsize=11, color='#34495E', wrap=True,
               transform=ax.transAxes, fontweight='bold',
               bbox=dict(boxstyle='round,pad=1', facecolor='#D5F4E6', alpha=0.8))

        y_pos -= 0.15

        # How it works
        ax.text(0.1, y_pos, 'HOW IT WORKS',
               fontsize=13, fontweight='bold', color='#27AE60',
               transform=ax.transAxes)
        y_pos -= 0.06

        how_it_works = [
            ('1. Upload Your Transaction Data', [
                'Import CSV/Excel from your bank or payment processor',
                'Connect directly to Moniepoint, Stripe, Square, etc. (future)',
                'One-time setup takes 2 minutes'
            ]),
            ('2. Ask Questions in Plain English', [
                '"Who are my top 10 customers this month?"',
                '"Show me all transactions over $10,000"',
                '"Why did revenue drop last week?"',
                '"Are any payments suspicious?"',
                '"Which employees got paid after business hours?"'
            ]),
            ('3. Get Instant Answers with Charts', [
                'AI understands your question',
                'Analyzes your data automatically',
                'Generates charts and explanations',
                'Provides actionable recommendations',
                'All in under 5 seconds'
            ]),
            ('4. Receive Proactive Alerts', [
                'System monitors for fraud 24/7',
                'Alerts for unusual patterns (off-hours payments, duplicates)',
                'Weekly business insights ("Revenue up 15%!")',
                'Customer churn risk warnings',
                'Cash flow predictions'
            ])
        ]

        for step_title, details in how_it_works:
            ax.text(0.12, y_pos, step_title,
                   fontsize=11, fontweight='bold', color='#2C3E50',
                   transform=ax.transAxes)
            y_pos -= 0.04

            for detail in details:
                if detail.startswith('"'):
                    color = '#9B59B6'
                    style = 'italic'
                else:
                    color = '#34495E'
                    style = 'normal'

                ax.text(0.15, y_pos, f'• {detail}',
                       fontsize=9, color=color, style=style,
                       transform=ax.transAxes)
                y_pos -= 0.028

            y_pos -= 0.02

        # Key differentiators
        ax.text(0.1, y_pos, 'WHAT MAKES US DIFFERENT',
               fontsize=13, fontweight='bold', color='#3498DB',
               transform=ax.transAxes)
        y_pos -= 0.05

        differentiators = [
            '✓ NO technical skills required - conversational interface',
            '✓ Fraud detection INCLUDED - saves thousands monthly',
            '✓ 10x cheaper than traditional BI tools',
            '✓ 100x faster to insights (seconds vs. hours)',
            '✓ Proactive recommendations, not just reactive dashboards'
        ]

        for diff in differentiators:
            ax.text(0.12, y_pos, diff,
                   fontsize=10, color='#27AE60', fontweight='bold',
                   transform=ax.transAxes)
            y_pos -= 0.04

        pdf.savefig(fig, bbox_inches='tight')
        plt.close()

        # PAGE 4: Target Market
        fig = plt.figure(figsize=(8.5, 11))
        fig.suptitle('TARGET MARKET & CUSTOMER PROFILE',
                     fontsize=16, fontweight='bold', y=0.96)

        ax = fig.add_subplot(111)
        ax.axis('off')

        y_pos = 0.88

        # Primary customer
        ax.text(0.1, y_pos, 'PRIMARY TARGET CUSTOMER',
               fontsize=13, fontweight='bold', color='#E74C3C',
               transform=ax.transAxes)
        y_pos -= 0.05

        ax.text(0.12, y_pos, 'Small Business Owners (5-50 employees)',
               fontsize=11, fontweight='bold', color='#2C3E50',
               transform=ax.transAxes)
        y_pos -= 0.04

        customer_profile = [
            'Business Characteristics:',
            '  • $500K - $10M annual revenue',
            '  • 500+ monthly transactions',
            '  • Using basic accounting software (QuickBooks, Xero)',
            '  • No dedicated analyst or finance team',
            '',
            'Pain Points:',
            '  • Can\'t afford traditional BI tools ($840-$2,400/year)',
            '  • Don\'t have time to learn complex software',
            '  • Making decisions based on gut feel, not data',
            '  • Worried about fraud but can\'t monitor manually',
            '  • Need to understand customer trends but don\'t know how',
            '',
            'Industries with Highest Need:',
            '  • Retail & E-commerce',
            '  • Professional services (law, consulting, agencies)',
            '  • Restaurants & hospitality',
            '  • Healthcare practices',
            '  • Contractors & construction',
            '  • Import/export businesses (high fraud risk)'
        ]

        for line in customer_profile:
            if line.endswith(':'):
                color = '#3498DB'
                fontweight = 'bold'
                fontsize = 10
            elif line.startswith('  •'):
                color = '#34495E'
                fontweight = 'normal'
                fontsize = 9
            else:
                color = '#34495E'
                fontweight = 'normal'
                fontsize = 9

            ax.text(0.12, y_pos, line,
                   fontsize=fontsize, fontweight=fontweight, color=color,
                   transform=ax.transAxes)
            y_pos -= 0.028

        # Market size
        y_pos -= 0.02
        ax.text(0.1, y_pos, 'MARKET OPPORTUNITY',
               fontsize=13, fontweight='bold', color='#27AE60',
               transform=ax.transAxes)
        y_pos -= 0.05

        market_data = [
            ('Total Addressable Market (TAM):', [
                '• 40M+ small businesses globally',
                '• Assuming $29/month average: $13.9B annual market',
                '• Growing at 8% CAGR (increasing digitization)'
            ]),
            ('Serviceable Addressable Market (SAM):', [
                '• English-speaking countries: 15M businesses',
                '• With digital payment systems: 12M businesses',
                '• Market size: $4.2B annually'
            ]),
            ('Serviceable Obtainable Market (SOM - Year 3):', [
                '• Target: 0.2% market share = 24,000 customers',
                '• Revenue: $8.3M ARR',
                '• Achievable with $2M in sales & marketing investment'
            ])
        ]

        for category, points in market_data:
            ax.text(0.12, y_pos, category,
                   fontsize=10, fontweight='bold', color='#2C3E50',
                   transform=ax.transAxes)
            y_pos -= 0.035

            for point in points:
                ax.text(0.15, y_pos, point,
                       fontsize=9, color='#34495E',
                       transform=ax.transAxes)
                y_pos -= 0.028

            y_pos -= 0.02

        # Customer acquisition
        ax.text(0.1, y_pos, 'CUSTOMER ACQUISITION STRATEGY',
               fontsize=13, fontweight='bold', color='#9B59B6',
               transform=ax.transAxes)
        y_pos -= 0.045

        acquisition = [
            '1. Content Marketing: "How to detect fraud in your business"',
            '2. Partner with accounting software (QuickBooks, Xero integrations)',
            '3. Freemium model: Free tier for viral growth',
            '4. Small business communities & forums',
            '5. LinkedIn ads targeting business owners',
            '6. Case studies showing fraud prevented & revenue insights'
        ]

        for item in acquisition:
            ax.text(0.12, y_pos, item,
                   fontsize=9, color='#34495E',
                   transform=ax.transAxes)
            y_pos -= 0.03

        pdf.savefig(fig, bbox_inches='tight')
        plt.close()

        # PAGE 5: Business Model & Competitive Advantage
        fig = plt.figure(figsize=(8.5, 11))
        fig.suptitle('BUSINESS MODEL & PRICING',
                     fontsize=16, fontweight='bold', y=0.96)

        ax = fig.add_subplot(111)
        ax.axis('off')

        y_pos = 0.88

        # Pricing tiers
        ax.text(0.1, y_pos, 'PRICING STRATEGY',
               fontsize=13, fontweight='bold', color='#27AE60',
               transform=ax.transAxes)
        y_pos -= 0.05

        pricing_tiers = [
            {
                'name': 'FREE TIER',
                'price': '$0/month',
                'color': '#95A5A6',
                'features': [
                    '• Up to 1,000 transactions/month',
                    '• 50 AI queries/month',
                    '• Basic fraud detection',
                    '• Email support',
                    '• Perfect for micro-businesses'
                ],
                'strategy': 'Goal: Viral growth, user acquisition, product validation'
            },
            {
                'name': 'PRO TIER (Primary Revenue)',
                'price': '$29/month',
                'color': '#3498DB',
                'features': [
                    '• Unlimited transactions',
                    '• Unlimited AI queries',
                    '• Advanced fraud detection (Benford\'s Law, entropy)',
                    '• Proactive insights & alerts',
                    '• Priority email support',
                    '• Export reports to PDF',
                    '• API access'
                ],
                'strategy': 'Target: 90% of customers | 70% of revenue'
            },
            {
                'name': 'BUSINESS TIER',
                'price': '$99/month',
                'color': '#E74C3C',
                'features': [
                    '• Everything in Pro',
                    '• Multi-user access (up to 5 users)',
                    '• White-label reports',
                    '• Custom integrations',
                    '• Dedicated account manager',
                    '• Phone support',
                    '• SLA guarantee'
                ],
                'strategy': 'Target: 10% of customers | 30% of revenue'
            }
        ]

        for tier in pricing_tiers:
            ax.text(0.12, y_pos, f"{tier['name']} - {tier['price']}",
                   fontsize=11, fontweight='bold', color=tier['color'],
                   transform=ax.transAxes,
                   bbox=dict(boxstyle='round,pad=0.5', facecolor='white',
                            edgecolor=tier['color'], linewidth=2))
            y_pos -= 0.045

            for feature in tier['features']:
                ax.text(0.15, y_pos, feature,
                       fontsize=8, color='#34495E',
                       transform=ax.transAxes)
                y_pos -= 0.025

            ax.text(0.15, y_pos, tier['strategy'],
                   fontsize=8, color='#7F8C8D', style='italic',
                   transform=ax.transAxes)
            y_pos -= 0.04

        # Unit economics
        y_pos -= 0.01
        ax.text(0.1, y_pos, 'UNIT ECONOMICS (Pro Tier)',
               fontsize=13, fontweight='bold', color='#F39C12',
               transform=ax.transAxes)
        y_pos -= 0.05

        economics = [
            ('Revenue per customer:', '$29/month = $348/year'),
            ('', ''),
            ('Costs per customer:', ''),
            ('  • AI API (Claude):', '$0.50/month'),
            ('  • Infrastructure:', '$0.20/month'),
            ('  • Support (amortized):', '$0.30/month'),
            ('Total COGS:', '$1.00/month'),
            ('', ''),
            ('Gross Margin:', '$28/month (97%)'),
            ('Customer LTV (24 months avg):', '$672'),
            ('Target CAC:', '$100 (payback in 3.6 months)'),
        ]

        for label, value in economics:
            if label and not label.startswith('  •'):
                fontweight = 'bold'
                color = '#2C3E50'
                fontsize = 10
            else:
                fontweight = 'normal'
                color = '#34495E'
                fontsize = 9

            if value.startswith('$') and 'month' not in value and 'year' not in value:
                value_color = '#27AE60'
            else:
                value_color = color

            ax.text(0.12, y_pos, label,
                   fontsize=fontsize, fontweight=fontweight, color=color,
                   transform=ax.transAxes)
            ax.text(0.60, y_pos, value,
                   fontsize=fontsize, fontweight=fontweight, color=value_color,
                   transform=ax.transAxes)
            y_pos -= 0.028

        # Revenue projection
        y_pos -= 0.02
        ax.text(0.1, y_pos, '3-YEAR REVENUE PROJECTION',
               fontsize=13, fontweight='bold', color='#9B59B6',
               transform=ax.transAxes)
        y_pos -= 0.05

        projections = [
            ('Year 1 (Beta + Launch)', '500 customers', '$174K ARR'),
            ('Year 2 (Growth)', '5,000 customers', '$1.74M ARR'),
            ('Year 3 (Scale)', '24,000 customers', '$8.3M ARR'),
        ]

        for year, customers, arr in projections:
            ax.text(0.12, y_pos, year,
                   fontsize=10, fontweight='bold', color='#2C3E50',
                   transform=ax.transAxes)
            ax.text(0.45, y_pos, customers,
                   fontsize=9, color='#34495E',
                   transform=ax.transAxes)
            ax.text(0.65, y_pos, arr,
                   fontsize=10, fontweight='bold', color='#27AE60',
                   transform=ax.transAxes)
            y_pos -= 0.035

        ax.text(0.12, y_pos, 'Assumptions: 10% monthly churn, $100 CAC, 30% MoM growth Y1-Y2',
               fontsize=7, style='italic', color='#95A5A6',
               transform=ax.transAxes)

        pdf.savefig(fig, bbox_inches='tight')
        plt.close()

        # PAGE 6: Competitive Positioning
        fig = plt.figure(figsize=(8.5, 11))
        fig.suptitle('COMPETITIVE LANDSCAPE',
                     fontsize=16, fontweight='bold', y=0.96)

        ax = fig.add_subplot(111)
        ax.axis('off')

        y_pos = 0.88

        # Competitive matrix
        ax.text(0.1, y_pos, 'COMPETITIVE COMPARISON',
               fontsize=13, fontweight='bold', color='#2C3E50',
               transform=ax.transAxes)
        y_pos -= 0.05

        competitors = [
            {
                'name': 'Our Product',
                'price': '$29/mo',
                'ease': 'No training needed',
                'fraud': 'Built-in',
                'ai': 'Native AI',
                'target': 'Small business',
                'advantage': 'BEST FOR SMALL BUSINESS'
            },
            {
                'name': 'Power BI',
                'price': '$10-20/user',
                'ease': 'Weeks of training',
                'fraud': 'None',
                'ai': 'Limited Q&A',
                'target': 'Enterprises',
                'advantage': 'Enterprise features'
            },
            {
                'name': 'Tableau',
                'price': '$70/user',
                'ease': 'Very steep',
                'fraud': 'None',
                'ai': 'Ask Data (basic)',
                'target': 'Enterprises',
                'advantage': 'Beautiful dashboards'
            },
            {
                'name': 'QuickBooks',
                'price': '$30-200/mo',
                'ease': 'Moderate',
                'fraud': 'Basic',
                'ai': 'None',
                'target': 'Accounting focus',
                'advantage': 'Full accounting suite'
            },
            {
                'name': 'Excel + Analyst',
                'price': '$60K-100K/yr',
                'ease': 'Requires analyst',
                'fraud': 'Manual',
                'ai': 'None',
                'target': 'Any',
                'advantage': 'Unlimited flexibility'
            }
        ]

        # Header
        headers = ['Solution', 'Price', 'Ease of Use', 'Fraud Detection', 'AI Powered', 'Target']
        header_x = [0.12, 0.28, 0.42, 0.58, 0.72, 0.84]

        for i, header in enumerate(headers):
            ax.text(header_x[i], y_pos, header,
                   fontsize=8, fontweight='bold', color='#2C3E50',
                   transform=ax.transAxes)
        y_pos -= 0.03

        # Draw separator
        ax.plot([0.10, 0.95], [y_pos + 0.005, y_pos + 0.005],
               color='#BDC3C7', linewidth=1, transform=ax.transAxes)
        y_pos -= 0.01

        # Rows
        for comp in competitors:
            if comp['name'] == 'Our Product':
                bgcolor = '#D5F4E6'
                name_color = '#27AE60'
                name_weight = 'bold'
            else:
                bgcolor = None
                name_color = '#34495E'
                name_weight = 'normal'

            if bgcolor:
                from matplotlib.patches import Rectangle
                rect = Rectangle((0.10, y_pos - 0.015), 0.85, 0.04,
                               facecolor=bgcolor, transform=ax.transAxes,
                               zorder=0, alpha=0.5)
                ax.add_patch(rect)

            ax.text(header_x[0], y_pos, comp['name'],
                   fontsize=9, fontweight=name_weight, color=name_color,
                   transform=ax.transAxes)
            ax.text(header_x[1], y_pos, comp['price'],
                   fontsize=8, color='#34495E',
                   transform=ax.transAxes)
            ax.text(header_x[2], y_pos, comp['ease'],
                   fontsize=8, color='#34495E',
                   transform=ax.transAxes)
            ax.text(header_x[3], y_pos, comp['fraud'],
                   fontsize=8, color='#34495E',
                   transform=ax.transAxes)
            ax.text(header_x[4], y_pos, comp['ai'],
                   fontsize=8, color='#34495E',
                   transform=ax.transAxes)
            ax.text(header_x[5], y_pos, comp['target'],
                   fontsize=8, color='#34495E',
                   transform=ax.transAxes)
            y_pos -= 0.04

        # Key advantages
        y_pos -= 0.03
        ax.text(0.1, y_pos, 'OUR UNIQUE COMPETITIVE ADVANTAGES',
               fontsize=13, fontweight='bold', color='#E74C3C',
               transform=ax.transAxes)
        y_pos -= 0.05

        advantages = [
            {
                'title': '1. Only BI Tool with Conversational AI as Primary Interface',
                'description': 'Competitors added AI as a feature. We built AI-first. '
                              'Business owners can literally just ask questions.'
            },
            {
                'title': '2. Only BI Tool with Built-in Fraud Detection',
                'description': 'Saves customers $25K/year on average. This alone justifies '
                              'the $348/year price tag. No competitor includes this.'
            },
            {
                'title': '3. 10x Cheaper Than Enterprise BI Tools',
                'description': 'Tableau ($840/year), Power BI ($120-240/year for similar features). '
                              'We\'re $348/year with MORE value for small business.'
            },
            {
                'title': '4. Zero Learning Curve',
                'description': 'If you can text, you can use our product. Competitors require '
                              'training, certifications, dedicated analysts.'
            },
            {
                'title': '5. Proactive Insights, Not Reactive Dashboards',
                'description': 'Traditional BI: "Here\'s data, you figure it out." '
                              'Our AI: "Revenue dropped 15% - here\'s why and what to do."'
            }
        ]

        for adv in advantages:
            ax.text(0.12, y_pos, adv['title'],
                   fontsize=10, fontweight='bold', color='#2C3E50',
                   transform=ax.transAxes)
            y_pos -= 0.032

            # Wrap text
            words = adv['description'].split()
            line = ''
            for word in words:
                if len(line + word) < 85:
                    line += word + ' '
                else:
                    ax.text(0.15, y_pos, line,
                           fontsize=8, color='#34495E',
                           transform=ax.transAxes)
                    y_pos -= 0.025
                    line = word + ' '
            if line:
                ax.text(0.15, y_pos, line,
                       fontsize=8, color='#34495E',
                       transform=ax.transAxes)
                y_pos -= 0.025

            y_pos -= 0.015

        pdf.savefig(fig, bbox_inches='tight')
        plt.close()

        # PAGE 7: Go-to-Market & Next Steps
        fig = plt.figure(figsize=(8.5, 11))
        fig.suptitle('GO-TO-MARKET STRATEGY & NEXT STEPS',
                     fontsize=16, fontweight='bold', y=0.96)

        ax = fig.add_subplot(111)
        ax.axis('off')

        y_pos = 0.88

        # Launch phases
        ax.text(0.1, y_pos, 'PHASED LAUNCH STRATEGY',
               fontsize=13, fontweight='bold', color='#3498DB',
               transform=ax.transAxes)
        y_pos -= 0.05

        phases = [
            {
                'phase': 'Phase 1: MVP Development (12 Weeks)',
                'timeline': 'Weeks 1-12',
                'goals': [
                    'Build core product (AI chat, fraud detection, basic BI)',
                    'Deploy to Streamlit Cloud',
                    'Internal testing with sample datasets',
                    'Deliverable: Working prototype'
                ]
            },
            {
                'phase': 'Phase 2: Private Beta (8 Weeks)',
                'timeline': 'Weeks 13-20',
                'goals': [
                    'Recruit 10-20 beta customers (friends, small business communities)',
                    'Gather feedback on usability and value',
                    'Iterate on UX based on real usage',
                    'Deliverable: Product-market fit validation'
                ]
            },
            {
                'phase': 'Phase 3: Public Launch (Ongoing)',
                'timeline': 'Week 21+',
                'goals': [
                    'Launch on Product Hunt, Hacker News',
                    'Content marketing (blog posts, case studies)',
                    'Partner with accounting software',
                    'Paid acquisition (Google Ads, LinkedIn)',
                    'Deliverable: 100 paying customers by Month 6'
                ]
            }
        ]

        for phase_info in phases:
            ax.text(0.12, y_pos, phase_info['phase'],
                   fontsize=11, fontweight='bold', color='#2C3E50',
                   transform=ax.transAxes)
            y_pos -= 0.03

            ax.text(0.15, y_pos, f"Timeline: {phase_info['timeline']}",
                   fontsize=9, style='italic', color='#7F8C8D',
                   transform=ax.transAxes)
            y_pos -= 0.03

            for goal in phase_info['goals']:
                ax.text(0.15, y_pos, f'• {goal}',
                       fontsize=9, color='#34495E',
                       transform=ax.transAxes)
                y_pos -= 0.028

            y_pos -= 0.02

        # Success metrics
        ax.text(0.1, y_pos, 'SUCCESS METRICS',
               fontsize=13, fontweight='bold', color='#27AE60',
               transform=ax.transAxes)
        y_pos -= 0.045

        metrics = [
            ('Month 3 (End of Beta):', '20 active beta users, 80% satisfaction'),
            ('Month 6 (Launch):', '100 paying customers, <15% churn'),
            ('Month 12:', '500 customers, $174K ARR, product-market fit'),
            ('Month 24:', '5,000 customers, $1.74M ARR, profitability'),
            ('Month 36:', '24,000 customers, $8.3M ARR, Series A ready'),
        ]

        for milestone, target in metrics:
            ax.text(0.12, y_pos, milestone,
                   fontsize=10, fontweight='bold', color='#2C3E50',
                   transform=ax.transAxes)
            y_pos -= 0.03
            ax.text(0.15, y_pos, target,
                   fontsize=9, color='#27AE60',
                   transform=ax.transAxes)
            y_pos -= 0.035

        # Investment ask
        y_pos -= 0.02
        ax.text(0.1, y_pos, 'FUNDING REQUIREMENTS (OPTIONAL)',
               fontsize=13, fontweight='bold', color='#E74C3C',
               transform=ax.transAxes)
        y_pos -= 0.045

        ax.text(0.12, y_pos, 'Bootstrap Path: $0 investment needed',
               fontsize=10, fontweight='bold', color='#27AE60',
               transform=ax.transAxes)
        y_pos -= 0.03

        bootstrap = [
            '• Development: Solo founder or small team (sweat equity)',
            '• Infrastructure: <$100/month (Streamlit Cloud, Anthropic API)',
            '• Marketing: Organic (content, Product Hunt, communities)',
            '• Timeline: 6 months to first revenue',
            '• Risk: Slower growth, but profitable from Day 1'
        ]

        for item in bootstrap:
            ax.text(0.15, y_pos, item,
                   fontsize=9, color='#34495E',
                   transform=ax.transAxes)
            y_pos -= 0.028

        y_pos -= 0.02
        ax.text(0.12, y_pos, 'Seed Round: $500K to accelerate growth',
               fontsize=10, fontweight='bold', color='#3498DB',
               transform=ax.transAxes)
        y_pos -= 0.03

        seed_use = [
            '• Engineering team: $250K (2 engineers x 12 months)',
            '• Sales & marketing: $150K (customer acquisition)',
            '• Infrastructure & tools: $50K',
            '• Founder salary: $50K (living expenses)',
            '• Timeline: 12 months to $1M ARR',
            '• Risk: Dilution, but 10x faster growth'
        ]

        for item in seed_use:
            ax.text(0.15, y_pos, item,
                   fontsize=9, color='#34495E',
                   transform=ax.transAxes)
            y_pos -= 0.028

        # Next steps
        y_pos -= 0.02
        ax.text(0.1, y_pos, 'IMMEDIATE NEXT STEPS',
               fontsize=13, fontweight='bold', color='#9B59B6',
               transform=ax.transAxes)
        y_pos -= 0.045

        next_steps = [
            '1. Build MVP proof-of-concept (2 weeks)',
            '2. Demo to 10 small business owners for feedback',
            '3. If positive: Commit to 12-week development roadmap',
            '4. Launch beta with 20 customers',
            '5. Iterate to product-market fit',
            '6. Scale customer acquisition'
        ]

        for step in next_steps:
            ax.text(0.12, y_pos, step,
                   fontsize=10, fontweight='bold', color='#2C3E50',
                   transform=ax.transAxes)
            y_pos -= 0.035

        pdf.savefig(fig, bbox_inches='tight')
        plt.close()

        print(f"\n✓ Business Overview PDF generated: {output_file}")

    # Get file size
    import os
    file_size = os.path.getsize(output_file) / 1024
    print(f"  Pages: 7")
    print(f"  Size: {file_size:.0f} KB")

if __name__ == "__main__":
    print("\n" + "="*70)
    print("GENERATING BUSINESS OVERVIEW FOR STAKEHOLDERS")
    print("="*70)
    create_business_pdf()
    print("\n" + "="*70)
    print("COMPLETE")
    print("="*70)
