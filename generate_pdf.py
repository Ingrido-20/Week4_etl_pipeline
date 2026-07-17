import os
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY

def create_brief():
    pdf_path = "Week4_Technical_Brief_Ingrid.pdf"
    
    # Page setup - Letter is 612 x 792 points. Margins at 36pt (0.5 inch)
    # This maximizes printable area and keeps everything clean and on a single page.
    doc = SimpleDocTemplate(
        pdf_path,
        pagesize=letter,
        leftMargin=36,
        rightMargin=36,
        topMargin=36,
        bottomMargin=36
    )
    
    styles = getSampleStyleSheet()
    
    # Custom styles
    # Primary: Dark Navy (#1A365D), Secondary: Steel Blue (#2B6CB0), Body: Charcoal (#2D3748)
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=16,
        leading=20,
        textColor=colors.HexColor('#1A365D'),
        spaceAfter=2
    )
    
    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=13,
        textColor=colors.HexColor('#2B6CB0'),
        spaceAfter=6
    )
    
    section_heading = ParagraphStyle(
        'SectionHeading',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=13,
        textColor=colors.HexColor('#1A365D'),
        spaceBefore=8,
        spaceAfter=3,
        keepWithNext=True
    )
    
    body_style = ParagraphStyle(
        'BodyTextCustom',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=11.5,
        textColor=colors.HexColor('#2D3748'),
        spaceAfter=4
    )
    
    meta_label_style = ParagraphStyle(
        'MetaLabel',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=8,
        leading=10,
        textColor=colors.HexColor('#4A5568')
    )
    
    meta_value_style = ParagraphStyle(
        'MetaValue',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8,
        leading=10,
        textColor=colors.HexColor('#2D3748')
    )
    
    bullet_style = ParagraphStyle(
        'BulletCustom',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=11.5,
        textColor=colors.HexColor('#2D3748'),
        leftIndent=15,
        firstLineIndent=-10,
        spaceAfter=3
    )
    
    table_cell_style = ParagraphStyle(
        'TableCell',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=7.5,
        leading=10,
        textColor=colors.HexColor('#2D3748')
    )

    table_header_style = ParagraphStyle(
        'TableHeader',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=7.5,
        leading=10,
        textColor=colors.white
    )

    story = []
    
    # 1. Header Block
    story.append(Paragraph("TECHNICAL BRIEF: DATA PROCESS AUTOMATION", title_style))
    story.append(Paragraph("Moving from Manual Spreadsheets to Automated Workflows", subtitle_style))
    
    # Horizontal divider rule
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor('#1A365D'), spaceAfter=6))
    
    # Metadata Table
    meta_data = [
        [
            Paragraph("PREPARED FOR:", meta_label_style), Paragraph("Senior Operations Manager", meta_value_style),
            Paragraph("PREPARED BY:", meta_label_style), Paragraph("Ingrid, Data Analyst", meta_value_style)
        ],
        [
            Paragraph("DATE:", meta_label_style), Paragraph("July 17, 2026", meta_value_style),
            Paragraph("SUBJECT:", meta_label_style), Paragraph("Why We Must Automate Our Data Pipelines", meta_value_style)
        ]
    ]
    meta_table = Table(meta_data, colWidths=[90, 180, 90, 180])
    meta_table.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2),
        ('TOPPADDING', (0,0), (-1,-1), 2),
        ('LEFTPADDING', (0,0), (-1,-1), 0),
        ('RIGHTPADDING', (0,0), (-1,-1), 0),
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 6))
    
    # 2. Section: The Operational Risk of Manual Spreadsheets
    story.append(Paragraph("The Operational Risk of the \"Excel is Fine\" Approach", section_heading))
    p1 = ("In operations, we often assume that our traditional ways of handling data are safe because they are familiar. "
          "However, relying on manual data entry is like walking a tightrope without a net. Consider a real-world scenario "
          "from last month: During a high-output production run, an operator manually copied pressure readings from our pump "
          "sensors into the daily Excel spreadsheet. Due to fatigue near the end of a shift, they accidentally typed a decimal "
          "point in the wrong place, entering <b>25.0 PSI</b> (pounds per square inch, a measure of pressure) instead of <b>250 PSI</b>.")
    story.append(Paragraph(p1, body_style))
    
    p2 = ("Because Excel has no way of checking if a number is realistic, this error sat undetected. The maintenance team, "
          "believing pressure was normal, did not perform the scheduled relief check. Two hours later, the pump failed due to "
          "excessive pressure buildup. This caused an emergency shutdown of Line 2 for six hours, resulting in:")
    story.append(Paragraph(p2, body_style))
    
    story.append(Paragraph("&bull; <b>$42,000</b> in unscheduled emergency equipment repair costs.", bullet_style))
    story.append(Paragraph("&bull; <b>180 hours</b> of lost employee productivity across the assembly floor.", bullet_style))
    story.append(Paragraph("&bull; <b>Delayed shipments</b> to three major distribution clients, damaging trust.", bullet_style))
    
    # 3. Section: Drip Irrigation vs. Carrying Buckets
    story.append(Paragraph("The Solution: Drip Irrigation vs. Carrying Buckets", section_heading))
    p3 = ("To understand how we fix this, let us use a simple analogy. Our current manual process is like watering a large commercial "
          "farm by <b>carrying water in buckets</b>. Every morning, an employee must walk to the well, fill a bucket, carry it across "
          "the field, and pour it. It works on a scale, but it is slow and physically exhausting. The moment the employee "
          "gets tired or sick, plants are missed, water is spilled, or the wrong amount is poured.")
    story.append(Paragraph(p3, body_style))
    
    p4 = ("An <b>automated data pipeline</b> (a set of automated computer instructions that moves data from where it is collected "
          "to where it is stored) is like building an <b>automatic drip irrigation system</b>. It runs in four clean, automated stages:")
    story.append(Paragraph(p4, body_style))
    
    # Pipeline stages table
    pipeline_headers = [
        Paragraph("Pipeline Stage", table_header_style),
        Paragraph("Farm Analogy", table_header_style),
        Paragraph("What It Means in Plain English", table_header_style)
    ]
    pipeline_rows = [
        pipeline_headers,
        [
            Paragraph("<b>1. Extract (Source)</b>", table_cell_style),
            Paragraph("Pipes connect the well directly to the field.", table_cell_style),
            Paragraph("The computer automatically retrieves raw sensor readings directly from the machines, removing manual data entry.", table_cell_style)
        ],
        [
            Paragraph("<b>2. Transform (Clean)</b>", table_cell_style),
            Paragraph("Water passes through a filter to catch sand.", table_cell_style),
            Paragraph("The software cleans the data by removing duplicate records, trimming whitespace, and standardizing dates.", table_cell_style)
        ],
        [
            Paragraph("<b>3. Validate (Quality Gate)</b>", table_cell_style),
            Paragraph("A pressure valve checks that flow is safe.", table_cell_style),
            Paragraph("We set <b>validation rules</b> (preset checks ensuring numbers are realistic, like temperature under boiling). If checks fail, it halts and alerts us.", table_cell_style)
        ],
        [
            Paragraph("<b>4. Load (Store)</b>", table_cell_style),
            Paragraph("Clean water is delivered to the plant roots.", table_cell_style),
            Paragraph("Clean, verified data is loaded into our <b>database</b> (a secure digital filing cabinet) where it is ready for the team to use.", table_cell_style)
        ]
    ]
    pipeline_table = Table(pipeline_rows, colWidths=[110, 150, 280])
    pipeline_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1A365D')),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E0')),
        ('TOPPADDING', (0,0), (-1,-1), 3),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#EDF2F7')]),
    ]))
    story.append(pipeline_table)
    
    # 4. Section: The Quantified Value of Automation
    story.append(Paragraph("The Quantified Value of Automation", section_heading))
    p5 = "By replacing manual spreadsheet updates with this automated pipeline, we achieve three measurable benefits:"
    story.append(Paragraph(p5, body_style))
    
    story.append(Paragraph("1. <b>45 Hours of Labor Saved per Month:</b> Currently, an operations engineer spends 1.5 hours every morning copying sensor data, checking for duplicates, and pasting it into Excel. Automation reclaims these 45 hours monthly, allowing engineers to focus on resolving floor efficiency bottlenecks.", bullet_style))
    story.append(Paragraph("2. <b>0% Database Error Rate:</b> The validation rules automatically block impossible readings (like negative pressures or temperatures above boiling) before they enter our files. This reduces our data error rate from roughly 3% to exactly 0%.", bullet_style))
    story.append(Paragraph("3. <b>6:00 AM Availability:</b> The pipeline runs on a timer at 6:00 AM. Shift managers walk in at 7:00 AM with fully verified, up-to-date reports already on their screens, allowing them to spot machine degradation hours before it leads to a breakdown (compared to waiting for manual reports at 10:00 AM).", bullet_style))
    
    # 5. Conclusion
    story.append(Paragraph("Conclusion", section_heading))
    p6 = ("Automation is not about replacing human judgment; it is about freeing our team from repetitive copying tasks "
          "so they can apply their judgment where it matters. Moving our daily snapshots to an automated pipeline will safeguard "
          "our operations against costly manual errors and give us back valuable hours every day.")
    story.append(Paragraph(p6, body_style))
    
    doc.build(story)
    print("PDF Brief successfully generated as Week4_Technical_Brief_Ingrid.pdf")

if __name__ == "__main__":
    create_brief()
