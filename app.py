#!/usr/bin/env python3
"""
Arafis BI Dashboard - Web Interface
AI-powered business intelligence for Nigerian restaurants
"""

import dash
from dash import html, dcc, Input, Output, State, callback, ctx
import dash_bootstrap_components as dbc
from dash.exceptions import PreventUpdate
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import duckdb
import os
from datetime import datetime, timedelta
import json
from dotenv import load_dotenv
import google.generativeai as genai

from business_functions import BusinessIntelligence
from moniepoint_converter import extract_transactions, extract_entities, create_anonymization_maps, anonymize_transaction
from categorize_transactions import categorize_transaction, standardize_narrative
import tempfile
from pathlib import Path
import base64
import io

# Load environment
load_dotenv('.env.local')

# Initialize
app = dash.Dash(
    __name__,
    external_stylesheets=[dbc.themes.BOOTSTRAP, dbc.icons.FONT_AWESOME],
    suppress_callback_exceptions=True,
    title="Arafis BI - Restaurant Intelligence"
)

# Database path (connection created on-demand to avoid locks)
DB_PATH = 'data/restaurant.duckdb'

def get_db_connection():
    """Get database connection (lazy loading)"""
    return duckdb.connect(DB_PATH, read_only=False)

def get_bi():
    """Get BI instance with connection"""
    return BusinessIntelligence(connection=get_db_connection())

# Configure Gemini
genai.configure(api_key=os.getenv('GEMINI_API_KEY'))
MODEL_NAME = 'gemini-2.5-flash'

