# Database Backup Utility - Technical Documentation

## Architecture Overview

The Database Backup Utility is built using a modular, extensible architecture that follows SOLID principles and design patterns.

### System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     CLI Interface (Click)                    │
│                      dbbackup.py                             │
└───────────────────────┬─────────────────────────────────────┘
                        │
        ┌───────────────┼───────────────┐
        │               │               │
        ▼               ▼               ▼
┌──────────────┐ ┌──────────────┐ ┌──────────────┐
│   Backup     │ │   Restore    │ │  Scheduler   │
│   Manager    │ │   Manager    │ │              │
└──────┬───────┘ └──────┬───────┘ └──────┬───────┘
       │                │                │
       │                │                │
       ▼                ▼                ▼
┌─────────────────────────────────────────────────┐
│           Database Factory                       │
├─────────────────────────────────────────────────┤
│  MySQL │ Postgres │ MongoDB │ SQLite │ MSSQL   │
│ Handler│  Handler │ Handler │Handler │ Handler │
└─────────────────────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────────────────┐
│           Storage Factory                        │
├─────────────────────────────────────────────────┤
│  Local │   S3    │   GCS   │  Azure             │
│Storage │ Storage │ Storage │ Storage            │
└─────────────────────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────────────────┐
│        Utilities & Helpers                       │
├─────────────────────────────────────────────────┤
│ Logger │ Notifier │ Connection Tester           │
└─────────────────────────────────────────────────┘
```

## Project Structure

```
backup-project/
├── dbbackup.py              # Main CLI entry point
├── requirements.txt         # Python dependencies
├── .env.example            # Environment variables template
├── config.example.yaml     # Configuration file example
├── README.md               # Project overview
├── USAGE_GUIDE.md          # Comprehensive usage guide
├── TECHNICAL_DOCS.md       # This file
├── LICENSE                 # MIT License
├── test_backup.py          # Test suite
│
├── src/                    # Source code
│   ├── __init__.py
│   │
│   ├── core/               # Core business logic
│   │   ├── __init__.py
│   │   ├── backup_manager.py      # Orchestrates backup operations
│   │   ├── restore_manager.py     # Orchestrates restore operations
│   │   ├── scheduler.py           # Handles backup scheduling
│   │   └── backup_lister.py       # Lists available backups
│   │
│   ├── database/           # Database handlers
│   │   ├── __init__.py
│   │   ├── base_handler.py        # Abstract base class
│   │   ├── database_factory.py    # Factory pattern
│   │   ├── mysql_handler.py       # MySQL implementation
│   │   ├── postgres_handler.py    # PostgreSQL implementation
│   │   ├── mongodb_handler.py     # MongoDB implementation
│   │   ├── sqlite_handler.py      # SQLite implementation
│   │   └── mssql_handler.py       # SQL Server implementation
│   │
│   ├── storage/            # Storage handlers
│   │   ├── __init__.py
│   │   ├── storage_factory.py     # Factory pattern
│   │   ├── local_storage.py       # Local filesystem
│   │   ├── s3_storage.py          # AWS S3
│   │   ├── gcs_storage.py         # Google Cloud Storage
│   │   └── azure_storage.py       # Azure Blob Storage
│   │
│   └── utils/              # Utilities
│       ├── __init__.py
│       ├── logger.py              # Logging configuration
│       ├── notifier.py            # Slack notifications
│       └── connection_tester.py   # Database connection testing
│
├── logs/                   # Log files (auto-created)
├── backups/                # Default backup location (auto-created)
├── test_data/              # Test databases (auto-created)
└── test_backups/           # Test backup files (auto-created)
```

## Design Patterns

### 1. Factory Pattern

Used for creating database and storage handlers based on configuration.

**Database Factory:**
```python
class DatabaseFactory:
    @staticmethod
    def create(db_config):
        db_type = db_config['type'].lower()
        if db_type == 'mysql':
            return MySQLHandler(db_config)
        elif db_type == 'postgres':
            return PostgresHandler(db_config)
        # ... etc
```

**Benefits:**
- Easy to add new database types
- Centralized object creation
- Loose coupling between client and concrete classes

### 2. Strategy Pattern

Each database handler implements the same interface but with different strategies.

```python
class DatabaseHandler(ABC):
    @abstractmethod
    def backup(self, output_file, backup_type='full', tables=None):
        pass
    
    @abstractmethod
    def restore(self, backup_file, tables=None, drop_existing=False):
        pass
```

**Benefits:**
- Interchangeable algorithms
- Easy to test individual strategies
- Open/Closed Principle compliance

### 3. Template Method Pattern

The backup and restore managers define the skeleton of operations.

```python
class BackupManager:
    def execute_backup(self):
        # 1. Create backup file
        # 2. Compress if needed
        # 3. Upload to storage
        # 4. Send notification
        # 5. Log operation
