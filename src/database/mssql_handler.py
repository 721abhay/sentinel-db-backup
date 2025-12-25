"""
Microsoft SQL Server Database Handler
"""

import subprocess
from database.base_handler import DatabaseHandler
from utils.logger import get_logger

logger = get_logger()


class MSSQLHandler(DatabaseHandler):
    """Handler for Microsoft SQL Server databases"""
    
    def backup(self, output_file, backup_type='full', tables=None):
        """Create SQL Server backup with memory-efficient streaming"""
        connection = None
        try:
            import pymssql
            
            # Connect to SQL Server
            connection = pymssql.connect(
                server=self.config['host'],
                port=self.config['port'],
                user=self.config['user'],
                password=self.config['password'],
                database=self.config['database']
            )
            
            with open(output_file, 'w', encoding='utf-8') as f:
                # Write header
                f.write(f"-- SQL Server Backup\n")
                f.write(f"-- Database: {self.config['database']}\n")
                f.write(f"-- Server: {self.config['host']}\n\n")
                
                with connection.cursor() as cursor:
                    # Get tables to backup
                    if tables:
                        table_list = tables
                    else:
                        cursor.execute("""
                            SELECT TABLE_NAME 
                            FROM INFORMATION_SCHEMA.TABLES 
                            WHERE TABLE_TYPE = 'BASE TABLE'
                        """)
                        table_list = [row[0] for row in cursor.fetchall()]
                    
                    # Backup each table
                    for table in table_list:
                        logger.debug(f"Backing up table: {table}")
                        
                        # Get table schema
                        cursor.execute(f"""
                            SELECT COLUMN_NAME, DATA_TYPE, CHARACTER_MAXIMUM_LENGTH,
                                   IS_NULLABLE, COLUMN_DEFAULT
                            FROM INFORMATION_SCHEMA.COLUMNS
                            WHERE TABLE_NAME = '{table}'
                            ORDER BY ORDINAL_POSITION
                        """)
                        columns = cursor.fetchall()
                        
                        # Write CREATE TABLE statement
                        f.write(f"\n-- Table: {table}\n")
                        f.write(f"IF OBJECT_ID('{table}', 'U') IS NOT NULL DROP TABLE [{table}];\n")
                        f.write(f"CREATE TABLE [{table}] (\n")
                        
                        col_defs = []
                        for col in columns:
                            col_name, data_type, max_length, is_nullable, default = col
                            col_def = f"  [{col_name}] {data_type}"
                            
                            if max_length and data_type in ('varchar', 'nvarchar', 'char', 'nchar'):
                                col_def += f"({max_length})"
                            
                            if is_nullable == 'NO':
                                col_def += " NOT NULL"
                            
                            if default:
                                col_def += f" DEFAULT {default}"
                            
                            col_defs.append(col_def)
                        
                        f.write(',\n'.join(col_defs))
                        f.write("\n);\n\n")
                        
                        # Get table data - Fetch in chunks for memory efficiency
                        cursor.execute(f"SELECT * FROM [{table}]")
                        
                        col_names = [col[0] for col in columns]
                        cols_str = ', '.join([f'[{col}]' for col in col_names])
                        
                        while True:
                            # Fetch 1000 rows at a time
                            rows = cursor.fetchmany(1000)
                            if not rows:
                                break
                                
                            for row in rows:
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
                                f.write(f"INSERT INTO [{table}] ({cols_str}) VALUES ({vals_str});\n")
            
            logger.info(f"SQL Server backup created: {output_file}")
            return True
            
        except Exception as e:
            logger.error(f"SQL Server backup failed: {str(e)}")
            raise
        finally:
            if connection:
                connection.close()
    
    def restore(self, backup_file, tables=None, drop_existing=False):
        """Restore SQL Server database with streaming"""
        connection = None
        try:
            import pymssql
            
            connection = pymssql.connect(
                server=self.config['host'],
                port=self.config['port'],
                user=self.config['user'],
                password=self.config['password'],
                database=self.config['database']
            )
            
            # Streaming restoration to handle large files
            with open(backup_file, 'r', encoding='utf-8') as f:
                statement = []
                with connection.cursor() as cursor:
                    for line in f:
                        processed_line = line.strip()
                        if not processed_line or processed_line.startswith('--'):
                            continue
                        
                        # Handle SQL Server batch separator
                        if processed_line.upper() == 'GO':
                            if statement:
                                try:
                                    cursor.execute('\n'.join(statement))
                                    statement = []
                                except Exception as e:
                                    logger.warning(f"Batch execution failed: {str(e)[:100]}")
                                    statement = []
                            continue

                        statement.append(line)
                        
                        # In many SQL files, ; is also a separator
                        if processed_line.endswith(';'):
                            sql = '\n'.join(statement)
                            try:
                                cursor.execute(sql)
                                statement = []
                            except Exception as e:
                                logger.warning(f"Statement failed: {str(e)[:100]}")
                                statement = []
                    
                    # Final statement if exists
                    if statement:
                        try:
                            cursor.execute('\n'.join(statement))
                        except Exception:
                            pass
            
            connection.commit()
            logger.info(f"SQL Server database restored from: {backup_file}")
            return []
            
        except Exception as e:
            logger.error(f"SQL Server restore failed: {str(e)}")
            raise
        finally:
            if connection:
                connection.close()
    
    def get_backup_extension(self):
        """Get backup file extension"""
        return '.sql'