# App Layout
app.layout = dbc.Container([
    dcc.Store(id='conversation-store', data=[]),

    # Header
    dbc.Row([
        dbc.Col([
            html.H1([
                html.I(className="fas fa-utensils me-3"),
                "Arafis BI Dashboard"
            ], className="text-primary mb-0"),
            html.P("AI-Powered Business Intelligence for Nigerian Restaurants",
                   className="text-muted")
        ])
    ], className="mb-4 mt-3"),

    # Executive Dashboard
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H6("Total Revenue", className="text-muted mb-2"),
                    html.H3(id="total-revenue", children="₦0", className="text-success mb-0"),
                    html.Small(id="revenue-period", className="text-muted")
                ])
            ], className="shadow-sm")
        ], width=3),

        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H6("Top Customer", className="text-muted mb-2"),
                    html.H6(id="top-customer-name", children="—", className="mb-1"),
                    html.Small(id="top-customer-amount", className="text-success")
                ])
            ], className="shadow-sm")
        ], width=3),

        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H6("Transactions", className="text-muted mb-2"),
                    html.H3(id="total-transactions", children="0", className="mb-0"),
                    html.Small("All time", className="text-muted")
                ])
            ], className="shadow-sm")
        ], width=3),

        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H6("Fraud Alerts", className="text-muted mb-2"),
                    html.H3(id="fraud-count", children="0", className="mb-0"),
                    html.Small("High risk", className="text-muted")
                ])
            ], className="shadow-sm border-danger")
        ], width=3),
    ], className="mb-4"),

    # Main Content - Tabs
    dbc.Tabs([
        # Chat Tab
        dbc.Tab(label="💬 Chat Assistant", tab_id="chat", children=[
            dbc.Row([
                dbc.Col([
                    # Chat history
                    dbc.Card([
                        dbc.CardBody([
                            html.Div(id="chat-history",
                                    style={"height": "500px", "overflowY": "scroll"},
                                    children=[
                                        html.Div([
                                            html.I(className="fas fa-robot me-2 text-primary"),
                                            html.Span("Hello! I'm your AI business intelligence assistant. Ask me anything about your restaurant data!",
                                                     className="text-muted")
                                        ], className="p-3 mb-2 bg-light rounded")
                                    ])
                        ])
                    ], className="shadow-sm mb-3"),

                    # Input area
                    dbc.InputGroup([
                        dbc.Input(
                            id="chat-input",
                            placeholder="Ask about customers, revenue, fraud detection...",
                            type="text"
                        ),
                        dbc.Button(
                            [html.I(className="fas fa-paper-plane")],
                            id="chat-submit",
                            color="primary"
                        )
                    ])
                ], width=12)
            ], className="mt-3"),

            # Visualization area
            dbc.Row([
                dbc.Col([
                    html.Div(id="chat-visualization")
                ], width=12)
            ], className="mt-3")
        ]),

        # Upload Tab
        dbc.Tab(label="📄 Upload Statements", tab_id="upload", children=[
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H5("Upload Moniepoint PDF Statement", className="mb-3"),
                            dcc.Upload(
                                id='upload-pdf',
                                children=html.Div([
                                    html.I(className="fas fa-cloud-upload-alt fa-3x mb-3 text-primary"),
                                    html.Br(),
                                    'Drag and Drop or ',
                                    html.A('Select PDF File', className="text-primary fw-bold")
                                ]),
                                style={
                                    'width': '100%',
                                    'height': '200px',
                                    'lineHeight': '200px',
                                    'borderWidth': '2px',
                                    'borderStyle': 'dashed',
                                    'borderRadius': '10px',
                                    'textAlign': 'center',
                                    'backgroundColor': '#f8f9fa'
                                },
                                multiple=False
                            ),
                            html.Div(id='upload-status', className="mt-3")
                        ])
                    ], className="shadow-sm")
                ], width=12)
            ], className="mt-3")
        ]),

        # Analytics Tab
        dbc.Tab(label="📊 Analytics", tab_id="analytics", children=[
            # Date Filter
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.Label("Date Range:", className="fw-bold mb-2"),
                            dbc.Select(
                                id="date-filter",
                                options=[
                                    {"label": "All Time", "value": "all"},
                                    {"label": "Last 30 Days", "value": "30"},
                                    {"label": "Last 60 Days", "value": "60"},
                                    {"label": "Last 90 Days", "value": "90"},
                                    {"label": "This Month", "value": "this_month"},
                                    {"label": "Last Month", "value": "last_month"},
                                ],
                                value="all",
                                className="mb-0"
                            )
                        ])
                    ], className="shadow-sm")
                ], width=3)
            ], className="mt-3 mb-3"),

            # Row 1: Revenue Trend & Customer Segments
            dbc.Row([
                dbc.Col([
                    html.Div(id="revenue-trend-chart")
                ], width=6),
                dbc.Col([
                    html.Div(id="customer-segments-chart")
                ], width=6)
            ], className="mb-3"),

            # Row 2: Top Customers
            dbc.Row([
                dbc.Col([
                    html.Div(id="top-customers-chart")
                ], width=12)
            ], className="mb-3"),

            # Row 3: Day of Week & Hour of Day
            dbc.Row([
                dbc.Col([
                    html.Div(id="day-of-week-chart")
                ], width=6),
                dbc.Col([
                    html.Div(id="hour-of-day-chart")
                ], width=6)
            ], className="mb-3"),

            # Row 4: Day of Month & Top Revenue Days
            dbc.Row([
                dbc.Col([
                    html.Div(id="day-of-month-chart")
                ], width=6),
                dbc.Col([
                    html.Div(id="top-days-chart")
                ], width=6)
            ], className="mb-3")
        ])
    ], id="main-tabs", active_tab="chat", className="mb-3"),

    # Interval for dashboard refresh
    dcc.Interval(id='dashboard-interval', interval=30000, n_intervals=0)

], fluid=True, className="p-4")


# ============================================================================
# CALLBACKS
# ============================================================================

@callback(
    [Output("total-revenue", "children"),
     Output("revenue-period", "children"),
     Output("top-customer-name", "children"),
     Output("top-customer-amount", "children"),
     Output("total-transactions", "children"),
     Output("fraud-count", "children")],
    [Input("dashboard-interval", "n_intervals"),
     Input("upload-status", "children")]
)
def update_dashboard_metrics(n, upload_status):
    """Update executive dashboard metrics"""

    bi = get_bi()
    con = get_db_connection()

    try:
        # Total revenue (last 30 days)
        revenue_df = bi.get_revenue_trends(days_back=30, group_by='day')
        total_revenue = revenue_df['revenue'].sum() if len(revenue_df) > 0 else 0
        revenue_text = f"₦{total_revenue:,.0f}"
        period_text = "Last 30 days"

        # Top customer
        customers_df = bi.get_top_customers(limit=1, min_revenue=0)
        if len(customers_df) > 0:
            top_customer = customers_df.iloc[0]
            top_name = top_customer['customer_name'][:30]
            top_amount = f"₦{top_customer['total_revenue']:,.0f}"
        else:
            top_name = "—"
            top_amount = ""

        # Total transactions
        total_txn = con.execute("SELECT COUNT(*) as count FROM transactions").fetchone()[0]

        # Fraud alerts
        fraud_df = bi.get_suspicious_transactions(min_risk_score=70, limit=1000)
        fraud_count = len(fraud_df)

        return revenue_text, period_text, top_name, top_amount, f"{total_txn:,}", str(fraud_count)
    finally:
        con.close()


