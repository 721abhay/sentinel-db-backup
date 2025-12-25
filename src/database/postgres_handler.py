"""
PostgreSQL Database Handler
"""

import subprocess
import psycopg2
from database.base_handler import DatabaseHandler
from utils.logger import get_logger

logger = get_logger()


class PostgresHandler(DatabaseHandler):
    """Handler for PostgreSQL databases"""
    
    def backup(self, output_file, backup_type='full', tables=None):
        """Create PostgreSQL backup using pg_dump"""
        try:
            # Set password environment variable
            import os
            env = os.environ.copy()
            env['PGPASSWORD'] = self.config['password']
            
            # Build pg_dump command
            cmd = [
                'pg_dump',
                f'--host={self.config["host"]}',
                f'--port={self.config["port"]}',
                f'--username={self.config["user"]}',
                '--format=plain',
                '--no-owner',
                '--no-acl',
            ]
            
            # Add specific tables if requested
            if tables:
                for table in tables:
                    cmd.extend(['--table', table])
            
            # Add database name
            cmd.append(self.config['database'])
            
            # Execute pg_dump
            logger.debug(f"Executing: pg_dump")
            
            with open(output_file, 'w', encoding='utf-8') as f:
                result = subprocess.run(
                    cmd,
                    stdout=f,
                    stderr=subprocess.PIPE,
                    text=True,
                    env=env,
                    timeout=3600
                )
            
            if result.returncode != 0:
                raise Exception(f"pg_dump failed: {result.stderr}")
            
            logger.info(f"PostgreSQL backup created: {output_file}")
            return True
            
        except FileNotFoundError:
            logger.error("pg_dump not found. Please install PostgreSQL client tools.")
            raise Exception("pg_dump command not found")
        except Exception as e:
            logger.error(f"PostgreSQL backup failed: {str(e)}")
            raise
    
    def restore(self, backup_file, tables=None, drop_existing=False):
        """Restore PostgreSQL database"""
        try:
            import os
            env = os.environ.copy()
            env['PGPASSWORD'] = self.config['password']
            
            # Try using psql command
            cmd = [
                'psql',
                f'--host={self.config["host"]}',
                f'--port={self.config["port"]}',
                f'--username={self.config["user"]}',
                '--dbname=' + self.config['database']
            ]
            
            with open(backup_file, 'r', encoding='utf-8') as f:
                result = subprocess.run(
                    cmd,
                    stdin=f,
                    stderr=subprocess.PIPE,
                    text=True,
                    env=env,
                    timeout=3600
                )
            
            if result.returncode != 0:
                raise Exception(f"psql restore failed: {result.stderr}")
            
            logger.info(f"PostgreSQL database restored from: {backup_file}")
            return []
            
        except Exception as e:
            logger.error(f"PostgreSQL restore failed: {str(e)}")
            raise
    
    def get_backup_extension(self):
        """Get backup file extension"""
        return '.sql'
