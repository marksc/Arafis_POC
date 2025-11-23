#!/usr/bin/env python3
"""
ARAFIS Executive Priority Report Generator - PDF Version
Creates professional PDF report of highest-priority suspicious transactions

Usage: python create_priority_report_pdf.py <path_to_SUSPICIOUS_TRANSACTIONS_REPORT.csv>
"""

import pandas as pd
import numpy as np
from datetime import datetime
import sys
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (SimpleDocTemplate, Table, TableStyle, Paragraph, 
                                Spacer, PageBreak, Image, KeepTogether)
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT, TA_JUSTIFY
from reportlab.pdfgen import canvas

class NumberedCanvas(canvas.Canvas):
    """Canvas with page numbers"""
    def __init__(self, *args, **kwargs):
        canvas.Canvas.__init__(self, *args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_number(num_pages)
            canvas.Canvas.showPage(self)
        canvas.Canvas.save(self)

    def draw_page_number(self, page_count):
        self.setFont("Helvetica", 9)
        self.drawRightString(
            7.5*inch, 0.5*inch,
            f"Page {self._pageNumber} of {page_count}"
        )
        self.drawString(
            0.75*inch, 0.5*inch,
            f"ARAFIS Fraud Detection Report - {datetime.now().strftime('%B %d, %Y')}"
        )

def create_styles():
    """Create custom paragraph styles"""
    styles = getSampleStyleSheet()
    
    # Title style
    styles.add(ParagraphStyle(
        name='CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#1a1a1a'),
        spaceAfter=30,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold'
    ))
    
    # Heading styles
    styles.add(ParagraphStyle(
        name='CustomHeading1',
        parent=styles['Heading1'],
        fontSize=16,
        textColor=colors.HexColor('#2c3e50'),
        spaceAfter=12,
        spaceBefore=12,
        fontName='Helvetica-Bold'
    ))
    
    styles.add(ParagraphStyle(
        name='CustomHeading2',
        parent=styles['Heading2'],
        fontSize=14,
        textColor=colors.HexColor('#34495e'),
        spaceAfter=10,
        spaceBefore=10,
        fontName='Helvetica-Bold'
    ))
    
    styles.add(ParagraphStyle(
        name='CustomHeading3',
        parent=styles['Heading3'],
        fontSize=12,
        textColor=colors.HexColor('#7f8c8d'),
        spaceAfter=8,
        spaceBefore=8,
        fontName='Helvetica-Bold'
    ))
    
    # Alert box style
    styles.add(ParagraphStyle(
        name='AlertBox',
        parent=styles['Normal'],
        fontSize=11,
        textColor=colors.HexColor('#c0392b'),
        spaceAfter=10,
        spaceBefore=10,
        fontName='Helvetica-Bold',
        backColor=colors.HexColor('#fadbd8'),
        borderColor=colors.HexColor('#c0392b'),
        borderWidth=1,
        borderPadding=10
    ))
    
    # Info box style
    styles.add(ParagraphStyle(
        name='InfoBox',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.HexColor('#2980b9'),
        spaceAfter=10,
        spaceBefore=10,
        backColor=colors.HexColor('#d6eaf8'),
        borderColor=colors.HexColor('#2980b9'),
        borderWidth=1,
        borderPadding=8
    ))
    
    return styles

