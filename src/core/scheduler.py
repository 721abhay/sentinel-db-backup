"""
Backup Scheduler - Automatic backup scheduling
"""

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from utils.logger import get_logger
from core.backup_manager import BackupManager

logger = get_logger()


class BackupScheduler:
    """Schedule automatic backups"""
    
    def __init__(self, cron_expression, db_config, storage_config, backup_config, notification_config=None):
        """
        Initialize backup scheduler
        
        Args:
            cron_expression: Cron expression for scheduling
            db_config: Database configuration
            storage_config: Storage configuration
            backup_config: Backup configuration
            notification_config: Notification configuration (optional)
        """
        self.cron_expression = cron_expression
        self.db_config = db_config
        self.storage_config = storage_config
        self.backup_config = backup_config
        self.notification_config = notification_config
        
        self.scheduler = BackgroundScheduler()
    
    def start(self):
        """Start the scheduler"""
        try:
            # Parse cron expression
            # Format: minute hour day month day_of_week
            parts = self.cron_expression.split()
            
            if len(parts) != 5:
                raise ValueError("Cron expression must have 5 parts: minute hour day month day_of_week")
            
            minute, hour, day, month, day_of_week = parts
            
            # Create cron trigger
            trigger = CronTrigger(
                minute=minute,
                hour=hour,
                day=day,
                month=month,
                day_of_week=day_of_week
            )
            
            # Add job
            self.scheduler.add_job(
                self._execute_scheduled_backup,
                trigger=trigger,
                id='backup_job',
                name='Database Backup',
                replace_existing=True
            )
            
            # Start scheduler
            self.scheduler.start()
            
            # Start heartbeat thread for monitoring
            import threading
            from datetime import datetime
            import time
            def heartbeat():
                while True:
                    try:
                        with open('logs/heartbeat.txt', 'w') as f:
                            f.write(datetime.now().isoformat())
                    except Exception: # Catch specific exception if possible, or log it
                        pass # Suppress error to keep heartbeat running
                    time.sleep(60)
            
            heartbeat_thread = threading.Thread(target=heartbeat, daemon=True)
            heartbeat_thread.start()
            
            logger.info(f"Scheduler started with cron: {self.cron_expression}")
            logger.info(f"Next run: {self.scheduler.get_jobs()[0].next_run_time}")
            
        except Exception as e:
            logger.error(f"Failed to start scheduler: {str(e)}")
            raise
    
    def stop(self):
        """Stop the scheduler"""
        if self.scheduler.running:
            self.scheduler.shutdown()
            logger.info("Scheduler stopped")
    
    def _execute_scheduled_backup(self):
        """Execute scheduled backup"""
        try:
            logger.info("Executing scheduled backup...")
            
            # Create backup manager
            manager = BackupManager(
                self.db_config,
                self.storage_config,
                self.backup_config,
                self.notification_config
            )
            
            # Execute backup
            result = manager.execute_backup()
            
            if result['success']:
                logger.info(f"Scheduled backup completed successfully: {result['backup_file']}")
            else:
                logger.error(f"Scheduled backup failed: {result['error']}")
            
            # Log next run time
            next_run = self.scheduler.get_jobs()[0].next_run_time
            logger.info(f"Next scheduled backup: {next_run}")
            
        except Exception as e:
            logger.error(f"Scheduled backup failed: {str(e)}", exc_info=True)
