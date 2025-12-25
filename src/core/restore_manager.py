"""
Restore Manager - Database restore operations
"""

import os
import time
import gzip
import shutil
from pathlib import Path
from utils.logger import get_logger, log_backup_operation
from database.database_factory import DatabaseFactory
from storage.storage_factory import StorageFactory
from utils.encryption import BackupEncryptor

logger = get_logger()


class RestoreManager:
    """Manages database restore operations"""
    
    def __init__(self, db_config, restore_config):
        """
        Initialize restore manager
        
        Args:
            db_config: Database configuration
            restore_config: Restore configuration
        """
        self.db_config = db_config
        self.restore_config = restore_config
        
        # Create database handler
        self.db_handler = DatabaseFactory.create(db_config)
        
        # Create storage handler (using storage type from config)
        storage_type = restore_config.get('storage_type', 'local')
        storage_config = {
            'type': storage_type,
            'local_path': restore_config.get('local_path', './backups'),
            's3_bucket': restore_config.get('s3_bucket'),
            's3_region': restore_config.get('s3_region', 'us-east-1'),
            'gcs_bucket': restore_config.get('gcs_bucket'),
            'azure_container': restore_config.get('azure_container'),
        }
        self.storage_handler = StorageFactory.create(storage_config)
    
    def execute_restore(self):
        """
        Execute restore operation
        
        Returns:
            dict: Result with success status and details
        """
        start_time = time.time()
        temp_file = None
        temp_dir = None
        
        try:
            logger.info(f"Starting restore operation for {self.db_config['type']} database: {self.db_config['database']}")
            
            # Create temporary directory for restoration
            temp_dir = Path('./temp_restore')
            temp_dir.mkdir(parents=True, exist_ok=True)
            
            # Download file from storage
            backup_source = self.restore_config['backup_file']
            backup_filename = os.path.basename(backup_source)
            temp_file = temp_dir / backup_filename
            # 1. Download from storage
            logger.info(f"Downloading backup from {self.restore_config['storage_type']}...")
            with tqdm(total=0, unit='B', unit_scale=True, desc="Downloading", bar_format="{desc}: {percentage:3.0f}%|{bar}| {n_fmt}/{total_fmt} [{elapsed}<{remaining}]") as pbar:
                # Assuming storage_handler.download can accept a callback for progress or we check size after
                # For now, we'll download and then update the progress bar with the final size.
                # A more robust solution would involve modifying the storage_handler.download method
                # to accept a progress callback.
                self.storage_handler.download(self.restore_config['backup_file'], str(temp_file))
                # Update pbar if we can get file size after download
                if temp_file.exists():
                    size = os.path.getsize(temp_file)
                    pbar.total = size
                    pbar.update(size)
            
            # `temp_file` is already set to the downloaded file path
            # The original code continues with `temp_file`
            # Decrypt if needed
            if str(temp_file).endswith('.enc'):
                encryption_key = self.restore_config.get('encryption_key') or os.getenv('BACKUP_ENCRYPTION_KEY')
                if not encryption_key:
                    raise Exception("Backup is encrypted but no encryption key was provided")
                
                encryptor = BackupEncryptor(encryption_key)
                decrypted_file = encryptor.decrypt_file(temp_file)
                if temp_file.exists():
                    temp_file.unlink()  # Remove encrypted file
                temp_file = decrypted_file
                logger.info("Backup file decrypted successfully")

            # Decompress if needed
            if str(temp_file).endswith('.gz'):
                logger.info("Decompressing backup file...")
                decompressed_file = self._decompress_file(temp_file)
                if temp_file.exists():
                    temp_file.unlink()  # Remove compressed file
                temp_file = decompressed_file
            
            # Execute database-specific restore
            logger.info("Executing database restore...")
            self.db_handler.restore(
                str(temp_file),
                tables=self.restore_config.get('tables'),
                drop_existing=self.restore_config.get('drop_existing', False)
            )
            
            # Clean up temp files
            if temp_file and temp_file.exists():
                temp_file.unlink()
            
            if temp_dir and temp_dir.exists():
                shutil.rmtree(temp_dir)
            
            # Calculate duration
            duration = time.time() - start_time
            
            # Prepare result
            result = {
                'success': True,
                'duration': duration
            }
            
            # Log operation
            log_backup_operation(logger, 'restore', self.db_config, result)
            
            return result
            
        except Exception as e:
            duration = time.time() - start_time
            error_msg = str(e)
            logger.error(f"Restore failed: {error_msg}", exc_info=True)
            
            # Clean up temp file if exists
            if temp_file and temp_file.exists():
                temp_file.unlink()
            
            if temp_dir and temp_dir.exists():
                shutil.rmtree(temp_dir)
            
            result = {
                'success': False,
                'error': error_msg,
                'duration': duration
            }
            
            # Log operation
            log_backup_operation(logger, 'restore', self.db_config, result)
            
            return result
    
    def _decompress_file(self, compressed_file):
        """
        Decompress gzip file
        
        Args:
            compressed_file: Path to compressed file
        
        Returns:
            Path: Path to decompressed file
        """
        # Remove .gz extension for decompressed file
        decompressed_name = compressed_file.name
        if decompressed_name.endswith('.gz'):
            decompressed_name = decompressed_name[:-3]
        else:
            decompressed_name += '.decompressed'
            
        decompressed_path = compressed_file.parent / decompressed_name
        
        with gzip.open(compressed_file, 'rb') as f_in:
            with open(decompressed_path, 'wb') as f_out:
                shutil.copyfileobj(f_in, f_out)
        
        return decompressed_path
