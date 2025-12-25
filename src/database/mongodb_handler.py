"""
MongoDB Database Handler
"""

import subprocess
import os
from pathlib import Path
from database.base_handler import DatabaseHandler
from utils.logger import get_logger

logger = get_logger()


class MongoDBHandler(DatabaseHandler):
    """Handler for MongoDB databases using native archive support"""
    
    def backup(self, output_file, backup_type='full', tables=None):
        """Create MongoDB backup using mongodump with --archive for efficiency"""
        try:
            # Build mongodump command
            # Using --archive enables streaming to a single file without a temp directory
            cmd = [
                'mongodump',
                f'--host={self.config["host"]}',
                f'--port={self.config["port"]}',
                f'--db={self.config["database"]}',
                f'--archive={output_file}'
            ]
            
            # Add authentication if provided
            if self.config.get('user'):
                cmd.append(f'--username={self.config["user"]}')
                cmd.append(f'--password={self.config["password"]}')
                # For safety, authentication database might be needed
                cmd.append('--authenticationDatabase=admin')
            
            # Add specific collections if requested
            if tables:
                for collection in tables:
                    cmd.extend(['--collection', collection])
            
            logger.debug(f"Executing: mongodump with --archive")
            
            result = subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=3600
            )
            
            if result.returncode != 0:
                # Handle potential auth failures or missing tools
                raise Exception(f"mongodump failed: {result.stderr}")
            
            logger.info(f"MongoDB backup created successfully: {output_file}")
            return True
            
        except FileNotFoundError:
            logger.error("mongodump not found. Please install MongoDB Database Tools.")
            raise Exception("mongodump command not found")
        except Exception as e:
            logger.error(f"MongoDB backup failed: {str(e)}")
            raise
    
    def restore(self, backup_file, tables=None, drop_existing=False):
        """Restore MongoDB database using mongorestore with --archive"""
        try:
            if not Path(backup_file).exists():
                raise FileNotFoundError(f"Backup file not found: {backup_file}")

            # Build mongorestore command
            cmd = [
                'mongorestore',
                f'--host={self.config["host"]}',
                f'--port={self.config["port"]}',
                f'--archive={backup_file}'
            ]
            
            # Add authentication if provided
            if self.config.get('user'):
                cmd.append(f'--username={self.config["user"]}')
                cmd.append(f'--password={self.config["password"]}')
                cmd.append('--authenticationDatabase=admin')
            
            if drop_existing:
                cmd.append('--drop')
            
            # If we want to restore specific collections from the archive
            # mongorestore --archive supports namespaces
            # Note: This requires the archive to contain those collections
            
            logger.debug(f"Executing: mongorestore with --archive")
            
            result = subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=3600
            )
            
            if result.returncode != 0:
                raise Exception(f"mongorestore failed: {result.stderr}")
            
            logger.info(f"MongoDB database restored successfully from: {backup_file}")
            return []
            
        except Exception as e:
            logger.error(f"MongoDB restore failed: {str(e)}")
            raise
    
    def get_backup_extension(self):
        """Get backup file extension"""
        return '.archive'
