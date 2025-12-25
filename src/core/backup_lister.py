"""
Backup Lister - List available backups
"""

from storage.storage_factory import StorageFactory
from utils.logger import get_logger
from datetime import datetime

logger = get_logger()


class BackupLister:
    """List available backups from storage"""
    
    def __init__(self, storage_type, storage_path):
        """
        Initialize backup lister
        
        Args:
            storage_type: Type of storage (local, s3, gcs, azure)
            storage_path: Storage path or bucket name
        """
        self.storage_type = storage_type
        
        # Create storage config
        if storage_type == 'local':
            storage_config = {
                'type': 'local',
                'local_path': storage_path
            }
        elif storage_type == 's3':
            storage_config = {
                'type': 's3',
                's3_bucket': storage_path
            }
        elif storage_type == 'gcs':
            storage_config = {
                'type': 'gcs',
                'gcs_bucket': storage_path
            }
        elif storage_type == 'azure':
            storage_config = {
                'type': 'azure',
                'azure_container': storage_path
            }
        else:
            raise ValueError(f"Unsupported storage type: {storage_type}")
        
        self.storage_handler = StorageFactory.create(storage_config)
    
    def list(self, limit=20):
        """
        List available backups
        
        Args:
            limit: Maximum number of backups to list
        
        Returns:
            list: List of backup information dictionaries
        """
        try:
            backups = self.storage_handler.list_files(limit=limit)
            
            # Format dates
            for backup in backups:
                if isinstance(backup['date'], float):
                    # Unix timestamp
                    backup['date'] = datetime.fromtimestamp(backup['date']).strftime('%Y-%m-%d %H:%M:%S')
                elif isinstance(backup['date'], str):
                    # ISO format - keep as is or reformat
                    try:
                        dt = datetime.fromisoformat(backup['date'].replace('Z', '+00:00'))
                        backup['date'] = dt.strftime('%Y-%m-%d %H:%M:%S')
                    except:
                        pass
            
            return backups
            
        except Exception as e:
            logger.error(f"Failed to list backups: {str(e)}")
            raise
