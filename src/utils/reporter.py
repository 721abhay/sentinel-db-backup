"""
Reporter Utility - Generates backup health reports from logs
"""

import os
import re
from datetime import datetime, timedelta
from pathlib import Path

class BackupReporter:
    """Generates human-readable reports from backup logs"""
    
    def __init__(self, log_file=None):
        self.log_file = log_file or os.getenv('LOG_FILE', './logs/backup.log')
        
    def generate_summary(self, days=7):
        """Parse log file and generate a summary of the last X days"""
        if not Path(self.log_file).exists():
            return {"error": "Log file not found"}
            
        since_date = datetime.now() - timedelta(days=days)
        
        stats = {
            "total": 0,
            "success": 0,
            "failed": 0,
            "last_backup": None,
            "backups": []
        }
        
        # Regex to parse the operation log block I defined in logger.py
        # Matches the start of an operation block
        block_start = re.compile(r"={60}")
        
        current_block = []
        in_block = False
        
        try:
            with open(self.log_file, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                
            for line in lines:
                if block_start.match(line):
                    if in_block:
                        # Process finished block
                        self._process_block("".join(current_block), stats, since_date)
                        current_block = []
                        in_block = False
                    else:
                        in_block = True
                        current_block = [line]
                elif in_block:
                    current_block.append(line)
            
            # Process last block if still in one
            if in_block and current_block:
                self._process_block("".join(current_block), stats, since_date)
                
        except Exception as e:
            return {"error": f"Failed to parse logs: {str(e)}"}
            
        return stats

    def _process_block(self, block_text, stats, since_date):
        """Extract data from a log block"""
        # Look for Operation, Status and Date
        # Note: logger.py logs 'Operation' and 'Status' but 'Date' is in the log line prefix
        # We need to extract the date from the first line of the block usually
        
        # In logger.py, the timestamp is added by the FileHandler: 2023-12-25 10:00:00 - ...
        # But my log_backup_operation log_entry DOES NOT include the timestamp inside the block
        # It relies on the FileHandler's format.
        
        # Let's try to extract timestamp from the lines
        ts_match = re.search(r"(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})", block_text)
        if not ts_match:
            return
            
        ts = datetime.strptime(ts_match.group(1), '%Y-%m-%d %H:%M:%S')
        if ts < since_date:
            return
            
        status = "SUCCESS" if "Status: SUCCESS" in block_text else "FAILED"
        op_match = re.search(r"Operation: (\w+)", block_text)
        db_match = re.search(r"Database: ([^\n]+)", block_text)
        size_match = re.search(r"Size: ([\d.]+) MB", block_text)
        
        backup_info = {
            "timestamp": ts_match.group(1),
            "operation": op_match.group(1) if op_match else "Unknown",
            "database": db_match.group(1) if db_match else "Unknown",
            "status": status,
            "size_mb": float(size_match.group(1)) if size_match else 0
        }
        
        stats["total"] += 1
        if status == "SUCCESS":
            stats["success"] += 1
        else:
            stats["failed"] += 1
            
        stats["backups"].append(backup_info)
        
        # Update last backup
        if not stats["last_backup"] or ts > datetime.strptime(stats["last_backup"]["timestamp"], '%Y-%m-%d %H:%M:%S'):
            stats["last_backup"] = backup_info
