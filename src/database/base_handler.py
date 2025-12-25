"""
Base Database Handler - Abstract base class
"""

from abc import ABC, abstractmethod


class DatabaseHandler(ABC):
    """Abstract base class for database handlers"""
    
    def __init__(self, config):
        """
        Initialize database handler
        
        Args:
            config: Database configuration dictionary
        """
        self.config = config
    
    @abstractmethod
    def backup(self, output_file, backup_type='full', tables=None):
        """
        Create database backup
        
        Args:
            output_file: Path to output backup file
            backup_type: Type of backup (full, incremental, differential)
            tables: List of specific tables to backup (optional)
        
        Returns:
            bool: True if successful
        """
        pass
    
    @abstractmethod
    def restore(self, backup_file, tables=None, drop_existing=False):
        """
        Restore database from backup
        
        Args:
            backup_file: Path to backup file
            tables: List of specific tables to restore (optional)
            drop_existing: Whether to drop existing tables
        
        Returns:
            list: List of restored tables
        """
        pass
    
    @abstractmethod
    def get_backup_extension(self):
        """
        Get file extension for backup files
        
        Returns:
            str: File extension (e.g., '.sql', '.dump')
        """
        pass
