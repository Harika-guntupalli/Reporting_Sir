"""
Database Connection Manager
Handles connections to various data sources
"""

from sqlalchemy import create_engine, text, inspect, MetaData
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import QueuePool
from typing import List, Dict, Any, Optional
import pandas as pd
from Configuration.settings import settings
from urllib.parse import quote_plus  # <-- NEW LINE ADDED


class DatabaseManager:
    """Manage database connections and queries"""

    def __init__(self):
        """Initialize database manager"""
        self.engine = None
        self.Session = None
        self.metadata = None
        self.connection_string = None

    def connect(self,
                db_type: str = None,
                host: str = None,
                port: int = None,
                database: str = None,
                username: str = None,
                password: str = None,
                connection_string: str = None):
        """
        Connect to database

        Args:
            db_type: Type of database (postgresql, mysql, sqlite, mssql)
            host: Database host
            port: Database port
            database: Database name
            username: Database username
            password: Database password
            connection_string: Complete connection string (overrides other params)
        """
        try:
            if connection_string:
                self.connection_string = connection_string
            else:
                # Use settings if parameters not provided
                db_type = db_type or settings.DB_TYPE
                host = host or settings.DB_HOST
                port = port or settings.DB_PORT
                database = database or settings.DB_NAME
                username = username or settings.DB_USER
                password = password or settings.DB_PASSWORD
                # URL-encode username and password to handle special characters
                encoded_username = quote_plus(str(username)) if username else ""
                encoded_password = quote_plus(str(password)) if password else ""
                # Build connection string based on database type
                # Build connection string based on database type
                if db_type == "postgresql":
                    self.connection_string = (
                        f"postgresql://{encoded_username}:{encoded_password}@{host}:{port}/{database}"
                    )
                elif db_type == "mysql":
                    self.connection_string = (
                        f"mysql+pymysql://{encoded_username}:{encoded_password}@{host}:{port}/{database}"
                    )
                elif db_type == "sqlite":
                    self.connection_string = f"sqlite:///{database}"
                elif db_type == "mssql":
                    self.connection_string = (
                        f"mssql+pyodbc://{username}:{password}@{host}:{port}/{database}"
                        "?driver=ODBC+Driver+17+for+SQL+Server"
                    )
                else:
                    raise ValueError(f"Unsupported database type: {db_type}")

            # Create engine with connection pooling
            self.engine = create_engine(
                self.connection_string,
                poolclass=QueuePool,
                pool_size=5,
                max_overflow=10,
                pool_pre_ping=True  # Verify connections before using
            )

            # Create session factory
            self.Session = sessionmaker(bind=self.engine)

            # Create metadata
            self.metadata = MetaData()
            self.metadata.reflect(bind=self.engine)

            # Test connection
            with self.engine.connect() as conn:
                conn.execute(text("SELECT 1"))

            print(f"Successfully connected to {db_type} database")
            return True

        except Exception as e:
            print(f"Database connection error: {e}")
            raise

    def disconnect(self):
        """Close database connection"""
        if self.engine:
            self.engine.dispose()
            print("Database connection closed")

    def execute_query(self, query: str, params: Dict = None) -> List[Dict[str, Any]]:
        """
        Execute SQL query and return results

        Args:
            query: SQL query to execute
            params: Query parameters for parameterized queries

        Returns:
            List of dictionaries containing query results (empty list for non-SELECT queries)
        """
        if not self.engine:
            raise Exception("Database not connected. Call connect() first.")

        try:
            with self.engine.connect() as connection:
                if params:
                    result = connection.execute(text(query), params)
                else:
                    result = connection.execute(text(query))

                # Commit the transaction for INSERT/UPDATE/DELETE
                connection.commit()

                # Check if this is a SELECT query that returns rows
                if result.returns_rows:
                    # Convert to list of dictionaries
                    columns = result.keys()
                    rows = [dict(zip(columns, row)) for row in result.fetchall()]
                    return rows
                else:
                    # For INSERT/UPDATE/DELETE, return empty list
                    return []

        except Exception as e:
            print(f"Query execution error: {e}")
            raise

    def execute_query_to_dataframe(self, query: str, params: Dict = None) -> pd.DataFrame:
        """
        Execute query and return results as pandas DataFrame

        Args:
            query: SQL query to execute
            params: Query parameters

        Returns:
            Pandas DataFrame with query results
        """
        if not self.engine:
            raise Exception("Database not connected")

        try:
            if params:
                df = pd.read_sql_query(text(query), self.engine, params=params)
            else:
                df = pd.read_sql_query(text(query), self.engine)

            return df

        except Exception as e:
            print(f"Query execution error: {e}")
            raise

    def get_schema(self, table_name: str = None) -> Dict[str, List[Dict[str, Any]]]:
        """
        Get database schema information

        Args:
            table_name: Specific table name (if None, returns all tables)

        Returns:
            Dictionary with table names and their column information
        """
        if not self.engine:
            raise Exception("Database not connected")

        inspector = inspect(self.engine)
        schema_info = {}

        if table_name:
            tables = [table_name]
        else:
            tables = inspector.get_table_names()

        for table in tables:
            columns = []
            for column in inspector.get_columns(table):
                columns.append({
                    "name": column['name'],
                    "type": str(column['type']),
                    "nullable": column['nullable'],
                    "default": column.get('default'),
                    "primary_key": column.get('primary_key', False)
                })

            schema_info[table] = columns

        return schema_info

    def get_table_preview(self, table_name: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get preview of table data

        Args:
            table_name: Name of the table
            limit: Number of rows to return

        Returns:
            List of dictionaries with sample data
        """
        query = f"SELECT * FROM {table_name} LIMIT {limit}"
        return self.execute_query(query)

    def get_table_count(self, table_name: str) -> int:
        """Get row count for a table"""
        query = f"SELECT COUNT(*) as count FROM {table_name}"
        result = self.execute_query(query)
        return result[0]['count'] if result else 0

    def validate_query(self, query: str) -> Dict[str, Any]:
        """
        Validate SQL query without executing it

        Returns:
            Dictionary with validation status and any errors
        """
        try:
            # Try to prepare the query
            with self.engine.connect() as conn:
                stmt = text(query)
                # Just compile, don't execute
                conn.execute(text(f"EXPLAIN {query}"))

            return {"valid": True, "error": None}

        except Exception as e:
            return {"valid": False, "error": str(e)}


class CSVDataSource:
    """Handle CSV file data sources"""

    def __init__(self, file_path: str):
        """Initialize CSV data source"""
        self.file_path = file_path
        self.df = None

    def load(self):
        """Load CSV file"""
        try:
            self.df = pd.read_csv(self.file_path)
            print(f"Loaded CSV with {len(self.df)} rows and {len(self.df.columns)} columns")
            return True
        except Exception as e:
            print(f"Error loading CSV: {e}")
            return False

    def get_data(self, filters: Dict = None) -> pd.DataFrame:
        """Get data with optional filters"""
        if self.df is None:
            self.load()

        result_df = self.df.copy()

        if filters:
            for column, value in filters.items():
                if column in result_df.columns:
                    result_df = result_df[result_df[column] == value]

        return result_df

    def get_schema(self) -> List[Dict[str, str]]:
        """Get schema information"""
        if self.df is None:
            self.load()

        schema = []
        for col in self.df.columns:
            schema.append({
                "name": col,
                "type": str(self.df[col].dtype)
            })

        return schema


class ExcelDataSource:
    """Handle Excel file data sources"""

    def __init__(self, file_path: str, sheet_name: str = None):
        """Initialize Excel data source"""
        self.file_path = file_path
        self.sheet_name = sheet_name
        self.df = None

    def load(self):
        """Load Excel file"""
        try:
            if self.sheet_name:
                self.df = pd.read_excel(self.file_path, sheet_name=self.sheet_name)
            else:
                self.df = pd.read_excel(self.file_path)

            print(f"Loaded Excel with {len(self.df)} rows and {len(self.df.columns)} columns")
            return True
        except Exception as e:
            print(f"Error loading Excel: {e}")
            return False

    def get_sheet_names(self) -> List[str]:
        """Get list of sheet names"""
        try:
            xl_file = pd.ExcelFile(self.file_path)
            return xl_file.sheet_names
        except Exception as e:
            print(f"Error reading Excel file: {e}")
            return []

    def get_data(self, filters: Dict = None) -> pd.DataFrame:
        """Get data with optional filters"""
        if self.df is None:
            self.load()

        result_df = self.df.copy()

        if filters:
            for column, value in filters.items():
                if column in result_df.columns:
                    result_df = result_df[result_df[column] == value]

        return result_df