def create_cover_page(df):
    """Create cover page elements"""
    styles = create_styles()
    elements = []
    
    # Title
    elements.append(Spacer(1, 1.5*inch))
    elements.append(Paragraph("FRAUD INVESTIGATION", styles['CustomTitle']))
    elements.append(Paragraph("PRIORITY REPORT", styles['CustomTitle']))
    elements.append(Spacer(1, 0.5*inch))
    
    # Date box
    date_info = f"<b>Report Generated:</b> {datetime.now().strftime('%B %d, %Y at %I:%M %p')}"
    elements.append(Paragraph(date_info, styles['InfoBox']))
    elements.append(Spacer(1, 0.3*inch))
    
    # Key metrics
    critical_high = df[df['Risk_Level'].isin(['CRITICAL', 'HIGH'])]
    
    summary_data = [
        ['CRITICAL FINDINGS', ''],
        ['High-Priority Transactions', f"{len(critical_high):,}"],
        ['Amount at Immediate Risk', f"₦{critical_high['Amount'].sum():,.2f}"],
        ['Total Suspicious Transactions', f"{len(df):,}"],
        ['Total Amount Flagged', f"₦{df['Amount'].sum():,.2f}"],
    ]
    
    summary_table = Table(summary_data, colWidths=[3.5*inch, 2.5*inch])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#c0392b')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 14),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#ecf0f1')),
        ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#95a5a6')),
        ('FONTNAME', (0, 1), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 1), (-1, -1), 11),
        ('ALIGN', (1, 1), (1, -1), 'RIGHT'),
        ('PADDING', (0, 0), (-1, -1), 10),
    ]))
    
    elements.append(summary_table)
    elements.append(Spacer(1, 0.5*inch))
    
    # Confidentiality notice
    notice = """<b>CONFIDENTIAL - INTERNAL USE ONLY</b><br/>
    This report contains sensitive fraud investigation information. 
    Distribution is restricted to authorized management personnel only."""
    elements.append(Paragraph(notice, styles['AlertBox']))
    
    elements.append(PageBreak())
    
    return elements

def create_executive_summary(df):
    """Create executive summary section"""
    styles = create_styles()
    elements = []
    
    elements.append(Paragraph("Executive Summary", styles['CustomHeading1']))
    elements.append(Spacer(1, 0.1*inch))
    
    critical_high = df[df['Risk_Level'].isin(['CRITICAL', 'HIGH'])]
    
    # Key findings
    summary_text = f"""
    This report identifies <b>{len(critical_high)} high-priority suspicious transactions</b> 
    requiring immediate investigation, representing <b>₦{critical_high['Amount'].sum():,.2f}</b> 
    at immediate risk of fraud.
    <br/><br/>
    Analysis of {len(df):,} suspicious transactions flagged ₦{df['Amount'].sum():,.2f} 
    across multiple fraud categories. The highest-risk transactions exhibit multiple 
    red flags including off-hours activity, round-number amounts, and involvement of 
    high-frequency entities.
    """
    elements.append(Paragraph(summary_text, styles['Normal']))
    elements.append(Spacer(1, 0.2*inch))
    
    # Top fraud categories
    elements.append(Paragraph("Primary Fraud Types Detected:", styles['CustomHeading3']))
    
    top_categories = df.groupby('Fraud_Category').agg({
        'Amount': 'sum',
        'Transaction_ID': 'count'
    }).sort_values('Amount', ascending=False).head(5)
    
    category_data = [['Fraud Type', 'Transactions', 'Total Amount']]
    for category, row in top_categories.iterrows():
        category_data.append([
            category.replace('_', ' '),
            str(int(row['Transaction_ID'])),
            f"₦{row['Amount']:,.2f}"
        ])
    
    category_table = Table(category_data, colWidths=[3*inch, 1.5*inch, 1.5*inch])
    category_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#34495e')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
        ('ALIGN', (2, 0), (-1, -1), 'RIGHT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
        ('BACKGROUND', (0, 1), (-1, -1), colors.white),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('FONTSIZE', (0, 1), (-1, -1), 9),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8f9fa')]),
    ]))
    
    elements.append(category_table)
    elements.append(PageBreak())
    
    return elements

