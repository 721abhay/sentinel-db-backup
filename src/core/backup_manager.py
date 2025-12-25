"""
Backup Manager - Core backup orchestration
"""

import os
import time
import gzip
import shutil
from datetime import datetime
from pathlib import Path
from utils.logger import get_logger, log_backup_operation
from utils.notifier import send_slack_notification
from storage.storage_factory import StorageFactory
from database.database_factory import DatabaseFactory

logger = get_logger()


class BackupManager:
    """Manages database backup operations"""
    
    def __init__(self, db_config, storage_config, backup_config, notification_config=None):
        """
        Initialize backup manager
        
        Args:
            db_config: Database configuration
            storage_config: Storage configuration
            backup_config: Backup configuration
            notification_config: Notification configuration (optional)
        """
        self.db_config = db_config
        self.storage_config = storage_config
        self.backup_config = backup_config
        self.notification_config = notification_config or {}
        
        # Create database handler
        self.db_handler = DatabaseFactory.create(db_config)
        
        # Create storage handler
        self.storage_handler = StorageFactory.create(storage_config)
    
    def execute_backup(self):
        """
        Execute backup operation
        
        Returns:
            dict: Result with success status and details
        """
        start_time = time.time()
        temp_file = None
        
        try:
            # Clean up old temporary files from previous failed runs
            self._cleanup_old_temp_files()
            
            logger.info(f"Starting {self.backup_config['type']} backup for {self.db_config['type']} database: {self.db_config['database']}")
            
            # Generate backup filename
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            db_name = self.db_config['database'].replace('/', '_').replace('\\', '_').replace(':', '_').replace('.', '_')
            backup_filename = f"{db_name}_{timestamp}"
            
            # Get file extension based on database type
            extension = self.db_handler.get_backup_extension()
            backup_filename += extension
            
            # Create temporary directory
            temp_dir = Path('./temp_backups')
            temp_dir.mkdir(parents=True, exist_ok=True)
            temp_file = temp_dir / backup_filename
            
            # Execute database-specific backup
            logger.info("Creating database backup...")
            self.db_handler.backup(
                str(temp_file),
                backup_type=self.backup_config['type'],
                tables=self.backup_config.get('tables')
            )
            
            # Compress if requested
            if self.backup_config.get('compress', True):
                logger.info("Compressing backup file...")
                compressed_file = self._compress_file(temp_file)
                if temp_file.exists():
                    temp_file.unlink()  # Remove uncompressed file
                temp_file = compressed_file
                backup_filename += '.gz'
            
            # Encrypt if key is provided
            encryption_key = self.backup_config.get('encryption_key') or os.getenv('BACKUP_ENCRYPTION_KEY')
            if encryption_key:
                from utils.encryption import BackupEncryptor
                encryptor = BackupEncryptor(encryption_key)
                encrypted_file = encryptor.encrypt_file(temp_file)
                if temp_file.exists():
                    temp_file.unlink()  # Remove un-encrypted file
                temp_file = encrypted_file
                backup_filename += '.enc'
                logger.info("Backup file encrypted successfully")

            # Get file size
            file_size_bytes = temp_file.stat().st_size
            file_size_mb = file_size_bytes / (1024 * 1024)
            
            # Upload to storage with retries
            max_retries = 3
            retry_count = 0
            storage_path = None
            
            while retry_count < max_retries:
                try:
                    logger.info(f"Uploading to {self.storage_config['type']} storage (Attempt {retry_count + 1}/{max_retries})...")
                    # Note: We simulate a progress bar for better UX
                    from tqdm import tqdm
                    import time
                    
                    file_size = temp_file.stat().st_size
                    with tqdm(total=file_size, unit='B', unit_scale=True, desc="Uploading") as pbar:
                        # Since handlers don't natively support callbacks yet, we update at the end
                        # or ideally wrap the upload. For now, a simple visual update.
                        storage_path = self.storage_handler.upload(str(temp_file), backup_filename)
                        pbar.update(file_size)
                    break
                except Exception as upload_err:
                    retry_count += 1
                    if retry_count >= max_retries:
                        raise upload_err
                    wait_time = 2 ** retry_count
                    logger.warning(f"Upload failed: {str(upload_err)}. Retrying in {wait_time}s...")
                    time.sleep(wait_time)
            
            # Clean up temp file
            if temp_file.exists():
                temp_file.unlink()
            
            # Implement retention policy
            retention_days = self.backup_config.get('retention_days') or int(os.getenv('BACKUP_RETENTION_DAYS', 0))
            if retention_days > 0:
                self._apply_retention_policy(retention_days)

            # Calculate duration
            duration = time.time() - start_time
            
            # Prepare result
            result = {
                'success': True,
                'backup_file': storage_path,
                'size_mb': file_size_mb,
                'duration': duration,
                'timestamp': timestamp,
                'encrypted': bool(encryption_key)
            }
            
            # Log operation
            log_backup_operation(logger, 'backup', self.db_config, result)
            
            # Send notification
            if self.notification_config.get('slack_webhook') or self.notification_config.get('discord_webhook'):
                self._send_notification(result)
            
            return result

        except Exception as e:
            duration = time.time() - start_time
            error_msg = str(e)
            logger.error(f"Backup failed: {error_msg}", exc_info=True)
            
            # Clean up temp file if exists
            if temp_file and temp_file.exists():
                temp_file.unlink()
            
            result = {
                'success': False,
                'error': error_msg,
                'duration': duration
            }
            
            # Log operation
            log_backup_operation(logger, 'backup', self.db_config, result)
            
            # Send error notification
            if self.notification_config.get('slack_webhook') or self.notification_config.get('discord_webhook'):
                self._send_notification(result)
            
            return result

    def _apply_retention_policy(self, days):
        """Delete backups older than specified days"""
        try:
            logger.info(f"Applying retention policy: deleting backups older than {days} days")
            files = self.storage_handler.list_files()
            now = datetime.now()
            
            deleted_count = 0
            for file_info in files:
                # Get file date
                file_date = None
                if isinstance(file_info['date'], (int, float)):
                    file_date = datetime.fromtimestamp(file_info['date'])
                else:
                    try:
                        file_date = datetime.fromisoformat(file_info['date'].replace('Z', '+00:00'))
                    except:
                        continue
                
                if not file_date:
                    continue
                    
                age = now - file_date.replace(tzinfo=None)
                if age.days >= days:
                    logger.info(f"Deleting old backup: {file_info['name']} (Age: {age.days} days)")
                    if hasattr(self.storage_handler, 'delete'):
                        self.storage_handler.delete(file_info['name'])
                        deleted_count += 1
            
            if deleted_count > 0:
                logger.info(f"Retention policy applied: deleted {deleted_count} old backups")
        except Exception as e:
            logger.warning(f"Failed to apply retention policy: {str(e)}")
    
    def _compress_file(self, file_path):
        """
        Compress file using gzip
        
        Args:
            file_path: Path to file to compress
        
        Returns:
            Path: Path to compressed file
        """
        compressed_path = Path(str(file_path) + '.gz')
        
        with open(file_path, 'rb') as f_in:
            with gzip.open(compressed_path, 'wb', compresslevel=6) as f_out:
                shutil.copyfileobj(f_in, f_out)
        
        return compressed_path
    
    def _send_notification(self, result):
        """Send notification about backup result to all configured channels"""
        try:
            # Slack
            slack_webhook = self.notification_config.get('slack_webhook')
            if slack_webhook:
                from utils.notifier import send_slack_notification
                send_slack_notification(
                    slack_webhook,
                    'backup',
                    self.db_config['database'],
                    'SUCCESS' if result['success'] else 'FAILED',
                    result['duration'],
                    result.get('size_mb', 0),
                    result.get('error')
                )
            
            # Discord
            discord_webhook = self.notification_config.get('discord_webhook')
            if discord_webhook:
                from utils.discord_notifier import send_discord_notification
                send_discord_notification(
                    discord_webhook,
                    'backup',
                    self.db_config['database'],
                    'SUCCESS' if result['success'] else 'FAILED',
                    result['duration'],
                    result.get('size_mb', 0),
                    result.get('error')
                )
        except Exception as e:
            logger.error(f"Failed to send notification: {str(e)}")
