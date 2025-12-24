"""
Test cases for Database Manager
"""

import pytest
from src.data_sources.database import DatabaseManager


def test_database_initialization():
    """Test database manager initialization"""
    db = DatabaseManager()
    assert db is not None
    assert db.engine is None


def test_sqlite_connection():
    """Test SQLite connection (no external DB needed)"""
    db = DatabaseManager()

    # Connect to in-memory SQLite database
    db.connect(
        db_type="sqlite",
        database=":memory:"
    )

    assert db.engine is not None


def test_execute_query():
    """Test query execution"""
    db = DatabaseManager()
    db.connect(db_type="sqlite", database=":memory:")

    # Create a test table
    db.execute_query("CREATE TABLE test (id INTEGER, name TEXT)")

    # Insert data
    db.execute_query("INSERT INTO test VALUES (1, 'Alice'), (2, 'Bob')")

    # Query the table
    results = db.execute_query("SELECT * FROM test")

    assert len(results) == 2
    assert results[0]['name'] == 'Alice'
    assert results[1]['name'] == 'Bob'


def test_get_schema():
    """Test schema retrieval"""
    db = DatabaseManager()
    db.connect(db_type="sqlite", database=":memory:")

    # Create a test table
    db.execute_query("CREATE TABLE test (id INTEGER PRIMARY KEY, name TEXT, age INTEGER)")

    # Get schema
    schema = db.get_schema("test")

    assert "test" in schema
    assert len(schema["test"]) >= 3

    # Verify column names
    column_names = [col['name'] for col in schema["test"]]
    assert 'id' in column_names
    assert 'name' in column_names
    assert 'age' in column_names


def test_execute_query_with_select():
    """Test SELECT query returns data"""
    db = DatabaseManager()
    db.connect(db_type="sqlite", database=":memory:")

    # Create and populate table
    db.execute_query("CREATE TABLE users (id INTEGER, username TEXT)")
    db.execute_query("INSERT INTO users VALUES (1, 'john'), (2, 'jane')")

    # Test SELECT
    results = db.execute_query("SELECT * FROM users WHERE id = 1")
    assert len(results) == 1
    assert results[0]['username'] == 'john'


def test_table_preview():
    """Test table preview functionality"""
    db = DatabaseManager()
    db.connect(db_type="sqlite", database=":memory:")

    # Create and populate table
    db.execute_query("CREATE TABLE products (id INTEGER, name TEXT, price REAL)")
    db.execute_query("INSERT INTO products VALUES (1, 'Laptop', 999.99), (2, 'Mouse', 29.99)")

    # Get preview
    preview = db.get_table_preview("products", limit=2)

    assert len(preview) == 2
    assert preview[0]['name'] == 'Laptop'


def test_table_count():
    """Test table row count"""
    db = DatabaseManager()
    db.connect(db_type="sqlite", database=":memory:")

    # Create and populate table
    db.execute_query("CREATE TABLE items (id INTEGER, name TEXT)")
    db.execute_query("INSERT INTO items VALUES (1, 'A'), (2, 'B'), (3, 'C')")

    # Get count
    count = db.get_table_count("items")

    assert count == 3