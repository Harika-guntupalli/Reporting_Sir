"""
Set up PostgreSQL database with sample tables and data
"""

from src.data_sources.database import DatabaseManager


def set_postgresql_database():
    """Create tables and insert sample data in PostgreSQL"""

    print("Setting up PostgreSQL database...")

    # Initialize database manager
    db = DatabaseManager()

    # Connect to PostgreSQL
    # UPDATE THESE WITH YOUR CREDENTIALS
    db.connect(
        db_type="postgresql",
        host="localhost",
        port=5432,
        database="report_agent_db",  # or your database name
        username="postgres",  # your username
        password="Admin@8"  # your password
    )

    print("✅ Connected to PostgreSQL")

    # Drop existing tables if they exist
    print("Dropping existing tables (if any)...")
    try:
        db.execute_query("DROP TABLE IF EXISTS sales CASCADE")
        db.execute_query("DROP TABLE IF EXISTS customers CASCADE")
        db.execute_query("DROP TABLE IF EXISTS products CASCADE")
    except:
        pass

    # Create tables
    print("Creating tables...")

    # Customers table
    db.execute_query("""
        CREATE TABLE customers (
            customer_id SERIAL PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            email VARCHAR(100),
            city VARCHAR(50),
            country VARCHAR(50),
            created_date DATE
        )
    """)

    # Products table
    db.execute_query("""
        CREATE TABLE products (
            product_id SERIAL PRIMARY KEY,
            product_name VARCHAR(100) NOT NULL,
            category VARCHAR(50),
            price DECIMAL(10, 2),
            stock INTEGER
        )
    """)

    # Sales table
    db.execute_query("""
        CREATE TABLE sales (
            sale_id SERIAL PRIMARY KEY,
            customer_id INTEGER REFERENCES customers(customer_id),
            product_id INTEGER REFERENCES products(product_id),
            quantity INTEGER,
            sale_date DATE,
            total_amount DECIMAL(10, 2),
            status VARCHAR(20)
        )
    """)

    print("✅ Tables created")

    # Insert sample data
    print("Inserting sample data...")

    # Insert customers
    db.execute_query("""
        INSERT INTO customers (name, email, city, country, created_date) VALUES
        ('John Doe', 'john@example.com', 'New York', 'USA', '2023-01-15'),
        ('Jane Smith', 'jane@example.com', 'London', 'UK', '2023-02-20'),
        ('Bob Johnson', 'bob@example.com', 'Toronto', 'Canada', '2023-03-10'),
        ('Alice Williams', 'alice@example.com', 'Sydney', 'Australia', '2023-04-05'),
        ('Charlie Brown', 'charlie@example.com', 'Mumbai', 'India', '2023-05-12')
    """)

    # Insert products
    db.execute_query("""
        INSERT INTO products (product_name, category, price, stock) VALUES
        ('Laptop Pro 15', 'Electronics', 1299.99, 50),
        ('Wireless Mouse', 'Electronics', 29.99, 200),
        ('Mechanical Keyboard', 'Electronics', 89.99, 150),
        ('4K Monitor', 'Electronics', 399.99, 75),
        ('Office Desk Chair', 'Furniture', 249.99, 40)
    """)

    # Insert sales
    db.execute_query("""
        INSERT INTO sales (customer_id, product_id, quantity, sale_date, total_amount, status) VALUES
        (1, 1, 1, '2024-12-01', 1299.99, 'completed'),
        (2, 2, 3, '2024-12-02', 89.97, 'completed'),
        (3, 3, 2, '2024-12-03', 179.98, 'completed'),
        (1, 4, 1, '2024-12-04', 399.99, 'shipped'),
        (4, 5, 1, '2024-12-05', 249.99, 'completed'),
        (2, 1, 1, '2024-12-06', 1299.99, 'pending'),
        (5, 3, 1, '2024-12-07', 89.99, 'completed'),
        (3, 2, 5, '2024-12-08', 149.95, 'completed')
    """)

    print("✅ Sample data inserted")

    # Verify
    result = db.execute_query("SELECT COUNT(*) as count FROM sales")
    sales_count = result[0]['count']

    result = db.execute_query("SELECT SUM(total_amount) as total FROM sales WHERE status = 'completed'")
    total_revenue = result[0]['total']

    print(f"\n✅ PostgreSQL setup complete!")
    print(f"   📊 Statistics:")
    print(f"   - {sales_count} sales records")
    print(f"   - ${total_revenue:,.2f} total revenue")

    db.disconnect()


if __name__ == "__main__":
    set_postgresql_database()