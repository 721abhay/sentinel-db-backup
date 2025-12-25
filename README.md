# Database Backup Utility (DBBackup Pro)

A comprehensive CLI utility for backing up multiple database management systems with cloud storage support, compression, scheduling, and restore capabilities.

## Features

✅ **Multi-Database Support**
- MySQL
- PostgreSQL
- MongoDB
- SQLite
- SQL Server (via pymssql)

✅ **Backup Types**
- Full backups
- Incremental backups (where supported)
- Differential backups (where supported)

✅ **Storage Options**
- Local filesystem
- AWS S3
- Google Cloud Storage
- Azure Blob Storage

✅ **Advanced Features**
- Automatic compression (gzip)
- Backup scheduling with cron-like syntax
- Comprehensive logging
- Slack notifications
- Connection testing
- Restore operations
- Selective table/collection restore

## Installation

### Prerequisites
- Python 3.8 or higher
- pip package manager

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Optional: Install Database-Specific Drivers

```bash
# MySQL
pip install pymysql

# PostgreSQL
pip install psycopg2-binary

# MongoDB
pip install pymongo

# SQL Server
pip install pymssql
```

## Quick Start

### 1. Test Database Connection

```bash
python dbbackup.py test-connection --db-type mysql --host localhost --port 3306 --user root --password yourpass --database mydb
```

### 2. Create a Full Backup (Local)

```bash
python dbbackup.py backup --db-type mysql --host localhost --user root --password yourpass --database mydb --output ./backups
```

### 3. Create a Compressed Backup to AWS S3

```bash
python dbbackup.py backup \
  --db-type postgres \
  --host localhost \
  --user postgres \
  --password yourpass \
  --database mydb \
  --storage s3 \
  --s3-bucket my-backup-bucket \
  --s3-region us-east-1 \
  --compress
```

### 4. Schedule Daily Backups

```bash
python dbbackup.py schedule \
  --db-type mysql \
  --host localhost \
  --user root \
  --password yourpass \
  --database mydb \
  --output ./backups \
  --cron "0 2 * * *" \
  --compress
```

### 5. Restore from Backup

```bash
python dbbackup.py restore \
  --db-type mysql \
  --host localhost \
  --user root \
  --password yourpass \
  --database mydb_restored \
  --backup-file ./backups/mydb_20231225_020000.sql.gz
```

## Configuration

### Environment Variables

Create a `.env` file for sensitive credentials:

```env
# Database Credentials
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=yourpassword
DB_NAME=mydatabase

# AWS S3
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key
AWS_REGION=us-east-1
S3_BUCKET=my-backup-bucket

# Google Cloud Storage
GOOGLE_APPLICATION_CREDENTIALS=/path/to/credentials.json
GCS_BUCKET=my-gcs-bucket

# Azure Blob Storage
AZURE_STORAGE_CONNECTION_STRING=your_connection_string
AZURE_CONTAINER=my-container

# Slack Notifications
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/WEBHOOK/URL
```

### Configuration File

Alternatively, use a `config.yaml` file:

```yaml
database:
  type: mysql
  host: localhost
  port: 3306
  user: root
  password: yourpassword
  database: mydb

backup:
  type: full
  compress: true
  storage: s3
  
storage:
  s3:
    bucket: my-backup-bucket
    region: us-east-1
  local:
    path: ./backups

notifications:
  slack:
    enabled: true
    webhook_url: https://hooks.slack.com/services/YOUR/WEBHOOK/URL

logging:
  level: INFO
  file: ./logs/backup.log
```

## CLI Commands

### `backup` - Create a Database Backup

```bash
python dbbackup.py backup [OPTIONS]
```

**Options:**
- `--db-type` - Database type (mysql, postgres, mongodb, sqlite, mssql)
- `--host` - Database host
- `--port` - Database port
- `--user` - Database username
- `--password` - Database password
- `--database` - Database name
- `--backup-type` - Backup type (full, incremental, differential)
- `--compress` - Enable compression
- `--storage` - Storage type (local, s3, gcs, azure)
- `--output` - Local output directory
- `--config` - Path to configuration file

### `restore` - Restore from Backup

```bash
python dbbackup.py restore [OPTIONS]
```

**Options:**
- `--db-type` - Database type
- `--host` - Database host
- `--backup-file` - Path to backup file
- `--tables` - Specific tables to restore (comma-separated)
- `--encryption-key` - Encryption key if the backup file is encrypted

### `schedule` - Schedule Automatic Backups

```bash
python dbbackup.py schedule [OPTIONS]
```

**Options:**
- `--cron` - Cron expression (e.g., "0 2 * * *" for daily at 2 AM)
- All backup options

### `test-connection` - Test Database Connection

```bash
python dbbackup.py test-connection [OPTIONS]
```

### `list-backups` - List Available Backups

```bash
python dbbackup.py list-backups --storage local --output ./backups
```

## Examples

### Example 1: MySQL Full Backup with Slack Notification

```bash
python dbbackup.py backup \
  --db-type mysql \
  --host localhost \
  --user root \
  --password mypass \
  --database production_db \
  --compress \
  --storage s3 \
  --s3-bucket prod-backups \
  --slack-webhook https://hooks.slack.com/services/YOUR/WEBHOOK
```

### Example 2: MongoDB Backup to Google Cloud Storage

```bash
python dbbackup.py backup \
  --db-type mongodb \
  --host localhost \
  --port 27017 \
  --database myapp \
  --storage gcs \
  --gcs-bucket mongodb-backups \
  --compress
```

### Example 3: PostgreSQL Selective Table Restore

```bash
python dbbackup.py restore \
  --db-type postgres \
  --host localhost \
  --user postgres \
  --password mypass \
  --database restored_db \
  --backup-file ./backups/mydb_backup.sql.gz \
  --tables users,orders,products
```

### Example 4: Scheduled Weekly Backups

```bash
python dbbackup.py schedule \
  --db-type mysql \
  --host localhost \
  --user backup_user \
  --password backup_pass \
  --database mydb \
  --storage s3 \
  --s3-bucket weekly-backups \
  --cron "0 3 * * 0" \
  --compress \
  --slack-webhook https://hooks.slack.com/services/YOUR/WEBHOOK
```

## Logging

All backup operations are logged to:
- Console (INFO level)
- Log file: `./logs/backup.log` (DEBUG level)

Log entries include:
- Timestamp
- Operation type
- Database details
- Duration
- Status (success/failure)
- Error messages (if any)

## Security Best Practices

1. **Never commit credentials** - Use environment variables or config files (add to `.gitignore`)
2. **Use read-only database users** for backups when possible
3. **Encrypt backup files** before uploading to cloud storage
4. **Rotate backup files** regularly to manage storage costs
5. **Test restore operations** periodically to ensure backup integrity

## Troubleshooting

### Connection Errors

```bash
# Test connection first
python dbbackup.py test-connection --db-type mysql --host localhost --user root --password yourpass --database mydb
```

### Permission Errors

Ensure the database user has appropriate permissions:

```sql
-- MySQL
GRANT SELECT, LOCK TABLES, SHOW VIEW ON database_name.* TO 'backup_user'@'localhost';

-- PostgreSQL
GRANT CONNECT ON DATABASE database_name TO backup_user;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO backup_user;
```

### Large Database Performance

For large databases:
- Use incremental backups
- Schedule during off-peak hours
- Consider parallel backup options
- Monitor disk space

## License

MIT License - See LICENSE file for details

## Contributing

Contributions are welcome! Please submit pull requests or open issues for bugs and feature requests.

## Support

For issues and questions, please open a GitHub issue or contact the maintainers.