```

## Core Components

### 1. Backup Manager

**Responsibilities:**
- Orchestrate backup operations
- Handle compression
- Upload to storage
- Send notifications
- Log operations

**Key Methods:**
- `execute_backup()`: Main backup workflow
- `_compress_file()`: Compress backup files
- `_send_notification()`: Send Slack notifications

### 2. Restore Manager

**Responsibilities:**
- Orchestrate restore operations
- Handle decompression
- Restore to target database
- Log operations

**Key Methods:**
- `execute_restore()`: Main restore workflow
- `_decompress_file()`: Decompress backup files

### 3. Database Handlers

Each handler implements database-specific backup and restore logic.

**MySQL Handler:**
- Uses `mysqldump` for backup
- Falls back to Python-based backup if mysqldump not available
- Uses `mysql` command for restore

**PostgreSQL Handler:**
- Uses `pg_dump` for backup
- Uses `psql` for restore
- Requires PostgreSQL client tools

**MongoDB Handler:**
- Uses `mongodump` for backup
- Uses `mongorestore` for restore
- Creates tar archives

**SQLite Handler:**
- File-based backup (copy)
- Supports selective table backup
- Pure Python implementation

**SQL Server Handler:**
- Python-based backup using pymssql
- Generates SQL scripts
- Supports table-level backup

### 4. Storage Handlers

**Local Storage:**
- Simple file copy operations
- Directory management
- File listing

**S3 Storage:**
- Uses boto3 SDK
- Server-side encryption
- Multipart upload support

**GCS Storage:**
- Uses google-cloud-storage SDK
- Service account authentication
- Bucket management

**Azure Storage:**
- Uses azure-storage-blob SDK
- Connection string authentication
- Container management

### 5. Scheduler

**Features:**
- Cron-based scheduling
- Background execution
- Automatic retry on failure
- Next run time tracking

**Implementation:**
- Uses APScheduler library
- Background scheduler
- Cron trigger support

## Data Flow

### Backup Flow

```
1. User initiates backup
   ↓
2. CLI parses arguments
   ↓
3. BackupManager created with configs
   ↓
4. DatabaseFactory creates appropriate handler
   ↓
5. Database handler creates backup file
   ↓
6. BackupManager compresses file (if enabled)
   ↓
7. StorageFactory creates appropriate handler
   ↓
8. Storage handler uploads file
   ↓
9. Notification sent (if configured)
   ↓
10. Operation logged
```

### Restore Flow

```
1. User initiates restore
   ↓
2. CLI parses arguments
   ↓
3. RestoreManager created with configs
   ↓
4. Backup file decompressed (if needed)
   ↓
5. DatabaseFactory creates appropriate handler
   ↓
6. Database handler restores data
   ↓
7. Operation logged
```

## Error Handling

### Strategy

1. **Graceful Degradation**: Fall back to Python implementations when CLI tools unavailable
2. **Comprehensive Logging**: All errors logged with stack traces
3. **User-Friendly Messages**: Clear error messages for users
4. **Cleanup**: Temporary files cleaned up even on failure

### Example

```python
try:
    # Try using mysqldump
    subprocess.run(['mysqldump', ...])
except FileNotFoundError:
    # Fall back to Python-based backup
    logger.warning("mysqldump not found, using Python-based backup")
    self._python_backup(output_file, tables)
except Exception as e:
    # Log and re-raise
    logger.error(f"Backup failed: {str(e)}", exc_info=True)
    raise
finally:
    # Clean up temp files
    if temp_file and temp_file.exists():
        temp_file.unlink()
```

## Security Considerations

### 1. Credential Management

- **Environment Variables**: Sensitive data in .env files
- **Never Logged**: Passwords never appear in logs
- **Gitignore**: .env files excluded from version control

### 2. Database Permissions

- **Least Privilege**: Backup users should have minimal permissions
- **Read-Only**: Backup operations only need SELECT permissions
- **No DDL**: Backup users shouldn't modify schema

### 3. Storage Security

- **Encryption**: S3 uses server-side encryption
- **Access Control**: Cloud storage uses IAM/RBAC
- **Secure Transfer**: HTTPS for all cloud operations

### 4. Backup File Security

- **Compression**: Reduces attack surface
- **Encryption**: Can be added as enhancement
- **Access Control**: File permissions on local storage

## Performance Optimization

### 1. Database Backup

- **Streaming**: Large tables streamed to disk
- **Parallel**: Multiple tables can be backed up in parallel (future enhancement)
- **Compression**: Reduces I/O and storage

### 2. Cloud Upload

- **Multipart Upload**: For large files (S3)
- **Streaming Upload**: Reduces memory usage
- **Retry Logic**: Automatic retry on transient failures

### 3. Scheduling

- **Background Execution**: Non-blocking scheduler
- **Resource Management**: Cleanup after each job
- **Timeout Protection**: Prevents hung processes

## Testing

### Unit Tests

Each component should have unit tests:

```python
# Example test structure
def test_mysql_backup():
    handler = MySQLHandler(config)
    result = handler.backup(output_file)
    assert result == True
    assert Path(output_file).exists()
