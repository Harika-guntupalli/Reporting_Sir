"""
Basic Usage Example
Demonstrates how to use the AI Report Agent programmatically
"""

import asyncio
from src.ai_agent.agent import ReportAgent
from src.data_sources.database import DatabaseManager
from src.report_engine.generator import ReportGenerator
import pandas as pd


async def example_1_basic_report():
    """Example 1: Generate a simple report from data"""
    print("\n=== Example 1: Basic Report Generation ===\n")

    # Create sample data
    data = pd.DataFrame({
        'Month': ['Jan', 'Feb', 'Mar', 'Apr', 'May'],
        'Sales': [10000, 12000, 11000, 15000, 14000],
        'Expenses': [8000, 9000, 8500, 10000, 9500]
    })

    # Initialize report generator
    generator = ReportGenerator()

    # Generate PDF report
    config = {
        "name": "monthly_sales",
        "title": "Monthly Sales Report",
        "include_summary": True,
        "include_charts": True,
        "charts": [
            {
                "type": "bar",
                "x_axis": "Month",
                "y_axis": "Sales",
                "title": "Monthly Sales"
            }
        ]
    }

    report_path = generator.generate_report(data, config, "pdf")
    print(f"Report generated: {report_path}")


async def example_2_natural_language_query():
    """Example 2: Use AI to process natural language query"""
    print("\n=== Example 2: Natural Language Processing ===\n")

    agent = ReportAgent()

    # Process a natural language request
    request = "Create a sales report for Q4 2024 with bar charts"
    result = await agent.process_request(request)

    print(f"User Request: {request}")
    print(f"Parsed Intent: {result['intent']}")
    print(f"Parameters: {result['parameters']}")


async def example_3_database_query():
    """Example 3: Connect to database and generate report"""
    print("\n=== Example 3: Database Connection & Query ===\n")

    # Initialize components
    db = DatabaseManager()
    agent = ReportAgent()
    generator = ReportGenerator()

    # Connect to SQLite (in-memory for example)
    db.connect(db_type="sqlite", database=":memory:")

    # Create sample table
    db.execute_query("""
        CREATE TABLE sales (
            id INTEGER PRIMARY KEY,
            product TEXT,
            region TEXT,
            amount DECIMAL(10,2),
            sale_date DATE
        )
    """)

    # Insert sample data
    db.execute_query("""
        INSERT INTO sales (product, region, amount, sale_date) VALUES
        ('Product A', 'North', 1000.00, '2024-01-15'),
        ('Product B', 'South', 1500.00, '2024-01-20'),
        ('Product A', 'East', 1200.00, '2024-02-10'),
        ('Product C', 'West', 2000.00, '2024-02-15'),
        ('Product B', 'North', 1800.00, '2024-03-05')
    """)

    # Get schema
    schema = db.get_schema("sales")
    print(f"Database Schema: {schema}")

    # Generate SQL from natural language
    nl_query = "Show me total sales by product"
    sql = await agent.generate_sql(nl_query, schema)
    print(f"\nNatural Language: {nl_query}")
    print(f"Generated SQL: {sql}")

    # Execute query
    data_df = db.execute_query_to_dataframe(
        "SELECT product, SUM(amount) as total_sales FROM sales GROUP BY product"
    )

    # Generate report
    config = {
        "name": "sales_by_product",
        "title": "Sales by Product",
        "include_summary": True
    }

    report_path = generator.generate_report(data_df, config, "excel")
    print(f"\nReport generated: {report_path}")


async def example_4_visualization_suggestions():
    """Example 4: Get AI visualization suggestions"""
    print("\n=== Example 4: AI Visualization Suggestions ===\n")

    agent = ReportAgent()

    # Sample data structure
    data_structure = {
        "columns": [
            {"name": "date", "type": "datetime64[ns]"},
            {"name": "sales", "type": "float64"},
            {"name": "region", "type": "object"},
            {"name": "product", "type": "object"}
        ],
        "row_count": 100
    }

    # Get suggestions
    suggestions = agent.suggest_visualizations(data_structure)

    print("Suggested Visualizations:")
    for idx, suggestion in enumerate(suggestions, 1):
        print(f"\n{idx}. {suggestion['type'].replace('_', ' ').title()}")
        print(f"   Title: {suggestion['title']}")
        if 'x_axis' in suggestion:
            print(f"   X-Axis: {suggestion['x_axis']}")
        if 'y_axis' in suggestion:
            print(f"   Y-Axis: {suggestion['y_axis']}")


async def main():
    """Run all examples"""
    print("=" * 60)
    print("AI Report Agent - Usage Examples")
    print("=" * 60)

    await example_1_basic_report()
    await example_2_natural_language_query()
    await example_3_database_query()
    await example_4_visualization_suggestions()

    print("\n" + "=" * 60)
    print("All examples completed successfully!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())