@callback(
    [Output("chat-history", "children"),
     Output("chat-visualization", "children"),
     Output("chat-input", "value"),
     Output("conversation-store", "data")],
    [Input("chat-submit", "n_clicks")],
    [State("chat-input", "value"),
     State("chat-history", "children"),
     State("conversation-store", "data")]
)
def handle_chat(n_clicks, user_input, chat_history, conversation):
    """Handle chat interaction with Gemini"""

    if not n_clicks or not user_input:
        raise PreventUpdate

    # Add user message to chat
    user_msg = html.Div([
        html.I(className="fas fa-user me-2 text-success"),
        html.Span(user_input, className="fw-bold")
    ], className="p-3 mb-2 bg-light rounded")

    chat_history = chat_history or []
    chat_history.append(user_msg)

    bi = get_bi()

    # Define tools for Gemini
    tools = [
        {
            "name": "get_top_customers",
            "description": "Get top customers by revenue with detailed analysis",
            "parameters": {
                "type_": "OBJECT",
                "properties": {
                    "limit": {"type_": "INTEGER", "description": "Number of customers (default: 10)"},
                    "min_revenue": {"type_": "NUMBER", "description": "Minimum revenue in Naira (default: 0)"}
                }
            }
        },
        {
            "name": "get_suspicious_transactions",
            "description": "Get suspicious transactions with risk scoring",
            "parameters": {
                "type_": "OBJECT",
                "properties": {
                    "min_risk_score": {"type_": "INTEGER", "description": "Minimum risk score 0-100 (default: 50)"},
                    "limit": {"type_": "INTEGER", "description": "Max results (default: 20)"}
                }
            }
        },
        {
            "name": "get_revenue_trends",
            "description": "Get revenue trends over time",
            "parameters": {
                "type_": "OBJECT",
                "properties": {
                    "days_back": {"type_": "INTEGER", "description": "Days to look back (default: 30)"},
                    "group_by": {"type_": "STRING", "description": "day, week, or month (default: day)"}
                }
            }
        },
        {
            "name": "get_customer_cohorts",
            "description": "Segment customers by spending (VIP, Premium, Regular, etc.)",
            "parameters": {
                "type_": "OBJECT",
                "properties": {}
            }
        }
    ]

    system_instruction = f"""You are a business intelligence assistant for a Nigerian restaurant.

TODAY'S DATE: {datetime.now().strftime('%Y-%m-%d')}

You MUST use the available tools to answer questions. When asked about:
- Customers → CALL get_top_customers()
- Fraud/suspicious → CALL get_suspicious_transactions()
- Revenue trends → CALL get_revenue_trends()
- Customer segments → CALL get_customer_cohorts()

Provide insights with Nigerian Naira (₦) formatting and actionable recommendations."""

    try:
        # Call Gemini
        model = genai.GenerativeModel(
            model_name=MODEL_NAME,
            tools=tools,
            system_instruction=system_instruction
        )

        chat = model.start_chat(history=conversation)
        response = chat.send_message(user_input, generation_config=genai.types.GenerationConfig(temperature=0.1))

        visualization = None

        # Check for function call
        if response.candidates[0].content.parts:
            first_part = response.candidates[0].content.parts[0]

            if hasattr(first_part, 'function_call') and first_part.function_call:
                function_call = first_part.function_call
                function_name = function_call.name
                function_args = dict(function_call.args)

                # Execute function
                if function_name == "get_top_customers":
                    limit = int(function_args.get("limit", 10))
                    min_revenue = float(function_args.get("min_revenue", 0))
                    df = bi.get_top_customers(limit, min_revenue)

                    # Create visualization
                    visualization = create_customer_chart(df)

                elif function_name == "get_suspicious_transactions":
                    min_risk = int(function_args.get("min_risk_score", 50))
                    limit = int(function_args.get("limit", 20))
                    df = bi.get_suspicious_transactions(min_risk, limit)

                    visualization = create_fraud_chart(df)

                elif function_name == "get_revenue_trends":
                    days_back = int(function_args.get("days_back", 30))
                    group_by = function_args.get("group_by", "day")
                    df = bi.get_revenue_trends(days_back, group_by)

                    visualization = create_revenue_chart(df, group_by)

                elif function_name == "get_customer_cohorts":
                    df = bi.get_customer_cohorts()

                    visualization = create_cohort_chart(df)

                # Send result back to Gemini
                data_summary = df.to_string(index=False)
                function_response = genai.protos.Part(
                    function_response=genai.protos.FunctionResponse(
                        name=function_name,
                        response={"result": data_summary}
                    )
                )

                response = chat.send_message(function_response)
                answer = response.text
            else:
                answer = first_part.text if hasattr(first_part, 'text') else "I'm not sure how to respond."
        else:
            answer = "I couldn't process that question."

        # Add AI response to chat
        ai_msg = html.Div([
            html.I(className="fas fa-robot me-2 text-primary"),
            html.Div(answer, className="mb-0", style={"whiteSpace": "pre-wrap"})
        ], className="p-3 mb-2 bg-primary bg-opacity-10 rounded")

        chat_history.append(ai_msg)

        # Update conversation history
        conversation.append({"role": "user", "parts": [user_input]})
        conversation.append({"role": "model", "parts": [answer]})

    except Exception as e:
        error_msg = html.Div([
            html.I(className="fas fa-exclamation-triangle me-2 text-danger"),
            html.Span(f"Error: {str(e)}")
        ], className="p-3 mb-2 bg-danger bg-opacity-10 rounded")
        chat_history.append(error_msg)

    return chat_history, visualization, "", conversation