```

### Integration Tests

Test complete workflows:

```python
def test_backup_restore_workflow():
    # Create backup
    backup_result = manager.execute_backup()
    assert backup_result['success']
    
    # Restore backup
    restore_result = restore_manager.execute_restore()
    assert restore_result['success']
    
    # Verify data
    assert verify_data()
```

### Test Coverage

Run the test suite:

```bash
python test_backup.py
```

## Extending the System

### Adding a New Database Type

1. Create handler in `src/database/`:

```python
from database.base_handler import DatabaseHandler

class NewDBHandler(DatabaseHandler):
    def backup(self, output_file, backup_type='full', tables=None):
        # Implement backup logic
        pass
    
    def restore(self, backup_file, tables=None, drop_existing=False):
        # Implement restore logic
        pass
    
    def get_backup_extension(self):
        return '.backup'
```

2. Register in factory:

```python
# database_factory.py
elif db_type == 'newdb':
    return NewDBHandler(db_config)
```

3. Add connection test:

```python
# connection_tester.py
def _test_newdb(self):
    # Implement connection test
    pass
```

### Adding a New Storage Provider

1. Create handler in `src/storage/`:

```python
class NewStorage:
    def __init__(self, config):
        self.config = config
    
    def upload(self, source_file, destination_name):
        # Implement upload logic
        pass
    
    def download(self, source_name, destination_file):
        # Implement download logic
        pass
    
    def list_files(self, limit=None):
        # Implement list logic
        pass
```

2. Register in factory:

```python
# storage_factory.py
elif storage_type == 'newstorage':
    return NewStorage(storage_config)
```

## Monitoring and Logging

### Log Levels

- **DEBUG**: Detailed diagnostic information
- **INFO**: General informational messages
- **WARNING**: Warning messages (non-critical)
- **ERROR**: Error messages (operation failed)
- **CRITICAL**: Critical errors (system failure)

### Log Format

```
2024-12-25 02:00:00 - dbbackup - INFO - backup_manager.py:45 - Starting full backup for mysql database: production_db
```

### Log Locations

- **Console**: INFO and above
- **File**: DEBUG and above (./logs/backup.log)

### Metrics to Monitor

- Backup duration
- Backup file size
- Success/failure rate
- Storage usage
- Database size trends

## Future Enhancements

### Planned Features

1. **Incremental Backups**: Track changes and backup only modified data
2. **Parallel Backups**: Backup multiple tables simultaneously
3. **Encryption**: Encrypt backup files before storage
4. **Retention Policies**: Automatic cleanup of old backups
5. **Web Dashboard**: Web UI for monitoring and management
6. **Email Notifications**: Alternative to Slack
7. **Backup Verification**: Automatic restore testing
8. **Metrics Dashboard**: Grafana/Prometheus integration
9. **Multi-Database**: Backup multiple databases in one command
10. **Differential Backups**: Backup changes since last full backup

### Performance Improvements

1. **Streaming Compression**: Compress while backing up
2. **Parallel Upload**: Upload chunks in parallel
3. **Delta Encoding**: Store only differences
4. **Deduplication**: Remove duplicate data

## Troubleshooting Guide

### Common Issues

1. **Connection Timeout**
   - Increase timeout in handler
   - Check network connectivity
   - Verify firewall rules

2. **Permission Denied**
   - Grant appropriate database permissions
   - Check file system permissions
   - Verify cloud storage IAM roles

3. **Out of Disk Space**
   - Clean up old backups
   - Use compression
   - Use cloud storage

4. **Command Not Found**
   - Install database client tools
   - Use Python fallback
   - Check PATH environment variable

## Contributing

### Code Style

- Follow PEP 8
- Use type hints
- Write docstrings
- Add unit tests

### Pull Request Process

1. Fork the repository
2. Create feature branch
3. Make changes
4. Add tests
5. Update documentation
6. Submit pull request

## License

MIT License - See LICENSE file for details.

## Support

For issues and questions:
- Check logs in `./logs/backup.log`
- Review documentation
- Open GitHub issue
- Contact maintainers

---

**Last Updated**: December 2024
**Version**: 1.0.0
