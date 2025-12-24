"""
Report Generation Engine
Creates reports in various formats
"""

from typing import Dict, Any, List, Optional
import pandas as pd
from datetime import datetime
from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib

matplotlib.use('Agg')  # Use non-interactive backend
from Configuration.settings import settings


class ReportGenerator:
    """Generate reports in various formats"""

    def __init__(self):
        """Initialize report generator"""
        self.output_dir = settings.REPORT_OUTPUT_DIR
        self.temp_dir = settings.TEMP_FILES_DIR

    def generate_report(self,
                        data: pd.DataFrame,
                        report_config: Dict[str, Any],
                        output_format: str = "pdf") -> str:
        """
        Generate report based on configuration

        Args:
            data: DataFrame containing report data
            report_config: Configuration for report layout and content
            output_format: Output format (pdf, excel, html)

        Returns:
            Path to generated report file
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_name = report_config.get("name", "report")

        if output_format == "pdf":
            return self._generate_pdf_report(data, report_config, timestamp, report_name)
        elif output_format == "excel":
            return self._generate_excel_report(data, report_config, timestamp, report_name)
        elif output_format == "html":
            return self._generate_html_report(data, report_config, timestamp, report_name)
        else:
            raise ValueError(f"Unsupported output format: {output_format}")

    def _generate_pdf_report(self, data: pd.DataFrame, config: Dict,
                             timestamp: str, name: str) -> str:
        """Generate PDF report"""
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import letter, A4
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak, Image
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.lib.enums import TA_CENTER, TA_LEFT

        # Create file path
        filename = f"{name}_{timestamp}.pdf"
        filepath = self.output_dir / filename

        # Create PDF document
        doc = SimpleDocTemplate(
            str(filepath),
            pagesize=letter,
            rightMargin=72,
            leftMargin=72,
            topMargin=72,
            bottomMargin=18
        )

        # Container for the 'Flowable' objects
        elements = []
        styles = getSampleStyleSheet()

        # Add title
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#1f4788'),
            spaceAfter=30,
            alignment=TA_CENTER
        )
        title = Paragraph(config.get("title", "Report"), title_style)
        elements.append(title)
        elements.append(Spacer(1, 12))

        # Add metadata
        meta_style = styles['Normal']
        meta_text = f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}<br/>"
        meta_text += f"Rows: {len(data)}<br/>"
        elements.append(Paragraph(meta_text, meta_style))
        elements.append(Spacer(1, 20))

        # Add summary statistics if requested
        if config.get("include_summary", False):
            summary_title = Paragraph("<b>Summary Statistics</b>", styles['Heading2'])
            elements.append(summary_title)
            elements.append(Spacer(1, 12))

            # Create summary table
            summary_data = self._create_summary_stats(data)
            summary_table = Table(summary_data)
            summary_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            elements.append(summary_table)
            elements.append(Spacer(1, 20))

        # Add visualizations if requested
        if config.get("include_charts", False):
            charts = self._generate_charts(data, config.get("charts", []))
            for chart_path in charts:
                img = Image(str(chart_path), width=5 * inch, height=3 * inch)
                elements.append(img)
                elements.append(Spacer(1, 20))

        # Add data table
        elements.append(Paragraph("<b>Data Table</b>", styles['Heading2']))
        elements.append(Spacer(1, 12))

        # Prepare table data (limit to first 100 rows for PDF)
        table_data = [data.columns.tolist()]
        for _, row in data.head(100).iterrows():
            table_data.append([str(val) for val in row.values])

        # Create table
        data_table = Table(table_data)
        data_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.white),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
        ]))
        elements.append(data_table)

        # Build PDF
        doc.build(elements)

        print(f"PDF report generated: {filepath}")
        return str(filepath)

    def _generate_excel_report(self, data: pd.DataFrame, config: Dict,
                               timestamp: str, name: str) -> str:
        """Generate Excel report"""
        filename = f"{name}_{timestamp}.xlsx"
        filepath = self.output_dir / filename

        # Create Excel writer
        with pd.ExcelWriter(str(filepath), engine='openpyxl') as writer:
            # Write main data
            data.to_excel(writer, sheet_name='Data', index=False)

            # Add summary sheet if requested
            if config.get("include_summary", False):
                summary_df = data.describe()
                summary_df.to_excel(writer, sheet_name='Summary')

            # Format the sheets
            workbook = writer.book
            worksheet = writer.sheets['Data']

            # Auto-adjust column widths
            for idx, col in enumerate(data.columns):
                max_length = max(
                    data[col].astype(str).apply(len).max(),
                    len(str(col))
                )
                worksheet.column_dimensions[chr(65 + idx)].width = min(max_length + 2, 50)

        print(f"Excel report generated: {filepath}")
        return str(filepath)

    def _generate_html_report(self, data: pd.DataFrame, config: Dict,
                              timestamp: str, name: str) -> str:
        """Generate HTML report"""
        filename = f"{name}_{timestamp}.html"
        filepath = self.output_dir / filename

        # Create HTML content
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>{config.get('title', 'Report')}</title>
            <style>
                body {{
                    font-family: Arial, sans-serif;
                    margin: 20px;
                    background-color: #f5f5f5;
                }}
                .container {{
                    background-color: white;
                    padding: 30px;
                    border-radius: 8px;
                    box-shadow: 0 2px 4px rgba(0,0,0,0.1);
                }}
                h1 {{
                    color: #1f4788;
                    border-bottom: 3px solid #1f4788;
                    padding-bottom: 10px;
                }}
                h2 {{
                    color: #2c5aa0;
                    margin-top: 30px;
                }}
                table {{
                    border-collapse: collapse;
                    width: 100%;
                    margin-top: 20px;
                }}
                th {{
                    background-color: #1f4788;
                    color: white;
                    padding: 12px;
                    text-align: left;
                }}
                td {{
                    border: 1px solid #ddd;
                    padding: 10px;
                }}
                tr:nth-child(even) {{
                    background-color: #f9f9f9;
                }}
                tr:hover {{
                    background-color: #f5f5f5;
                }}
                .metadata {{
                    color: #666;
                    margin-bottom: 20px;
                    padding: 10px;
                    background-color: #f9f9f9;
                    border-left: 4px solid #1f4788;
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>{config.get('title', 'Report')}</h1>
                <div class="metadata">
                    <p><strong>Generated:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
                    <p><strong>Total Rows:</strong> {len(data)}</p>
                    <p><strong>Total Columns:</strong> {len(data.columns)}</p>
                </div>
        """

        # Add summary statistics
        if config.get("include_summary", False):
            html_content += "<h2>Summary Statistics</h2>"
            html_content += data.describe().to_html()

        # Add main data table
        html_content += "<h2>Data</h2>"
        html_content += data.to_html(index=False, classes='data-table')

        html_content += """
            </div>
        </body>
        </html>
        """

        # Write to file
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(html_content)

        print(f"HTML report generated: {filepath}")
        return str(filepath)

    def _create_summary_stats(self, data: pd.DataFrame) -> List[List]:
        """Create summary statistics table data"""
        summary = [["Column", "Count", "Mean", "Min", "Max"]]

        for col in data.select_dtypes(include=['number']).columns:
            summary.append([
                col,
                str(data[col].count()),
                f"{data[col].mean():.2f}" if not pd.isna(data[col].mean()) else "N/A",
                f"{data[col].min():.2f}" if not pd.isna(data[col].min()) else "N/A",
                f"{data[col].max():.2f}" if not pd.isna(data[col].max()) else "N/A"
            ])

        return summary

    def _generate_charts(self, data: pd.DataFrame, chart_configs: List[Dict]) -> List[Path]:
        """Generate chart images"""
        chart_paths = []

        for idx, chart_config in enumerate(chart_configs):
            chart_type = chart_config.get("type", "bar")

            plt.figure(figsize=(10, 6))

            if chart_type == "bar":
                x_col = chart_config.get("x_axis")
                y_col = chart_config.get("y_axis")
                if x_col and y_col:
                    data.plot(x=x_col, y=y_col, kind='bar')
            elif chart_type == "line":
                x_col = chart_config.get("x_axis")
                y_col = chart_config.get("y_axis")
                if x_col and y_col:
                    data.plot(x=x_col, y=y_col, kind='line')
            elif chart_type == "pie":
                col = chart_config.get("category")
                if col:
                    data[col].value_counts().plot(kind='pie', autopct='%1.1f%%')

            plt.title(chart_config.get("title", "Chart"))
            plt.tight_layout()

            # Save chart
            chart_path = self.temp_dir / f"chart_{idx}.png"
            plt.savefig(chart_path, dpi=100, bbox_inches='tight')
            plt.close()

            chart_paths.append(chart_path)

        return chart_paths