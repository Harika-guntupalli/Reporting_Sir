"""
Database Connection Manager
Handles connections to various data sources
"""

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from typing import List, Dict, Any
from Configuration.settings import settings


class DatabaseManager:
    """Manage database connections and queries"""

    def __init__(self):
        """Initialize database manager"""
        self.engine = None
        self.Session = None

    def connect(self, connection_string: str = None):
        """
        Connect to database

        Args:
            connection_string: Database connection string
        """
        if not connection_string:
            # Build default connection string
            connection_string = (
                f"{settings.DB_TYPE}://{settings.DB_USER}:"
                f"{settings.DB_PASSWORD}@{settings.DB_HOST}:"
                f"{settings.DB_PORT}/{settings.DB_NAME}"
            )

        self.engine = create_engine(connection_string)
        self.Session = sessionmaker(bind=self.engine)

    def execute_query(self, query: str) -> List[Dict[str, Any]]:
        """
        Execute SQL query and return results

        Args:
            query: SQL query to execute

        Returns:
            List of dictionaries containing query results
        """
        if not self.engine:
            raise Exception("Database not connected")

        with self.engine.connect() as connection:
            result = connection.execute(text(query))
            columns = result.keys()
            return [dict(zip(columns, row)) for row in result.fetchall()]