@callback(
    [Output("revenue-trend-chart", "children"),
     Output("customer-segments-chart", "children"),
     Output("top-customers-chart", "children"),
     Output("day-of-week-chart", "children"),
     Output("hour-of-day-chart", "children"),
     Output("day-of-month-chart", "children"),
     Output("top-days-chart", "children")],
    [Input("dashboard-interval", "n_intervals"),
     Input("main-tabs", "active_tab"),
     Input("date-filter", "value")]
)
def update_analytics_charts(n, active_tab, date_filter):
    """Update analytics tab charts with date filtering"""

    if active_tab != "analytics":
        raise PreventUpdate

    bi = get_bi()
    con = get_db_connection()

    try:
        # Calculate date range based on filter
        start_date, end_date = get_date_range(date_filter, con)

        # Revenue trend
        if date_filter == "all":
            revenue_df = bi.get_revenue_trends(days_back=90, group_by='day')
        else:
            days = get_days_back(date_filter, con)
            revenue_df = bi.get_revenue_trends(days_back=days, group_by='day')
        revenue_chart = create_revenue_chart(revenue_df, 'day')

        # Customer segments
        cohort_df = bi.get_customer_cohorts()
        segment_chart = create_cohort_chart(cohort_df)

        # Top customers
        customers_df = bi.get_top_customers(limit=15, min_revenue=0)
        customers_chart = create_customer_chart(customers_df)

        # Day of week analysis
        dow_df = bi.get_revenue_by_day_of_week(start_date, end_date)
        dow_chart = create_day_of_week_chart(dow_df)

        # Hour of day analysis
        hour_df = bi.get_revenue_by_hour(start_date, end_date)
        hour_chart = create_hour_of_day_chart(hour_df)

        # Day of month analysis
        dom_df = bi.get_revenue_by_day_of_month(start_date, end_date)
        dom_chart = create_day_of_month_chart(dom_df)

        # Top revenue days
        top_days_df = bi.get_top_revenue_days(limit=10, start_date=start_date, end_date=end_date)
        top_days_chart = create_top_days_chart(top_days_df)

        return revenue_chart, segment_chart, customers_chart, dow_chart, hour_chart, dom_chart, top_days_chart
    except Exception as e:
        error_msg = dbc.Alert(f"Error loading charts: {str(e)}", color="danger")
        return error_msg, error_msg, error_msg, error_msg, error_msg, error_msg, error_msg
    finally:
        con.close()


