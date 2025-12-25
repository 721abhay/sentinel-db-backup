"""
Quick test script for the database backup utility
"""

import os
import sys
import sqlite3
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from utils.logger import setup_logger
from utils.connection_tester import ConnectionTester
from core.backup_manager import BackupManager
from core.restore_manager import RestoreManager

logger = setup_logger()


def create_test_sqlite_db():
    """Create a test SQLite database"""
    test_db = './test_data/test.db'
    Path('./test_data').mkdir(exist_ok=True)
    
    # Remove if exists
    if Path(test_db).exists():
        Path(test_db).unlink()
    
    # Create database with sample data
    conn = sqlite3.connect(test_db)
    cursor = conn.cursor()
    
    # Create table
    cursor.execute('''
        CREATE TABLE users (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Insert sample data
    users = [
        ('John Doe', 'john@example.com'),
        ('Jane Smith', 'jane@example.com'),
        ('Bob Johnson', 'bob@example.com'),
    ]
    
    cursor.executemany('INSERT INTO users (name, email) VALUES (?, ?)', users)
    
    conn.commit()
    conn.close()
    
    logger.info(f"Created test database: {test_db}")
    return test_db


def test_sqlite_backup_restore():
    """Test SQLite backup and restore"""
    print("\n" + "="*60)
    print("Testing SQLite Backup and Restore")
    print("="*60 + "\n")
    
    # Create test database
    test_db = create_test_sqlite_db()
    
    # Database configuration
    db_config = {
        'type': 'sqlite',
        'database': test_db,
        'host': 'localhost',
        'port': 0,
        'user': '',
        'password': ''
    }
    
    # Test connection
    print("1. Testing connection...")
    tester = ConnectionTester(db_config)
    result = tester.test()
    
    if result['success']:
        print(f"   ✅ Connection successful!")
        print(f"   Database: {result['database']}")
        print(f"   Version: {result['version']}")
        print(f"   Size: {result['size']}")
    else:
        print(f"   ❌ Connection failed: {result['error']}")
        return False
    
    # Storage configuration
    storage_config = {
        'type': 'local',
        'local_path': './test_backups'
    }
    
    # Backup configuration
    backup_config = {
        'type': 'full',
        'compress': True,
        'tables': None
    }
    
    # Create backup
    print("\n2. Creating backup...")
    manager = BackupManager(db_config, storage_config, backup_config)
    backup_result = manager.execute_backup()
    
    if backup_result['success']:
        print(f"   ✅ Backup successful!")
        print(f"   Backup file: {backup_result['backup_file']}")
        print(f"   Size: {backup_result['size_mb']:.2f} MB")
        print(f"   Duration: {backup_result['duration']:.2f} seconds")
    else:
        print(f"   ❌ Backup failed: {backup_result['error']}")
        return False
    
    # Restore to new database
    print("\n3. Restoring to new database...")
    restored_db = './test_data/test_restored.db'
    
    # Remove if exists
    if Path(restored_db).exists():
        Path(restored_db).unlink()
    
    restore_db_config = {
        'type': 'sqlite',
        'database': restored_db,
        'host': 'localhost',
        'port': 0,
        'user': '',
        'password': ''
    }
    
    restore_config = {
        'backup_file': backup_result['backup_file'],
        'tables': None,
        'drop_existing': False
    }
    
    restore_manager = RestoreManager(restore_db_config, restore_config)
    restore_result = restore_manager.execute_restore()
    
    if restore_result['success']:
        print(f"   ✅ Restore successful!")
        print(f"   Duration: {restore_result['duration']:.2f} seconds")
    else:
        print(f"   ❌ Restore failed: {restore_result['error']}")
        return False
    
    # Verify restored data
    print("\n4. Verifying restored data...")
    conn = sqlite3.connect(restored_db)
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM users")
    count = cursor.fetchone()[0]
    conn.close()
    
    if count == 3:
        print(f"   ✅ Data verified! Found {count} users in restored database")
    else:
        print(f"   ❌ Data verification failed! Expected 3 users, found {count}")
        return False
    
    print("\n" + "="*60)
    print("✅ All tests passed!")
    print("="*60 + "\n")
    
    return True


def test_connection_to_mysql():
    """Test MySQL connection (if available)"""
    print("\n" + "="*60)
    print("Testing MySQL Connection (Optional)")
    print("="*60 + "\n")
    
    db_config = {
        'type': 'mysql',
        'host': os.getenv('DB_HOST', 'localhost'),
        'port': int(os.getenv('DB_PORT', 3306)),
        'user': os.getenv('DB_USER', 'root'),
        'password': os.getenv('DB_PASSWORD', ''),
        'database': os.getenv('DB_NAME', 'mysql')
    }
    
    tester = ConnectionTester(db_config)
    result = tester.test()
    
    if result['success']:
        print(f"✅ MySQL connection successful!")
        print(f"   Database: {result['database']}")
        print(f"   Version: {result['version']}")
        print(f"   Size: {result.get('size', 'N/A')}")
    else:
        print(f"⚠️  MySQL connection failed: {result['error']}")
        print("   (This is optional - MySQL may not be installed)")
    
    print()


if __name__ == '__main__':
    print("\n" + "="*60)
    print("Database Backup Utility - Test Suite")
    print("="*60)
    
    # Run SQLite test (always available)
    success = test_sqlite_backup_restore()
    
    # Try MySQL connection test (optional)
    test_connection_to_mysql()
    
    if success:
        print("\n✅ Test suite completed successfully!")
        print("\nYou can now use the backup utility with:")
        print("  python dbbackup.py --help")
    else:
        print("\n❌ Some tests failed. Please check the logs.")
        sys.exit(1)
