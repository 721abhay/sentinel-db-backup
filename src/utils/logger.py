"""
Logger utility for the backup system
"""

import logging
import os
import re
from pathlib import Path
from colorama import init, Fore, Style

# Initialize colorama for Windows support
init(autoreset=True)


class SensitiveDataFilter(logging.Filter):
    """Filter to mask sensitive information like passwords in logs"""
    
    # regex to match password-like patterns
    MASK_PATTERNS = [
        r"(password=)['\"]?([^'\"\s&]+)['\"]?",
        r"(--password=)['\"]?([^'\"\s&]+)['\"]?",
        r"(PGPASSWORD=)['\"]?([^'\"\s&]+)['\"]?",
    ]
    
    def filter(self, record):
        if not isinstance(record.msg, str):
            return True
            
        for pattern in self.MASK_PATTERNS:
            record.msg = re.sub(pattern, r"\1*******", record.msg)
            
        return True


class ColoredFormatter(logging.Formatter):
    """Custom formatter with colors for console output"""
    
    COLORS = {
        'DEBUG': Fore.CYAN,
        'INFO': Fore.GREEN,
        'WARNING': Fore.YELLOW,
        'ERROR': Fore.RED,
        'CRITICAL': Fore.RED + Style.BRIGHT,
    }
    
    def format(self, record):
        orig_levelname = record.levelname
        log_color = self.COLORS.get(orig_levelname, '')
        record.levelname = f"{log_color}{orig_levelname}{Style.RESET_ALL}"
        res = super().format(record)
        # Restore levelname for other handlers
        record.levelname = orig_levelname
        return res


def setup_logger(name='dbbackup', log_file=None, level=None):
    """Setup logger with console and file handlers and sensitive data filtering"""
    if level is None:
        level = os.getenv('LOG_LEVEL', 'INFO')
    
    if log_file is None:
        log_file = os.getenv('LOG_FILE', './logs/backup.log')
    
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, level.upper()))
    
    # Secure existing handlers
    logger.handlers = []
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(ColoredFormatter('%(levelname)s - %(message)s'))
    console_handler.addFilter(SensitiveDataFilter())
    logger.addHandler(console_handler)
    
    # File handler
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        ))
        file_handler.addFilter(SensitiveDataFilter())
        logger.addHandler(file_handler)
    
    return logger


def log_backup_operation(logger, operation, db_config, result):
    """Log backup operation details with sanitization"""
    # Sanitize db_config for logging
    safe_db_config = db_config.copy()
    if 'password' in safe_db_config:
        safe_db_config['password'] = '*******'
        
    log_entry = f"""
{'='*60}
Operation: {operation.upper()}
Database: {safe_db_config['type']} - {safe_db_config['database']}
Host: {safe_db_config['host']}:{safe_db_config.get('port', 'N/A')}
Status: {'SUCCESS' if result.get('success') else 'FAILED'}
Duration: {result.get('duration', 0):.2f} seconds
"""
    
    if result.get('backup_file'):
        log_entry += f"Backup File: {result['backup_file']}\n"
    
    if result.get('size_mb'):
        log_entry += f"Size: {result['size_mb']:.2f} MB\n"
    
    if result.get('error'):
        log_entry += f"Error: {result['error']}\n"
    
    log_entry += '='*60
    
    if result.get('success'):
        logger.info(log_entry)
    else:
        logger.error(log_entry)


def get_logger(name='dbbackup'):
    return logging.getLogger(name)