def create_top_priority_transactions(df, limit=20):
    """Create top priority transactions section"""
    styles = create_styles()
    elements = []
    
    elements.append(Paragraph(f"Top {limit} Highest-Priority Transactions", styles['CustomHeading1']))
    elements.append(Spacer(1, 0.1*inch))
    
    alert = "⚠️ <b>ACTION REQUIRED:</b> Investigate these transactions immediately"
    elements.append(Paragraph(alert, styles['AlertBox']))
    elements.append(Spacer(1, 0.2*inch))
    
    # Get top transactions
    top_n = df.nlargest(limit, 'Risk_Score').reset_index(drop=True)
    
    for i, row in top_n.iterrows():
        # Transaction header
        risk_color = colors.HexColor('#c0392b') if row['Risk_Level'] == 'CRITICAL' else colors.HexColor('#e67e22')
        
        header_text = f"<b>#{i+1}. Transaction {row['Transaction_ID']} - {row['Risk_Level']} RISK</b> (Score: {row['Risk_Score']})"
        elements.append(Paragraph(header_text, styles['CustomHeading3']))
        
        # Transaction details table
        details_data = [
            ['Date', f"{row['Date']} ({row['Day_of_Week']}) at {row['Time']}"],
            ['Amount', f"₦{row['Amount']:,.2f} ({row['Direction']})"],
            ['Entity', row['Entity']],
            ['Category', f"{row['Category']} / {row['Subcategory']}"],
            ['Fraud Type', row['Fraud_Category'].replace('_', ' ')],
            ['Red Flags', row['Fraud_Indicators'].replace('|', ', ')],
        ]
        
        details_table = Table(details_data, colWidths=[1.5*inch, 4.5*inch])
        details_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#ecf0f1')),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('PADDING', (0, 0), (-1, -1), 6),
        ]))
        
        elements.append(details_table)
        elements.append(Spacer(1, 0.1*inch))
        
        # Description and action
        desc_text = f"<b>Description:</b> {row['Standardized_Description']}"
        elements.append(Paragraph(desc_text, styles['Normal']))
        
        action_text = f"<b>🔍 Recommended Action:</b> {row['Recommended_Action']}"
        elements.append(Paragraph(action_text, styles['InfoBox']))
        
        elements.append(Spacer(1, 0.15*inch))
        
        # Add page break every 3 transactions
        if (i + 1) % 3 == 0 and i < limit - 1:
            elements.append(PageBreak())
    
    elements.append(PageBreak())
    return elements

def create_entity_analysis(df):
    """Create high-risk entities section"""
    styles = create_styles()
    elements = []
    
    elements.append(Paragraph("High-Risk Entities", styles['CustomHeading1']))
    elements.append(Spacer(1, 0.1*inch))
    
    info_text = "Entities with multiple suspicious transactions (potential repeat offenders)"
    elements.append(Paragraph(info_text, styles['Normal']))
    elements.append(Spacer(1, 0.1*inch))
    
    # Group by entity
    entity_summary = df.groupby('Entity').agg({
        'Amount': 'sum',
        'Transaction_ID': 'count',
        'Risk_Score': 'mean'
    }).round(2)
    
    entity_summary.columns = ['Total_Amount', 'Transaction_Count', 'Avg_Risk_Score']
    entity_summary = entity_summary[entity_summary['Transaction_Count'] > 1].sort_values('Total_Amount', ascending=False)
    
    if len(entity_summary) > 0:
        entity_data = [['Rank', 'Entity', 'Suspicious Txns', 'Total Amount', 'Avg Risk']]
        
        for i, (entity, row) in enumerate(entity_summary.head(15).iterrows(), 1):
            entity_name = entity[:35] + "..." if len(entity) > 35 else entity
            entity_data.append([
                str(i),
                entity_name,
                str(int(row['Transaction_Count'])),
                f"₦{row['Total_Amount']:,.0f}",
                f"{row['Avg_Risk_Score']:.0f}"
            ])
        
        entity_table = Table(entity_data, colWidths=[0.5*inch, 2.5*inch, 1*inch, 1.5*inch, 0.8*inch])
        entity_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#34495e')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('ALIGN', (0, 0), (0, -1), 'CENTER'),
            ('ALIGN', (2, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 9),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
            ('BACKGROUND', (0, 1), (-1, -1), colors.white),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8f9fa')]),
        ]))
        
        elements.append(entity_table)
        elements.append(Spacer(1, 0.1*inch))
        
        alert = "⚠️ These entities require thorough background investigation and cross-referencing with employee/supplier databases"
        elements.append(Paragraph(alert, styles['AlertBox']))
    else:
        elements.append(Paragraph("No entities with multiple suspicious transactions found.", styles['Normal']))
    
    elements.append(PageBreak())
    return elements

