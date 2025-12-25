"""
SQLite Database Handler
"""

import shutil
import sqlite3
import os
from pathlib import Path
from database.base_handler import DatabaseHandler
from utils.logger import get_logger

logger = get_logger()


class SQLiteHandler(DatabaseHandler):
    """Handler for SQLite databases"""
    
    def backup(self, output_file, backup_type='full', tables=None):
        """Create SQLite backup with memory-efficient streaming and native backup API"""
        try:
            db_path = self.config['database']
            
            if not Path(db_path).exists():
                raise FileNotFoundError(f"SQLite database not found: {db_path}")
            
            if tables:
                # Selective backup - export specific tables using streaming
                self._selective_backup(db_path, output_file, tables)
            else:
                # Full backup - Use native SQLite backup API (safe for concurrent access)
                self._native_backup(db_path, output_file)
            
            logger.info(f"SQLite backup created: {output_file}")
            return True
            
        except Exception as e:
            logger.error(f"SQLite backup failed: {str(e)}")
            raise
            
    def _native_backup(self, src_path, dest_path):
        """Use SQLite's native backup API for consistent full backups"""
        src = sqlite3.connect(src_path)
        dest = sqlite3.connect(dest_path)
        with dest:
            src.backup(dest)
        dest.close()
        src.close()
    
    def _selective_backup(self, db_path, output_file, tables):
        """Backup specific tables using fetchmany for memory efficiency"""
        source_conn = None
        backup_conn = None
        try:
            source_conn = sqlite3.connect(db_path)
            backup_conn = sqlite3.connect(output_file)
            
            source_cursor = source_conn.cursor()
            backup_cursor = backup_conn.cursor()
            
            for table in tables:
                # Get CREATE TABLE statement
                source_cursor.execute(
                    "SELECT sql FROM sqlite_master WHERE type='table' AND name=?", (table,)
                )
                row = source_cursor.fetchone()
                
                if not row:
                    logger.warning(f"Table not found: {table}")
                    continue
                
                create_stmt = row[0]
                
                # Create table in backup database
                backup_cursor.execute(create_stmt)
                
                # Copy data in chunks
                source_cursor.execute(f"SELECT * FROM `{table}`")
                while True:
                    rows = source_cursor.fetchmany(1000)
                    if not rows:
                        break
                        
                    placeholders = ','.join(['?' for _ in range(len(rows[0]))])
                    backup_cursor.executemany(
                        f"INSERT INTO `{table}` VALUES ({placeholders})",
                        rows
                    )
                
                backup_conn.commit()
            
        except Exception as e:
            logger.error(f"SQLite selective backup failed: {str(e)}")
            raise
        finally:
            if backup_conn: backup_conn.close()
            if source_conn: source_conn.close()
    
    def restore(self, backup_file, tables=None, drop_existing=False):
        """Restore SQLite database"""
        try:
            target_path = self.config['database']
            
            if tables:
                # Selective restore
                self._selective_restore(backup_file, target_path, tables, drop_existing)
            else:
                # Full restore
                if drop_existing and Path(target_path).exists():
                    Path(target_path).unlink()
                
                # Ensure target directory exists
                Path(target_path).parent.mkdir(parents=True, exist_ok=True)
                
                # Use native backup for restore as well if target isn't dropped
                if Path(target_path).exists():
                    self._native_backup(backup_file, target_path)
                else:
                    shutil.copy2(backup_file, target_path)
            
            logger.info(f"SQLite database restored to: {target_path}")
            return tables if tables else []
            
        except Exception as e:
            logger.error(f"SQLite restore failed: {str(e)}")
            raise
    
    def _selective_restore(self, backup_file, target_path, tables, drop_existing):
        """Restore specific tables using fetchmany"""
        backup_conn = None
        target_conn = None
        try:
            backup_conn = sqlite3.connect(backup_file)
            target_conn = sqlite3.connect(target_path)
            
            backup_cursor = backup_conn.cursor()
            target_cursor = target_conn.cursor()
            
            for table in tables:
                if drop_existing:
                    target_cursor.execute(f"DROP TABLE IF EXISTS `{table}`")
                
                backup_cursor.execute(
                    "SELECT sql FROM sqlite_master WHERE type='table' AND name=?", (table,)
                )
                row = backup_cursor.fetchone()
                
                if not row:
                    logger.warning(f"Table not found in backup: {table}")
                    continue
                
                create_stmt = row[0]
                
                # Create table
                try:
                    target_cursor.execute(create_stmt)
                except sqlite3.OperationalError:
                    # Table might already exist if drop_existing was false
                    pass
                
                # Copy data in chunks
                backup_cursor.execute(f"SELECT * FROM `{table}`")
                while True:
                    rows = backup_cursor.fetchmany(1000)
                    if not rows:
                        break
                        
                    placeholders = ','.join(['?' for _ in range(len(rows[0]))])
                    target_cursor.executemany(
                        f"INSERT INTO `{table}` VALUES ({placeholders})",
                        rows
                    )
                
                target_conn.commit()
            
        except Exception as e:
            logger.error(f"SQLite selective restore failed: {str(e)}")
            raise
        finally:
            if target_conn: target_conn.close()
            if backup_conn: backup_conn.close()
    
    def get_backup_extension(self):
        """Get backup file extension"""
        return '.db'
