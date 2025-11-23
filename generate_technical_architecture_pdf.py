#!/usr/bin/env python3
"""
Generate Technical Architecture PDF
Comprehensive technical documentation for AI-powered BI platform
"""

import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import matplotlib.patches as mpatches
from datetime import datetime

def create_technical_pdf():
    """Generate technical architecture documentation"""

    output_file = 'statements/TECHNICAL_ARCHITECTURE.pdf'

    with PdfPages(output_file) as pdf:

        # PAGE 1: Cover Page
        fig = plt.figure(figsize=(8.5, 11))
        fig.patch.set_facecolor('white')

        # Title
        fig.text(0.5, 0.75, 'AI-POWERED BUSINESS INTELLIGENCE\n& FRAUD DETECTION PLATFORM',
                ha='center', fontsize=20, fontweight='bold', color='#2C3E50')

        fig.text(0.5, 0.68, 'Technical Architecture & Implementation Guide',
                ha='center', fontsize=14, style='italic', color='#7F8C8D')

        # Version info
        fig.text(0.5, 0.55, f'Version 1.0 | {datetime.now().strftime("%B %Y")}',
                ha='center', fontsize=10, color='#95A5A6')

        # Document type badge
        fig.text(0.5, 0.50, 'TECHNICAL SPECIFICATION',
                ha='center', fontsize=12, fontweight='bold', color='white',
                bbox=dict(boxstyle='round,pad=0.8', facecolor='#3498DB', linewidth=2))

        # Target audience
        y_pos = 0.38
        fig.text(0.5, y_pos, 'INTENDED AUDIENCE',
                ha='center', fontsize=11, fontweight='bold', color='#2C3E50')
        y_pos -= 0.05
        audiences = [
            'Software Engineers & Architects',
            'Data Scientists & ML Engineers',
            'DevOps & Infrastructure Teams',
            'Technical Product Managers'
        ]
        for audience in audiences:
            fig.text(0.5, y_pos, f'• {audience}',
                    ha='center', fontsize=9, color='#34495E')
            y_pos -= 0.035

        # Document sections
        y_pos -= 0.05
        fig.text(0.5, y_pos, 'DOCUMENT CONTENTS',
                ha='center', fontsize=11, fontweight='bold', color='#2C3E50')
        y_pos -= 0.05
        sections = [
            '1. System Architecture Overview',
            '2. Technology Stack & Rationale',
            '3. Database Design',
            '4. AI Agent Architecture',
            '5. Development Roadmap',
            '6. Implementation Details',
            '7. Deployment & Operations'
        ]
        for section in sections:
            fig.text(0.5, y_pos, section,
                    ha='center', fontsize=9, color='#34495E')
            y_pos -= 0.035

        plt.axis('off')
        pdf.savefig(fig, bbox_inches='tight')
        plt.close()

        # PAGE 2: System Architecture
        fig = plt.figure(figsize=(8.5, 11))
        fig.suptitle('SYSTEM ARCHITECTURE OVERVIEW',
                     fontsize=16, fontweight='bold', y=0.96)

        ax = fig.add_subplot(111)
        ax.axis('off')

        y_pos = 0.90

        # Architecture diagram (text-based)
        architecture_lines = [
            ('PRESENTATION LAYER', '#3498DB', True),
            ('  Streamlit Web Application', '#34495E', False),
            ('    - Chat Interface (Natural Language Input)', '#7F8C8D', False),
            ('    - Dynamic Dashboards & Visualizations', '#7F8C8D', False),
            ('    - Insight Cards (Proactive Alerts)', '#7F8C8D', False),
            ('    - Conversation History Management', '#7F8C8D', False),
            ('', None, False),
            ('AI ORCHESTRATION LAYER', '#E74C3C', True),
            ('  Claude Sonnet 4 (Anthropic API)', '#34495E', False),
            ('    - Natural Language Understanding', '#7F8C8D', False),
            ('    - Query Intent Classification', '#7F8C8D', False),
            ('    - Function Calling / Tool Use', '#7F8C8D', False),
            ('    - Response Generation & Explanation', '#7F8C8D', False),
            ('', None, False),
            ('ANALYSIS ENGINE LAYER', '#F39C12', True),
            ('  1. Structured Query Engine (DuckDB)', '#34495E', False),
            ('     - SQL generation from natural language', '#7F8C8D', False),
            ('     - OLAP queries for BI metrics', '#7F8C8D', False),
            ('     - Aggregations & time-series analysis', '#7F8C8D', False),
            ('', None, False),
            ('  2. Semantic Search Engine (ChromaDB/Qdrant)', '#34495E', False),
            ('     - Vector embeddings of transactions', '#7F8C8D', False),
            ('     - Similarity search & pattern matching', '#7F8C8D', False),
            ('     - Entity resolution & fuzzy matching', '#7F8C8D', False),
            ('', None, False),
            ('  3. Statistical Analysis Engine (Pandas/SciPy)', '#34495E', False),
            ('     - Benford\'s Law fraud detection', '#7F8C8D', False),
            ('     - Entropy & complexity analysis', '#7F8C8D', False),
            ('     - Time series decomposition', '#7F8C8D', False),
            ('', None, False),
            ('DATA PERSISTENCE LAYER', '#27AE60', True),
            ('  - Transaction Database (DuckDB)', '#34495E', False),
            ('  - Vector Store (ChromaDB)', '#34495E', False),
            ('  - Conversation History (SQLite)', '#34495E', False),
            ('  - Insight Cache (Redis - optional)', '#34495E', False),
        ]

        for line, color, is_header in architecture_lines:
            if line == '':
                y_pos -= 0.015
                continue

            fontsize = 11 if is_header else 9
            fontweight = 'bold' if is_header else 'normal'

            ax.text(0.05, y_pos, line,
                   fontsize=fontsize, fontweight=fontweight, color=color,
                   transform=ax.transAxes, family='monospace')
            y_pos -= 0.025 if is_header else 0.022

        pdf.savefig(fig, bbox_inches='tight')
        plt.close()

        # PAGE 3: Technology Stack
        fig = plt.figure(figsize=(8.5, 11))
        fig.suptitle('TECHNOLOGY STACK & RATIONALE',
                     fontsize=16, fontweight='bold', y=0.96)

        ax = fig.add_subplot(111)
        ax.axis('off')

        y_pos = 0.90

        tech_stack = [
            {
                'category': 'FRONTEND FRAMEWORK',
                'tech': 'Streamlit',
                'version': '1.30+',
                'rationale': [
                    'Pure Python - no JavaScript required',
                    'Built-in chat interface (st.chat_input, st.chat_message)',
                    'Rapid prototyping & iteration (hot reload)',
                    'Native support for data visualizations',
                    'Easy deployment to Streamlit Cloud'
                ],
                'alternatives': 'Gradio (simpler), React + FastAPI (more flexible)'
            },
            {
                'category': 'AI MODEL & ORCHESTRATION',
                'tech': 'Claude Sonnet 4 (Anthropic)',
                'version': 'API Latest',
                'rationale': [
                    'Best-in-class reasoning for complex analysis',
                    '200K token context (can see full transaction history)',
                    'Function calling for tool use',
                    'Strong at SQL generation from natural language',
                    'Excellent at explaining complex concepts simply'
                ],
                'alternatives': 'GPT-4 (OpenAI), Llama 3 (self-hosted)'
            },
            {
                'category': 'ANALYTICAL DATABASE',
                'tech': 'DuckDB',
                'version': '0.9+',
                'rationale': [
                    'OLAP-optimized for analytical queries',
                    'Embedded - no separate server required',
                    'Sub-second queries on millions of rows',
                    'Direct CSV ingestion',
                    'Perfect for AI-generated SQL queries'
                ],
                'alternatives': 'PostgreSQL (OLTP focus), ClickHouse (distributed)'
            },
            {
                'category': 'VECTOR DATABASE',
                'tech': 'ChromaDB',
                'version': '0.4+',
                'rationale': [
                    'Embedded Python-native vector store',
                    'Semantic search on transaction narrations',
                    'Fraud pattern similarity matching',
                    'Simple API, minimal setup',
                    'Good for MVP, scales to production'
                ],
                'alternatives': 'Qdrant (production-scale), Pinecone (managed)'
            },
            {
                'category': 'STATISTICAL ANALYSIS',
                'tech': 'Pandas + SciPy + NumPy',
                'version': 'Latest',
                'rationale': [
                    'Industry standard for data analysis',
                    'Rich statistical functions (entropy, chi-square, etc.)',
                    'Integrates with DuckDB for complex operations',
                    'Extensive ecosystem for specialized analysis'
                ],
                'alternatives': 'Polars (faster, Rust-based)'
            },
        ]

        for item in tech_stack:
            # Category header
            ax.text(0.05, y_pos, item['category'],
                   fontsize=11, fontweight='bold', color='#2C3E50',
                   transform=ax.transAxes)
            y_pos -= 0.03

            # Technology name
            ax.text(0.08, y_pos, f"{item['tech']} ({item['version']})",
                   fontsize=10, fontweight='bold', color='#3498DB',
                   transform=ax.transAxes)
            y_pos -= 0.025

            # Rationale
            ax.text(0.08, y_pos, 'Key Benefits:',
                   fontsize=9, style='italic', color='#7F8C8D',
                   transform=ax.transAxes)
            y_pos -= 0.02

            for reason in item['rationale']:
                ax.text(0.10, y_pos, f"- {reason}",
                       fontsize=8, color='#34495E',
                       transform=ax.transAxes)
                y_pos -= 0.018

            # Alternatives
            ax.text(0.08, y_pos, f"Alternatives: {item['alternatives']}",
                   fontsize=8, style='italic', color='#95A5A6',
                   transform=ax.transAxes)
            y_pos -= 0.035

        pdf.savefig(fig, bbox_inches='tight')
        plt.close()

        # PAGE 4: Database Design
        fig = plt.figure(figsize=(8.5, 11))
        fig.suptitle('DATABASE DESIGN & SCHEMA',
                     fontsize=16, fontweight='bold', y=0.96)

        ax = fig.add_subplot(111)
        ax.axis('off')

        y_pos = 0.90

        schema_design = [
            ('DuckDB Schema (Structured Data)', [
                '',
                'TABLE: transactions',
                '  id                UUID PRIMARY KEY',
                '  date              TIMESTAMP NOT NULL',
                '  amount            DECIMAL(15,2) NOT NULL',
                '  type              VARCHAR (CREDIT/DEBIT)',
                '  category          VARCHAR',
                '  narration         TEXT',
                '  balance           DECIMAL(15,2)',
                '  entity_name       VARCHAR (extracted)',
                '  flags             VARCHAR[] (fraud indicators)',
                '  created_at        TIMESTAMP DEFAULT NOW()',
                '',
                'TABLE: entities (customers, employees, vendors)',
                '  id                UUID PRIMARY KEY',
                '  name              VARCHAR NOT NULL',
                '  type              VARCHAR (CUSTOMER/EMPLOYEE/VENDOR)',
                '  total_revenue     DECIMAL(15,2)',
                '  transaction_count INT',
                '  first_seen        TIMESTAMP',
                '  last_seen         TIMESTAMP',
                '  risk_score        INT (0-100)',
                '',
                'TABLE: insights_cache',
                '  id                UUID PRIMARY KEY',
                '  insight_type      VARCHAR',
                '  generated_at      TIMESTAMP',
                '  valid_until       TIMESTAMP',
                '  data              JSON',
                '',
                'INDEXES:',
                '  - transactions(date) for time-range queries',
                '  - transactions(entity_name) for customer analysis',
                '  - transactions(category) for BI metrics',
                '  - transactions(flags) for fraud detection',
            ]),
            ('', []),
            ('ChromaDB Collections (Semantic Data)', [
                '',
                'COLLECTION: transaction_embeddings',
                '  - document: narration text',
                '  - embedding: 384-dim vector (all-MiniLM-L6-v2)',
                '  - metadata: {',
                '      transaction_id: UUID,',
                '      amount: float,',
                '      date: timestamp,',
                '      category: string,',
                '      type: string',
                '    }',
                '',
                'COLLECTION: fraud_patterns',
                '  - document: description of fraud case',
                '  - embedding: behavioral fingerprint',
                '  - metadata: {',
                '      pattern_type: string,',
                '      severity: string,',
                '      indicators: array',
                '    }',
                '',
                'COLLECTION: conversation_history',
                '  - document: user query + AI response',
                '  - embedding: semantic representation',
                '  - metadata: {',
                '      user_id: UUID,',
                '      timestamp: timestamp,',
                '      query_type: string',
                '    }',
            ])
        ]

        for section_title, lines in schema_design:
            if section_title:
                ax.text(0.05, y_pos, section_title,
                       fontsize=11, fontweight='bold', color='#2C3E50',
                       transform=ax.transAxes)
                y_pos -= 0.025

            for line in lines:
                if line == '':
                    y_pos -= 0.015
                    continue

                # Determine indentation and styling
                if line.startswith('TABLE:') or line.startswith('COLLECTION:'):
                    color = '#E74C3C'
                    fontweight = 'bold'
                    fontsize = 9
                elif line.startswith('INDEXES:'):
                    color = '#F39C12'
                    fontweight = 'bold'
                    fontsize = 9
                elif '  - ' in line[:4]:
                    color = '#7F8C8D'
                    fontweight = 'normal'
                    fontsize = 8
                else:
                    color = '#34495E'
                    fontweight = 'normal'
                    fontsize = 8

                ax.text(0.08, y_pos, line,
                       fontsize=fontsize, fontweight=fontweight, color=color,
                       transform=ax.transAxes, family='monospace')
                y_pos -= 0.018

        pdf.savefig(fig, bbox_inches='tight')
        plt.close()

        # PAGE 5: AI Agent Architecture
        fig = plt.figure(figsize=(8.5, 11))
        fig.suptitle('AI AGENT ARCHITECTURE',
                     fontsize=16, fontweight='bold', y=0.96)

        ax = fig.add_subplot(111)
        ax.axis('off')

        y_pos = 0.90

        agent_sections = [
            ('AGENT WORKFLOW', [
                '1. Query Reception',
                '   User input -> Intent classification',
                '   Determine query type: BI metric, fraud check, explanation, etc.',
                '',
                '2. Context Enrichment',
                '   - Retrieve conversation history (last 5 exchanges)',
                '   - Load relevant cached insights',
                '   - Fetch business metadata (date ranges, entity names)',
                '',
                '3. Tool Selection & Execution',
                '   Agent selects appropriate tools via function calling:',
                '   - run_sql_query() for structured BI queries',
                '   - search_similar_transactions() for pattern matching',
                '   - detect_fraud_patterns() for anomaly detection',
                '   - generate_visualization() for charts',
                '',
                '4. Response Generation',
                '   - Synthesize results from multiple tools',
                '   - Generate natural language explanation',
                '   - Create visualizations if needed',
                '   - Provide actionable recommendations',
                '',
                '5. Feedback Loop',
                '   - Cache insights for future queries',
                '   - Update conversation history',
                '   - Log query patterns for improvement',
            ]),
            ('', []),
            ('AVAILABLE TOOLS (Function Calling)', [
                'run_sql_query(query: str) -> DataFrame',
                '  Execute DuckDB SQL query',
                '  Input: Natural language -> AI generates SQL',
                '  Returns: Query results as structured data',
                '',
                'search_similar_transactions(',
                '  description: str,',
                '  filters: dict,',
                '  limit: int = 10',
                ') -> List[Transaction]',
                '  Vector similarity search on narrations',
                '  Returns: Semantically similar transactions',
                '',
                'detect_fraud_patterns(',
                '  date_range: tuple,',
                '  threshold: int = 70',
                ') -> FraudReport',
                '  Run comprehensive fraud detection',
                '  Returns: Suspicious transactions + analysis',
                '',
                'analyze_business_metrics(',
                '  metric_type: str,',
                '  period: str',
                ') -> MetricsReport',
                '  BI analysis (revenue, customers, growth)',
                '  Returns: Statistical analysis + insights',
                '',
                'generate_visualization(',
                '  data: DataFrame,',
                '  chart_type: str',
                ') -> Figure',
                '  Create charts from data',
                '  Returns: Plotly/Matplotlib figure',
                '',
                'explain_transaction(',
                '  transaction_id: UUID',
                ') -> Explanation',
                '  Deep dive into specific transaction',
                '  Returns: Context, patterns, risk assessment',
            ]),
        ]

        for section_title, lines in agent_sections:
            if section_title:
                ax.text(0.05, y_pos, section_title,
                       fontsize=11, fontweight='bold', color='#2C3E50',
                       transform=ax.transAxes)
                y_pos -= 0.03

            for line in lines:
                if line == '':
                    y_pos -= 0.015
                    continue

                # Styling based on content
                if line[0].isdigit() and line[1] == '.':  # Step numbers
                    color = '#E74C3C'
                    fontweight = 'bold'
                    fontsize = 9
                elif line.startswith('   -'):
                    color = '#7F8C8D'
                    fontweight = 'normal'
                    fontsize = 8
                elif '(' in line and ')' in line and '->' in line:  # Function signatures
                    color = '#3498DB'
                    fontweight = 'bold'
                    fontsize = 8
                else:
                    color = '#34495E'
                    fontweight = 'normal'
                    fontsize = 8

                ax.text(0.08, y_pos, line,
                       fontsize=fontsize, fontweight=fontweight, color=color,
                       transform=ax.transAxes, family='monospace')
                y_pos -= 0.019

        pdf.savefig(fig, bbox_inches='tight')
        plt.close()

        # PAGE 6: Development Roadmap
        fig = plt.figure(figsize=(8.5, 11))
        fig.suptitle('DEVELOPMENT ROADMAP (12 WEEKS)',
                     fontsize=16, fontweight='bold', y=0.96)

        ax = fig.add_subplot(111)
        ax.axis('off')

        y_pos = 0.90

        roadmap = [
            ('PHASE 1: Foundation (Weeks 1-3)', '#3498DB', [
                'Week 1: Data Layer',
                '  - Migrate CSV data to DuckDB',
                '  - Design & implement core schema',
                '  - Build data import pipeline',
                '  - Performance testing (query benchmarks)',
                '',
                'Week 2: Basic Dashboard',
                '  - Streamlit app skeleton',
                '  - File upload & data ingestion UI',
                '  - Basic metrics dashboard (revenue, trends)',
                '  - Simple filtering (date, category)',
                '',
                'Week 3: Vector Database',
                '  - ChromaDB setup & integration',
                '  - Transaction embedding pipeline',
                '  - Semantic search API',
                '  - Similarity finder testing',
            ]),
            ('PHASE 2: AI Integration (Weeks 4-6)', '#E74C3C', [
                'Week 4: Claude Integration',
                '  - Anthropic API setup & authentication',
                '  - Function calling framework',
                '  - SQL generation from NL (text-to-SQL)',
                '  - Basic chat interface in Streamlit',
                '',
                'Week 5: Analysis Tools',
                '  - Wrap fraud detection as callable functions',
                '  - Wrap BI analysis as callable functions',
                '  - Wrap complexity analysis as callable functions',
                '  - Chart generation utilities',
                '',
                'Week 6: Conversational UX',
                '  - Full chat UI with message history',
                '  - Conversation memory & context',
                '  - Multi-turn dialogue handling',
                '  - Error handling & clarification requests',
            ]),
            ('PHASE 3: Intelligence (Weeks 7-9)', '#F39C12', [
                'Week 7: Proactive Insights',
                '  - Daily automated analysis jobs',
                '  - Insight cards on dashboard',
                '  - Fraud alert system',
                '  - Anomaly detection engine',
                '',
                'Week 8: Recommendations',
                '  - AI-generated business suggestions',
                '  - Drill-down explanations ("Why?")',
                '  - Customer churn risk alerts',
                '  - Cash flow predictions',
                '',
                'Week 9: Polish & Optimization',
                '  - Visualization improvements',
                '  - Response quality tuning',
                '  - Query performance optimization',
                '  - Comprehensive error handling',
            ]),
            ('PHASE 4: Production (Weeks 10-12)', '#27AE60', [
                'Week 10: Multi-tenant',
                '  - User authentication (OAuth or custom)',
                '  - Multi-tenant database architecture',
                '  - Data isolation per user',
                '  - Usage limits & quotas',
                '',
                'Week 11: Deployment',
                '  - Streamlit Cloud deployment',
                '  - Database persistence strategy',
                '  - Environment variable management',
                '  - Monitoring & logging (Sentry, LogRocket)',
                '',
                'Week 12: Beta Launch',
                '  - Onboard 5-10 beta users',
                '  - Feedback collection & analysis',
                '  - UX iteration based on feedback',
                '  - Documentation & help resources',
            ]),
        ]

        for phase_name, color, tasks in roadmap:
            ax.text(0.05, y_pos, phase_name,
                   fontsize=11, fontweight='bold', color=color,
                   transform=ax.transAxes,
                   bbox=dict(boxstyle='round,pad=0.3', facecolor='white',
                            edgecolor=color, linewidth=1.5))
            y_pos -= 0.035

            for task in tasks:
                if task == '':
                    y_pos -= 0.012
                    continue

                if task.startswith('Week'):
                    fontweight = 'bold'
                    fontsize = 9
                    task_color = '#2C3E50'
                else:
                    fontweight = 'normal'
                    fontsize = 8
                    task_color = '#34495E'

                ax.text(0.08, y_pos, task,
                       fontsize=fontsize, fontweight=fontweight, color=task_color,
                       transform=ax.transAxes)
                y_pos -= 0.02

            y_pos -= 0.015

        pdf.savefig(fig, bbox_inches='tight')
        plt.close()

        # PAGE 7: Implementation Details
        fig = plt.figure(figsize=(8.5, 11))
        fig.suptitle('IMPLEMENTATION DETAILS & CODE STRUCTURE',
                     fontsize=16, fontweight='bold', y=0.96)

        ax = fig.add_subplot(111)
        ax.axis('off')

        y_pos = 0.90

        impl_details = [
            ('PROJECT STRUCTURE', [
                'smart-bi/',
                '  app/',
                '    main.py              # Streamlit entry point',
                '    pages/',
                '      dashboard.py       # Main dashboard',
                '      chat.py            # Chat interface',
                '      insights.py        # Proactive insights',
                '  core/',
                '    agent.py             # AI agent orchestration',
                '    tools.py             # Function calling tools',
                '    database.py          # DuckDB operations',
                '    vector_store.py      # ChromaDB operations',
                '  analysis/',
                '    fraud_detection.py   # Fraud algorithms',
                '    bi_metrics.py        # BI calculations',
                '    complexity.py        # Statistical analysis',
                '  models/',
                '    schemas.py           # Data models',
                '    embeddings.py        # Vector embedding logic',
                '  config/',
                '    settings.py          # Configuration',
                '    prompts.py           # AI prompts library',
                '  tests/',
                '    test_agent.py',
                '    test_tools.py',
                '  data/',
                '    transactions.duckdb',
                '    vectors.chromadb/',
                '  requirements.txt',
                '  README.md',
            ]),
            ('', []),
            ('KEY IMPLEMENTATION PATTERNS', [
                '1. AI Agent Pattern (core/agent.py)',
                '   class SmartBIAgent:',
                '       def __init__(self, anthropic_client, tools):',
                '           self.client = anthropic_client',
                '           self.tools = tools',
                '           self.conversation_history = []',
                '       ',
                '       def process_query(self, user_input):',
                '           # Add to conversation',
                '           # Call Claude with function calling',
                '           # Execute selected tools',
                '           # Generate response',
                '           # Return answer + visualizations',
                '',
                '2. Tool Decorator Pattern (core/tools.py)',
                '   @tool(name="run_sql_query")',
                '   def execute_sql(query: str) -> pd.DataFrame:',
                '       """Execute SQL on DuckDB"""',
                '       return duckdb.query(query).df()',
                '',
                '3. Caching Strategy',
                '   @cache_insight(ttl=3600)  # 1 hour',
                '   def calculate_daily_metrics(date):',
                '       # Expensive computation',
                '       # Cached to avoid recomputation',
                '',
                '4. Streaming Responses',
                '   with st.chat_message("assistant"):',
                '       response_placeholder = st.empty()',
                '       for chunk in agent.stream_response(query):',
                '           response_placeholder.write(chunk)',
            ]),
        ]

        for section_title, lines in impl_details:
            if section_title:
                ax.text(0.05, y_pos, section_title,
                       fontsize=11, fontweight='bold', color='#2C3E50',
                       transform=ax.transAxes)
                y_pos -= 0.03

            for line in lines:
                if line == '':
                    y_pos -= 0.012
                    continue

                # Determine styling
                if line.endswith('/'):  # Directory
                    color = '#3498DB'
                    fontweight = 'bold'
                    fontsize = 8
                elif '.py' in line or '.txt' in line or '.md' in line:  # File
                    color = '#27AE60'
                    fontweight = 'normal'
                    fontsize = 8
                elif line[0].isdigit() and line[1] == '.':  # Numbered items
                    color = '#E74C3C'
                    fontweight = 'bold'
                    fontsize = 9
                elif 'class ' in line or 'def ' in line or '@' in line:  # Code
                    color = '#9B59B6'
                    fontweight = 'normal'
                    fontsize = 7
                else:
                    color = '#34495E'
                    fontweight = 'normal'
                    fontsize = 8

                ax.text(0.08, y_pos, line,
                       fontsize=fontsize, fontweight=fontweight, color=color,
                       transform=ax.transAxes, family='monospace')
                y_pos -= 0.018

        pdf.savefig(fig, bbox_inches='tight')
        plt.close()

        # PAGE 8: Deployment & Operations
        fig = plt.figure(figsize=(8.5, 11))
        fig.suptitle('DEPLOYMENT & OPERATIONS',
                     fontsize=16, fontweight='bold', y=0.96)

        ax = fig.add_subplot(111)
        ax.axis('off')

        y_pos = 0.90

        deployment_info = [
            ('DEPLOYMENT STRATEGY', [
                'MVP Deployment: Streamlit Cloud',
                '  - Free tier for initial testing',
                '  - Easy GitHub integration',
                '  - Automatic deployments on push',
                '  - Built-in secrets management',
                '',
                'Production Deployment: AWS/GCP',
                '  - EC2/Cloud Run for application',
                '  - RDS/Cloud SQL for persistent DuckDB',
                '  - S3/Cloud Storage for backups',
                '  - CloudFront/CDN for static assets',
                '  - Load balancer for high availability',
            ]),
            ('', []),
            ('MONITORING & OBSERVABILITY', [
                'Application Monitoring:',
                '  - Sentry for error tracking',
                '  - LogRocket for session replay',
                '  - Datadog/New Relic for APM',
                '',
                'Key Metrics to Track:',
                '  - Query latency (p50, p95, p99)',
                '  - AI API costs (tokens/request)',
                '  - Database query performance',
                '  - User engagement (queries/session)',
                '  - Error rate & types',
                '  - Fraud detection accuracy (false positive rate)',
            ]),
            ('', []),
            ('SECURITY CONSIDERATIONS', [
                'Data Protection:',
                '  - Encrypt data at rest (AES-256)',
                '  - TLS for data in transit',
                '  - Row-level security (multi-tenant isolation)',
                '  - Regular backups (daily)',
                '',
                'API Security:',
                '  - Rate limiting (100 queries/hour per user)',
                '  - API key rotation',
                '  - Input validation & sanitization',
                '  - SQL injection prevention (parameterized queries)',
                '',
                'Compliance:',
                '  - GDPR compliance (data deletion)',
                '  - SOC 2 Type II (future)',
                '  - Financial data handling best practices',
            ]),
            ('', []),
            ('COST ESTIMATES (per 1000 users)', [
                'Infrastructure:',
                '  - Compute (Cloud Run/EC2): ~$200/month',
                '  - Database storage: ~$50/month',
                '  - CDN & bandwidth: ~$30/month',
                '',
                'AI API Costs:',
                '  - Claude API (avg 50 queries/user/month): ~$500/month',
                '  - Embedding generation: ~$20/month',
                '',
                'Monitoring & Tools:',
                '  - Sentry/LogRocket: ~$100/month',
                '  - Backups & snapshots: ~$20/month',
                '',
                'TOTAL: ~$920/month for 1000 users',
                'Per-user cost: ~$0.92/month',
                'Pricing target: $29/month -> 97% gross margin',
            ]),
        ]

        for section_title, lines in deployment_info:
            if section_title:
                ax.text(0.05, y_pos, section_title,
                       fontsize=11, fontweight='bold', color='#2C3E50',
                       transform=ax.transAxes)
                y_pos -= 0.03

            for line in lines:
                if line == '':
                    y_pos -= 0.012
                    continue

                if ':' in line and not line.startswith('  '):  # Subsection
                    color = '#E74C3C'
                    fontweight = 'bold'
                    fontsize = 9
                elif 'TOTAL:' in line or 'Per-user' in line or 'Pricing' in line:
                    color = '#27AE60'
                    fontweight = 'bold'
                    fontsize = 9
                else:
                    color = '#34495E'
                    fontweight = 'normal'
                    fontsize = 8

                ax.text(0.08, y_pos, line,
                       fontsize=fontsize, fontweight=fontweight, color=color,
                       transform=ax.transAxes)
                y_pos -= 0.02

        pdf.savefig(fig, bbox_inches='tight')
        plt.close()

        print(f"\n✓ Technical Architecture PDF generated: {output_file}")

    # Get file size
    import os
    file_size = os.path.getsize(output_file) / 1024
    print(f"  Pages: 8")
    print(f"  Size: {file_size:.0f} KB")

if __name__ == "__main__":
    print("\n" + "="*70)
    print("GENERATING TECHNICAL ARCHITECTURE DOCUMENTATION")
    print("="*70)
    create_technical_pdf()
    print("\n" + "="*70)
    print("COMPLETE")
    print("="*70)