@callback(
    Output("upload-status", "children"),
    Input("upload-pdf", "contents"),
    State("upload-pdf", "filename")
)
def handle_pdf_upload(contents, filename):
    """Handle PDF upload and processing"""

    if not contents:
        raise PreventUpdate

    con = get_db_connection()

    try:
        # Decode PDF
        content_type, content_string = contents.split(',')
        decoded = base64.b64decode(content_string)

        # Save to temp file
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp:
            tmp.write(decoded)
            tmp_path = tmp.name

        # Extract transactions
        transactions = extract_transactions(tmp_path)

        if not transactions:
            return dbc.Alert("No transactions found in PDF", color="warning")

        # Categorize
        df = pd.DataFrame(transactions)
        df[['category', 'subcategory', 'direction', 'party_role']] = df.apply(
            lambda row: pd.Series(categorize_transaction(row)), axis=1
        )

        # Add to database
        con.execute("""
            INSERT INTO transactions (date, narration, debit, credit, balance, category)
            SELECT
                CAST(date AS TIMESTAMP) as date,
                narration,
                debit,
                credit,
                balance,
                category
            FROM df
        """)

        # Clean up
        os.unlink(tmp_path)

        return dbc.Alert([
            html.I(className="fas fa-check-circle me-2"),
            f"Successfully processed {len(transactions)} transactions from {filename}"
        ], color="success")

    except Exception as e:
        return dbc.Alert([
            html.I(className="fas fa-exclamation-triangle me-2"),
            f"Error processing PDF: {str(e)}"
        ], color="danger")
    finally:
        con.close()


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def get_date_range(date_filter, con):
    """Convert date filter selection to start_date, end_date"""
    from datetime import datetime, timedelta
    from dateutil.relativedelta import relativedelta

    if date_filter == "all":
        return None, None

    today = datetime.now().date()

    if date_filter == "30":
        start_date = (today - timedelta(days=30)).isoformat()
        end_date = today.isoformat()
    elif date_filter == "60":
        start_date = (today - timedelta(days=60)).isoformat()
        end_date = today.isoformat()
    elif date_filter == "90":
        start_date = (today - timedelta(days=90)).isoformat()
        end_date = today.isoformat()
    elif date_filter == "this_month":
        start_date = today.replace(day=1).isoformat()
        end_date = today.isoformat()
    elif date_filter == "last_month":
        first_of_this_month = today.replace(day=1)
        first_of_last_month = first_of_this_month - relativedelta(months=1)
        last_of_last_month = first_of_this_month - timedelta(days=1)
        start_date = first_of_last_month.isoformat()
        end_date = last_of_last_month.isoformat()
    else:
        return None, None

    return start_date, end_date


def get_days_back(date_filter, con):
    """Get number of days to look back based on filter"""
    if date_filter == "30":
        return 30
    elif date_filter == "60":
        return 60
    elif date_filter == "90":
        return 90
    elif date_filter == "this_month":
        from datetime import datetime
        today = datetime.now().date()
        return today.day
    elif date_filter == "last_month":
        return 31
    else:
        return 90


# ============================================================================
# CHART GENERATORS
# ============================================================================

def create_customer_chart(df):
    """Create bar chart for top customers"""
    if df is None or len(df) == 0:
        return None

    fig = px.bar(
        df.head(10),
        x='customer_name',
        y='total_revenue',
        title='Top 10 Customers by Revenue',
        labels={'total_revenue': 'Revenue (₦)', 'customer_name': 'Customer'},
        color='total_revenue',
        color_continuous_scale='Greens'
    )
    fig.update_layout(xaxis_tickangle=-45, height=400)

    return dcc.Graph(figure=fig)


def create_fraud_chart(df):
    """Create scatter plot for fraud detection"""
    if df is None or len(df) == 0:
        return None

    fig = px.scatter(
        df.head(20),
        x='date',
        y='amount',
        size='risk_score',
        color='risk_score',
        hover_data=['narration', 'risk_reasons'],
        title='Suspicious Transactions (Risk Score)',
        labels={'amount': 'Amount (₦)', 'risk_score': 'Risk Score'},
        color_continuous_scale='Reds'
    )
    fig.update_layout(height=400)

    return dcc.Graph(figure=fig)


