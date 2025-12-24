"""
Test cases for Report Generator
"""

import pytest
import pandas as pd
from pathlib import Path
from src.report_engine.generator import ReportGenerator


def test_report_generator_initialization():
    """Test report generator initialization"""
    generator = ReportGenerator()
    assert generator is not None
    assert generator.output_dir.exists()


def test_generate_excel_report():
    """Test Excel report generation"""
    try:
        import openpyxl
    except ImportError:
        pytest.skip("openpyxl not installed")

    generator = ReportGenerator()

    # Create sample data
    data = pd.DataFrame({
        'Name': ['Alice', 'Bob', 'Charlie'],
        'Age': [25, 30, 35],
        'Sales': [1000, 1500, 2000]
    })

    config = {
        "name": "test_report",
        "title": "Test Sales Report",
        "include_summary": True
    }

    # Generate report
    report_path = generator.generate_report(data, config, "excel")

    assert Path(report_path).exists()
    assert report_path.endswith('.xlsx')

    # Cleanup
    try:
        Path(report_path).unlink()
    except:
        pass


def test_generate_html_report():
    """Test HTML report generation"""
    generator = ReportGenerator()

    data = pd.DataFrame({
        'Product': ['A', 'B', 'C'],
        'Quantity': [100, 200, 150],
        'Revenue': [5000, 8000, 6000]
    })

    config = {
        "name": "test_html_report",
        "title": "Product Report",
        "include_summary": False
    }

    report_path = generator.generate_report(data, config, "html")

    assert Path(report_path).exists()
    assert report_path.endswith('.html')

    # Cleanup
    try:
        Path(report_path).unlink()
    except:
        pass


def test_generate_pdf_report():
    """Test PDF report generation"""
    generator = ReportGenerator()

    data = pd.DataFrame({
        'Month': ['Jan', 'Feb', 'Mar'],
        'Sales': [1000, 1200, 1100]
    })

    config = {
        "name": "test_pdf_report",
        "title": "Monthly Sales",
        "include_summary": False,
        "include_charts": False
    }

    report_path = generator.generate_report(data, config, "pdf")

    assert Path(report_path).exists()
    assert report_path.endswith('.pdf')

    # Cleanup
    try:
        Path(report_path).unlink()
    except:
        pass