def create_action_plan(df):
    """Create action plan section"""
    styles = create_styles()
    elements = []
    
    elements.append(Paragraph("Immediate Action Plan", styles['CustomHeading1']))
    elements.append(Spacer(1, 0.1*inch))
    
    critical = df[df['Risk_Level'] == 'CRITICAL']
    high = df[df['Risk_Level'] == 'HIGH']
    medium = df[df['Risk_Level'] == 'MEDIUM']
    
    # Priority 1
    elements.append(Paragraph("Priority 1: CRITICAL RISK (Investigate Today)", styles['CustomHeading2']))
    if len(critical) > 0:
        p1_text = f"""
        <b>{len(critical)} transactions</b> totaling <b>₦{critical['Amount'].sum():,.2f}</b>
        <br/><br/>
        <b>Required Actions:</b>
        <br/>• Review all CRITICAL transactions listed in Top 20 section
        <br/>• Verify authorization for each transaction
        <br/>• Cross-check entities with employee/supplier databases  
        <br/>• Freeze accounts if unauthorized access suspected
        <br/>• Document findings for potential fraud report
        """
        elements.append(Paragraph(p1_text, styles['Normal']))
    else:
        elements.append(Paragraph("No critical risk transactions found.", styles['Normal']))
    
    elements.append(Spacer(1, 0.15*inch))
    
    # Priority 2
    elements.append(Paragraph("Priority 2: HIGH RISK (Investigate This Week)", styles['CustomHeading2']))
    if len(high) > 0:
        p2_text = f"""
        <b>{len(high)} transactions</b> totaling <b>₦{high['Amount'].sum():,.2f}</b>
        <br/><br/>
        <b>Required Actions:</b>
        <br/>• Systematic review of all HIGH risk transactions
        <br/>• Request supporting documentation (invoices, receipts)
        <br/>• Verify identity of high-frequency entities
        <br/>• Compare against historical transaction patterns
        """
        elements.append(Paragraph(p2_text, styles['Normal']))
    else:
        elements.append(Paragraph("No high risk transactions found.", styles['Normal']))
    
    elements.append(Spacer(1, 0.15*inch))
    
    # Priority 3
    elements.append(Paragraph("Priority 3: MEDIUM RISK (Review This Month)", styles['CustomHeading2']))
    if len(medium) > 0:
        p3_text = f"""
        <b>{len(medium)} transactions</b> totaling <b>₦{medium['Amount'].sum():,.2f}</b>
        <br/><br/>
        <b>Required Actions:</b>
        <br/>• Periodic review during monthly reconciliation
        <br/>• Spot-check sample of flagged transactions
        <br/>• Update fraud detection rules based on findings
        """
        elements.append(Paragraph(p3_text, styles['Normal']))
    else:
        elements.append(Paragraph("No medium risk transactions found.", styles['Normal']))
    
    elements.append(PageBreak())
    return elements

def create_financial_summary(df):
    """Create financial summary section"""
    styles = create_styles()
    elements = []
    
    elements.append(Paragraph("Financial Impact Summary", styles['CustomHeading1']))
    elements.append(Spacer(1, 0.1*inch))
    
    # Risk breakdown table
    total_flagged = df['Amount'].sum()
    
    risk_data = [['Risk Category', 'Transactions', 'Total Amount', '% of Total']]
    
    for risk_level in ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW']:
        subset = df[df['Risk_Level'] == risk_level]
        if len(subset) > 0:
            amount = subset['Amount'].sum()
            pct = (amount / total_flagged * 100) if total_flagged > 0 else 0
            risk_data.append([
                risk_level,
                str(len(subset)),
                f"₦{amount:,.2f}",
                f"{pct:.1f}%"
            ])
    
    # Total row
    risk_data.append([
        'TOTAL',
        str(len(df)),
        f"₦{total_flagged:,.2f}",
        '100.0%'
    ])
    
    risk_table = Table(risk_data, colWidths=[1.5*inch, 1.2*inch, 2*inch, 1*inch])
    risk_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#34495e')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
        ('BACKGROUND', (0, 1), (-1, -2), colors.white),
        ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#ecf0f1')),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('FONTSIZE', (0, 1), (-1, -1), 9),
        ('ROWBACKGROUNDS', (0, 1), (-1, -2), [colors.white, colors.HexColor('#f8f9fa')]),
    ]))
    
    elements.append(risk_table)
    elements.append(Spacer(1, 0.2*inch))
    
    # Estimated fraud exposure
    elements.append(Paragraph("Estimated Fraud Exposure", styles['CustomHeading2']))
    
    critical_high = df[df['Risk_Level'].isin(['CRITICAL', 'HIGH'])]['Amount'].sum()
    
    exposure_text = f"""
    <b>Immediate Risk (Critical/High):</b> ₦{critical_high:,.2f}
    <br/><b>Total Flagged Amount:</b> ₦{total_flagged:,.2f}
    <br/><br/>
    <b>Conservative Estimate (30% actual fraud):</b> ₦{total_flagged * 0.3:,.2f}
    <br/><b>Moderate Estimate (50% actual fraud):</b> ₦{total_flagged * 0.5:,.2f}
    """
    elements.append(Paragraph(exposure_text, styles['InfoBox']))
    
    return elements

