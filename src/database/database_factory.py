"""
Database Factory - Creates database handlers
"""

from database.mysql_handler import MySQLHandler
from database.postgres_handler import PostgresHandler
from database.mongodb_handler import MongoDBHandler
from database.sqlite_handler import SQLiteHandler
from database.mssql_handler import MSSQLHandler


class DatabaseFactory:
    """Factory for creating database handlers"""
    
    @staticmethod
    def create(db_config):
        """
        Create database handler based on configuration
        
        Args:
            db_config: Database configuration dictionary
        
        Returns:
            DatabaseHandler: Appropriate database handler instance
        """
        db_type = db_config['type'].lower()
        
        if db_type == 'mysql':
            return MySQLHandler(db_config)
        elif db_type == 'postgres':
            return PostgresHandler(db_config)
        elif db_type == 'mongodb':
            return MongoDBHandler(db_config)
        elif db_type == 'sqlite':
            return SQLiteHandler(db_config)
        elif db_type == 'mssql':
            return MSSQLHandler(db_config)
        else:
            raise ValueError(f"Unsupported database type: {db_type}")