def create_revenue_chart(df, group_by):
    """Create line chart for revenue trends"""
    if df is None or len(df) == 0:
        return None

    fig = px.line(
        df,
        x='period',
        y='revenue',
        title=f'Revenue Trend ({group_by.capitalize()})',
        labels={'revenue': 'Revenue (₦)', 'period': 'Period'},
        markers=True
    )
    fig.update_traces(line_color='#28a745', line_width=3)
    fig.update_layout(height=400)

    return dcc.Graph(figure=fig)


def create_cohort_chart(df):
    """Create pie chart for customer cohorts"""
    if df is None or len(df) == 0:
        return None

    fig = px.pie(
        df,
        values='customer_count',
        names='cohort',
        title='Customer Segmentation',
        color_discrete_sequence=px.colors.sequential.Greens
    )
    fig.update_layout(height=400)

    return dcc.Graph(figure=fig)


def create_day_of_week_chart(df):
    """Create bar chart for revenue by day of week"""
    if df is None or len(df) == 0:
        return dbc.Alert("No data available", color="info")

    fig = px.bar(
        df,
        x='day_of_week',
        y='total_revenue',
        title='Revenue by Day of Week',
        labels={'total_revenue': 'Revenue (₦)', 'day_of_week': 'Day'},
        color='total_revenue',
        color_continuous_scale='Blues',
        text='transaction_count'
    )
    fig.update_traces(texttemplate='%{text} txns', textposition='outside')
    fig.update_layout(height=400, showlegend=False)

    return dcc.Graph(figure=fig)


def create_hour_of_day_chart(df):
    """Create line chart for revenue by hour of day"""
    if df is None or len(df) == 0:
        return dbc.Alert("No data available", color="info")

    fig = px.bar(
        df,
        x='hour',
        y='total_revenue',
        title='Revenue by Hour of Day',
        labels={'total_revenue': 'Revenue (₦)', 'hour': 'Hour (24h)'},
        color='total_revenue',
        color_continuous_scale='Oranges'
    )
    fig.update_layout(height=400, showlegend=False)
    fig.update_xaxes(tickmode='linear', tick0=0, dtick=1)

    return dcc.Graph(figure=fig)


def create_day_of_month_chart(df):
    """Create bar chart for revenue by day of month"""
    if df is None or len(df) == 0:
        return dbc.Alert("No data available", color="info")

    fig = px.bar(
        df,
        x='day_of_month',
        y='total_revenue',
        title='Revenue by Day of Month',
        labels={'total_revenue': 'Revenue (₦)', 'day_of_month': 'Day'},
        color='total_revenue',
        color_continuous_scale='Purples'
    )
    fig.update_layout(height=400, showlegend=False)
    fig.update_xaxes(tickmode='linear', tick0=1, dtick=1)

    return dcc.Graph(figure=fig)


def create_top_days_chart(df):
    """Create table for top revenue days"""
    if df is None or len(df) == 0:
        return dbc.Alert("No data available", color="info")

    # Format the data for display
    df_display = df.copy()
    df_display['date'] = pd.to_datetime(df_display['date']).dt.strftime('%Y-%m-%d')
    df_display['total_revenue'] = df_display['total_revenue'].apply(lambda x: f"₦{x:,.0f}")
    df_display['avg_transaction'] = df_display['avg_transaction'].apply(lambda x: f"₦{x:,.0f}")
    df_display['largest_transaction'] = df_display['largest_transaction'].apply(lambda x: f"₦{x:,.0f}")

    # Create table
    table = dbc.Table.from_dataframe(
        df_display[['date', 'day_of_week', 'total_revenue', 'transaction_count', 'largest_transaction']],
        striped=True,
        bordered=True,
        hover=True,
        size='sm',
        style={'fontSize': '0.9rem'}
    )

    return html.Div([
        html.H5("Top 10 Revenue Days", className="mb-3"),
        table
    ])


# ============================================================================
# RUN
# ============================================================================

if __name__ == '__main__':
    print("\n" + "="*70)
    print("🍽️  ARAFIS BI DASHBOARD - STARTING")
    print("="*70)
    print(f"✓ Database: {DB_PATH}")
    print(f"✓ AI Model: {MODEL_NAME}")
    print(f"\n🌐 Access the dashboard at: http://localhost:8050")
    print("="*70 + "\n")

    app.run(debug=True, host='0.0.0.0', port=8050)
