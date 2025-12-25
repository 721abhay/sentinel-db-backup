"""
Storage Factory - Creates storage handlers
"""

from storage.local_storage import LocalStorage
from storage.s3_storage import S3Storage
from storage.gcs_storage import GCSStorage
from storage.azure_storage import AzureStorage


class StorageFactory:
    """Factory for creating storage handlers"""
    
    @staticmethod
    def create(storage_config):
        """
        Create storage handler based on configuration
        
        Args:
            storage_config: Storage configuration dictionary
        
        Returns:
            StorageHandler: Appropriate storage handler instance
        """
        storage_type = storage_config['type'].lower()
        
        if storage_type == 'local':
            return LocalStorage(storage_config)
        elif storage_type == 's3':
            return S3Storage(storage_config)
        elif storage_type == 'gcs':
            return GCSStorage(storage_config)
        elif storage_type == 'azure':
            return AzureStorage(storage_config)
        else:
            raise ValueError(f"Unsupported storage type: {storage_type}")
