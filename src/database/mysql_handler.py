"""
MySQL Database Handler
"""

import subprocess
import pymysql
import os
import tempfile
from database.base_handler import DatabaseHandler
from utils.logger import get_logger

logger = get_logger()


class MySQLHandler(DatabaseHandler):
    """Handler for MySQL databases"""
    
    def backup(self, output_file, backup_type='full', tables=None):
        """Create MySQL backup using mysqldump with secure password handling"""
        config_file = None
        try:
            # Create a temporary options file for secure authentication
            with tempfile.NamedTemporaryFile(mode='w', suffix='.cnf', delete=False) as tf:
                tf.write("[client]\n")
                tf.write(f"host={self.config['host']}\n")
                tf.write(f"port={self.config['port']}\n")
                tf.write(f"user={self.config['user']}\n")
                tf.write(f"password={self.config['password']}\n")
                config_file = tf.name

            # Build mysqldump command
            cmd = [
                'mysqldump',
                f'--defaults-extra-file={config_file}',
                '--single-transaction',
                '--quick',
                '--lock-tables=false',
                self.config['database']
            ]
            
            # Add specific tables if requested
            if tables:
                cmd.extend(tables)
            
            logger.debug(f"Executing: mysqldump (secure auth)")
            
            with open(output_file, 'w', encoding='utf-8') as f:
                result = subprocess.run(
                    cmd,
                    stdout=f,
                    stderr=subprocess.PIPE,
                    text=True,
                    timeout=3600
                )
            
            if result.returncode != 0:
                raise Exception(f"mysqldump failed: {result.stderr}")
            
            logger.info(f"MySQL backup created: {output_file}")
            return True
            
        except FileNotFoundError:
            logger.warning("mysqldump not found, using Python-based backup")
            return self._python_backup(output_file, tables)
        except Exception as e:
            logger.error(f"MySQL backup failed: {str(e)}")
            raise
        finally:
            if config_file and os.path.exists(config_file):
                os.unlink(config_file)
    
    def _python_backup(self, output_file, tables=None):
        """Python-based backup using pymysql with memory-efficient streaming"""
        connection = None
        try:
            connection = pymysql.connect(
                host=self.config['host'],
                port=self.config['port'],
                user=self.config['user'],
                password=self.config['password'],
                database=self.config['database'],
                cursorclass=pymysql.cursors.SSCursor
            )
            
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(f"-- MySQL Backup\n")
                f.write(f"-- Database: {self.config['database']}\n")
                f.write(f"-- Host: {self.config['host']}\n\n")
                
                with connection.cursor() as cursor:
                    if tables:
                        table_list = tables
                    else:
                        cursor.execute("SHOW TABLES")
                        table_list = [row[0] for row in cursor.fetchall()]
                    
                for table in table_list:
                    logger.debug(f"Backing up table: {table}")
                    
                    with connection.cursor() as cursor:
                        cursor.execute(f"SHOW CREATE TABLE `{table}`")
                        create_stmt = cursor.fetchone()[1]
                        f.write(f"\n-- Table: {table}\n")
                        f.write(f"DROP TABLE IF EXISTS `{table}`;\n")
                        f.write(f"{create_stmt};\n\n")
                        
                        cursor.execute(f"DESCRIBE `{table}`")
                        columns = [col[0] for col in cursor.fetchall()]
                        cols_str = ', '.join([f'`{col}`' for col in columns])
                        
                        cursor.execute(f"SELECT * FROM `{table}`")
                        while True:
                            row = cursor.fetchone()
                            if not row:
                                break
                                
                            values = []
                            for val in row:
                                if val is None:
                                    values.append('NULL')
                                elif isinstance(val, (int, float)):
                                    values.append(str(val))
                                else:
                                    val_str = str(val).replace("'", "''")
                                    values.append(f"'{val_str}'")
                            
                            vals_str = ', '.join(values)
                            f.write(f"INSERT INTO `{table}` ({cols_str}) VALUES ({vals_str});\n")
            
            logger.info(f"Python-based MySQL backup created: {output_file}")
            return True
        except Exception as e:
            logger.error(f"Python-based MySQL backup failed: {str(e)}")
            raise
        finally:
            if connection:
                connection.close()
    
    def restore(self, backup_file, tables=None, drop_existing=False):
        """Restore MySQL database with secure auth"""
        config_file = None
        try:
            with tempfile.NamedTemporaryFile(mode='w', suffix='.cnf', delete=False) as tf:
                tf.write("[client]\n")
                tf.write(f"host={self.config['host']}\n")
                tf.write(f"port={self.config['port']}\n")
                tf.write(f"user={self.config['user']}\n")
                tf.write(f"password={self.config['password']}\n")
                config_file = tf.name

            cmd = [
                'mysql',
                f'--defaults-extra-file={config_file}',
                self.config['database']
            ]
            
            with open(backup_file, 'r', encoding='utf-8') as f:
                result = subprocess.run(
                    cmd,
                    stdin=f,
                    stderr=subprocess.PIPE,
                    text=True,
                    timeout=3600
                )
            
            if result.returncode != 0:
                raise Exception(f"mysql restore failed: {result.stderr}")
            
            logger.info(f"MySQL database restored from: {backup_file}")
            return []
        except FileNotFoundError:
            logger.warning("mysql command not found, using Python-based restore")
            return self._python_restore(backup_file, tables, drop_existing)
        except Exception as e:
            logger.error(f"MySQL restore failed: {str(e)}")
            raise
        finally:
            if config_file and os.path.exists(config_file):
                os.unlink(config_file)
    
    def _python_restore(self, backup_file, tables=None, drop_existing=False):
        """Python-based restore with streaming"""
        connection = None
        try:
            connection = pymysql.connect(
                host=self.config['host'],
                port=self.config['port'],
                user=self.config['user'],
                password=self.config['password'],
                database=self.config['database']
            )
            
            with open(backup_file, 'r', encoding='utf-8') as f:
                statement = []
                with connection.cursor() as cursor:
                    for line in f:
                        line_stripped = line.strip()
                        if not line_stripped or line_stripped.startswith('--') or line_stripped.startswith('/*'):
                            continue
                            
                        statement.append(line)
                        if line_stripped.endswith(';'):
                            sql = ' '.join(statement)
                            try:
                                cursor.execute(sql)
                                statement = []
                            except Exception as e:
                                logger.warning(f"SQL Execution failed: {str(e)[:100]}")
                                statement = []
            
            connection.commit()
            logger.info(f"Python-based MySQL restore completed")
            return []
        except Exception as e:
            logger.error(f"Python-based MySQL restore failed: {str(e)}")
            raise
        finally:
            if connection:
                connection.close()
    
    def get_backup_extension(self):
        return '.sql'