def main():
    if len(sys.argv) < 2:
        print("Usage: python create_priority_report_pdf.py <path_to_SUSPICIOUS_TRANSACTIONS_REPORT.csv>")
        sys.exit(1)
    
    input_csv = Path(sys.argv[1])
    
    if not input_csv.exists():
        print(f"Error: File not found: {input_csv}")
        sys.exit(1)
    
    print("="*70)
    print("ARAFIS EXECUTIVE PRIORITY REPORT GENERATOR (PDF)")
    print("="*70)
    
    print(f"\nLoading suspicious transactions from {input_csv.name}...")
    df = pd.read_csv(input_csv)
    print(f"✓ Loaded {len(df):,} suspicious transactions")
    
    # Output file
    output_file = input_csv.parent / 'EXECUTIVE_PRIORITY_REPORT.pdf'
    
    print(f"\nGenerating PDF report: {output_file.name}")
    print("This may take a minute...")
    
    # Create PDF
    doc = SimpleDocTemplate(
        str(output_file),
        pagesize=letter,
        rightMargin=0.75*inch,
        leftMargin=0.75*inch,
        topMargin=0.75*inch,
        bottomMargin=0.75*inch
    )
    
    # Build document
    story = []
    
    print("  ✓ Creating cover page...")
    story.extend(create_cover_page(df))
    
    print("  ✓ Writing executive summary...")
    story.extend(create_executive_summary(df))
    
    print("  ✓ Detailing top 20 priority transactions...")
    story.extend(create_top_priority_transactions(df, limit=20))
    
    print("  ✓ Analyzing high-risk entities...")
    story.extend(create_entity_analysis(df))
    
    print("  ✓ Creating action plan...")
    story.extend(create_action_plan(df))
    
    print("  ✓ Calculating financial impact...")
    story.extend(create_financial_summary(df))
    
    # Build PDF with numbered pages
    print("  ✓ Building PDF...")
    doc.build(story, canvasmaker=NumberedCanvas)
    
    print(f"\n✓ PDF report saved to: {output_file}")
    
    # Also create priority CSV
    print("\nCreating condensed priority CSV...")
    priority_df = df[df['Risk_Level'].isin(['CRITICAL', 'HIGH'])].copy()
    priority_df = priority_df.sort_values('Risk_Score', ascending=False)
    
    management_columns = [
        'Transaction_ID', 'Date', 'Time', 'Amount', 'Entity', 
        'Fraud_Category', 'Risk_Level', 'Risk_Score',
        'Fraud_Indicators', 'Recommended_Action'
    ]
    
    priority_csv = input_csv.parent / 'PRIORITY_TRANSACTIONS_FOR_REVIEW.csv'
    priority_df[management_columns].to_csv(priority_csv, index=False)
    
    print(f"✓ Priority CSV saved to: {priority_csv.name}")
    print(f"  ({len(priority_df)} high-priority transactions)")
    
    # Summary
    print("\n" + "="*70)
    print("REPORT GENERATION COMPLETE")
    print("="*70)
    print(f"\nFiles created:")
    print(f"  1. {output_file.name}")
    print(f"     - Professional PDF report ready for management review")
    print(f"     - Includes cover page, top 20 transactions, entity analysis")
    print(f"")
    print(f"  2. {priority_csv.name}")
    print(f"     - {len(priority_df)} highest-priority transactions")
    print(f"     - Ready for immediate investigation")
    print(f"")
    print(f"Total amount at immediate risk: ₦{priority_df['Amount'].sum():,.2f}")
    print("")

if __name__ == "__main__":
    try:
        main()
    except ImportError as e:
        print("\n❌ Error: reportlab library not installed")
        print("\nPlease install it using:")
        print("  pip install reportlab")
        print("\nOr:")
        print("  pip install --break-system-packages reportlab")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Error generating report: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
