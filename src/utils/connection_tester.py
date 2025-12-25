"""
Database connection tester
"""

import pymysql
import psycopg2
import pymongo
import sqlite3
from utils.logger import get_logger

logger = get_logger()


class ConnectionTester:
    """Test database connections"""
    
    def __init__(self, db_config):
        """
        Initialize connection tester
        
        Args:
            db_config: Database configuration dictionary
        """
        self.config = db_config
        self.db_type = db_config['type']
    
    def test(self):
        """
        Test database connection
        
        Returns:
            dict: Result with success status and details
        """
        try:
            if self.db_type == 'mysql':
                return self._test_mysql()
            elif self.db_type == 'postgres':
                return self._test_postgres()
            elif self.db_type == 'mongodb':
                return self._test_mongodb()
            elif self.db_type == 'sqlite':
                return self._test_sqlite()
            elif self.db_type == 'mssql':
                return self._test_mssql()
            else:
                return {
                    'success': False,
                    'error': f'Unsupported database type: {self.db_type}'
                }
        except Exception as e:
            logger.error(f"Connection test failed: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _test_mysql(self):
        """Test MySQL connection"""
        try:
            connection = pymysql.connect(
                host=self.config['host'],
                port=self.config['port'],
                user=self.config['user'],
                password=self.config['password'],
                database=self.config.get('database', ''),
                connect_timeout=10
            )
            
            with connection.cursor() as cursor:
                cursor.execute("SELECT VERSION()")
                version = cursor.fetchone()[0]
                
                if self.config.get('database'):
                    cursor.execute(f"SELECT ROUND(SUM(data_length + index_length) / 1024 / 1024, 2) "
                                 f"FROM information_schema.tables "
                                 f"WHERE table_schema = '{self.config['database']}'")
                    size = cursor.fetchone()[0]
                    size_str = f"{size} MB" if size else "N/A"
                else:
                    size_str = "N/A"
            
            connection.close()
            
            return {
                'success': True,
                'database': self.config.get('database', 'N/A'),
                'version': version,
                'size': size_str
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def _test_postgres(self):
        """Test PostgreSQL connection"""
        try:
            connection = psycopg2.connect(
                host=self.config['host'],
                port=self.config['port'],
                user=self.config['user'],
                password=self.config['password'],
                database=self.config.get('database', 'postgres'),
                connect_timeout=10
            )
            
            with connection.cursor() as cursor:
                cursor.execute("SELECT version()")
                version = cursor.fetchone()[0].split(',')[0]
                
                if self.config.get('database'):
                    cursor.execute(f"SELECT pg_size_pretty(pg_database_size('{self.config['database']}'))")
                    size = cursor.fetchone()[0]
                else:
                    size = "N/A"
            
            connection.close()
            
            return {
                'success': True,
                'database': self.config.get('database', 'postgres'),
                'version': version,
                'size': size
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def _test_mongodb(self):
        """Test MongoDB connection"""
        try:
            client = pymongo.MongoClient(
                host=self.config['host'],
                port=self.config['port'],
                username=self.config.get('user'),
                password=self.config.get('password'),
                serverSelectionTimeoutMS=10000
            )
            
            # Test connection
            client.admin.command('ping')
            
            # Get version
            server_info = client.server_info()
            version = server_info['version']
            
            # Get database size
            if self.config.get('database'):
                db = client[self.config['database']]
                stats = db.command('dbStats')
                size_mb = stats['dataSize'] / (1024 * 1024)
                size = f"{size_mb:.2f} MB"
            else:
                size = "N/A"
            
            client.close()
            
            return {
                'success': True,
                'database': self.config.get('database', 'N/A'),
                'version': version,
                'size': size
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def _test_sqlite(self):
        """Test SQLite connection"""
        try:
            import os
            
            db_path = self.config.get('database')
            if not db_path:
                return {
                    'success': False,
                    'error': 'Database path is required for SQLite'
                }
            
            if not os.path.exists(db_path):
                return {
                    'success': False,
                    'error': f'Database file not found: {db_path}'
                }
            
            connection = sqlite3.connect(db_path, timeout=10)
            cursor = connection.cursor()
            cursor.execute("SELECT sqlite_version()")
            version = cursor.fetchone()[0]
            
            # Get file size
            size_bytes = os.path.getsize(db_path)
            size_mb = size_bytes / (1024 * 1024)
            size = f"{size_mb:.2f} MB"
            
            connection.close()
            
            return {
                'success': True,
                'database': db_path,
                'version': f"SQLite {version}",
                'size': size
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def _test_mssql(self):
        """Test SQL Server connection"""
        try:
            import pymssql
            
            connection = pymssql.connect(
                server=self.config['host'],
                port=self.config['port'],
                user=self.config['user'],
                password=self.config['password'],
                database=self.config.get('database', 'master'),
                timeout=10
            )
            
            with connection.cursor() as cursor:
                cursor.execute("SELECT @@VERSION")
                version = cursor.fetchone()[0].split('\n')[0]
                
                if self.config.get('database'):
                    cursor.execute(f"""
                        SELECT 
                            CAST(SUM(size) * 8.0 / 1024 AS DECIMAL(10,2))
                        FROM sys.master_files
                        WHERE database_id = DB_ID('{self.config['database']}')
                    """)
                    size_mb = cursor.fetchone()[0]
                    size = f"{size_mb} MB" if size_mb else "N/A"
                else:
                    size = "N/A"
            
            connection.close()
            
            return {
                'success': True,
                'database': self.config.get('database', 'master'),
                'version': version,
                'size': size
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
