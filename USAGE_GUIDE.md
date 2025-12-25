# Database Backup Utility - Usage Guide

## Table of Contents
1. [Installation](#installation)
2. [Quick Start](#quick-start)
3. [Database-Specific Examples](#database-specific-examples)
4. [Cloud Storage Setup](#cloud-storage-setup)
5. [Backup Security (Encryption)](#backup-security-encryption)
6. [Retention Policies](#retention-policies)
7. [Scheduling Backups](#scheduling-backups)
8. [Restore Operations](#restore-operations)
9. [Best Practices](#best-practices)
10. [Troubleshooting](#troubleshooting)

## Installation

### 1. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 2. Install Database Client Tools (Optional but Recommended)

For full performance, it's recommended to have native client tools (`mysqldump`, `pg_dump`, `mongodump`) installed and in your system PATH.

## Quick Start

### Test Database Connection

```bash
python dbbackup.py test-connection --db-type sqlite --database ./data/mydb.db
```

### Create Your First Backup

```bash
python dbbackup.py backup --db-type sqlite --database ./data/mydb.db --output ./backups --compress
```

## Database-Specific Examples

### MySQL
```bash
python dbbackup.py backup --db-type mysql --host localhost --user root --password pass --database mydb
```

### PostgreSQL
```bash
python dbbackup.py backup --db-type postgres --host localhost --user postgres --password pass --database mydb
```

### MongoDB
```bash
python dbbackup.py backup --db-type mongodb --host localhost --database mydb
```

## Cloud Storage Setup

### AWS S3
```bash
python dbbackup.py backup --db-type mysql --database mydb --storage s3 --s3-bucket my-bucket
```

### Google Cloud Storage
```bash
python dbbackup.py backup --db-type postgres --database mydb --storage gcs --gcs-bucket my-bucket
```

### Azure Blob Storage
```bash
python dbbackup.py backup --db-type mysql --database mydb --storage azure --azure-container my-container
```

## Backup Security (Encryption)

You can encrypt your backups using AES-256 encryption. This ensures that even if your backup files are stolen from cloud storage, they cannot be read without the key.

### 1. Generate an Encryption Key

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```
Save this key securely! If you lose it, you cannot restore your backups.

### 2. Run an Encrypted Backup

```bash
python dbbackup.py backup \
  --db-type mysql \
  --database mydb \
  --encryption-key YOUR_GENERATED_KEY \
  --compress
```

### 3. Restore an Encrypted Backup

```bash
python dbbackup.py restore \
  --db-type mysql \
  --database restored_db \
  --backup-file mydb_20231225.sql.gz.enc \
  --encryption-key YOUR_GENERATED_KEY
```

## Retention Policies

To save storage space and costs, you can automatically delete old backups.

### 1. Simple Retention (CLI)

Keep backups for only 30 days:
```bash
python dbbackup.py backup \
  --db-type postgres \
  --database mydb \
  --retention-days 30
```

### 2. Scheduled Retention

```bash
python dbbackup.py schedule \
  --cron "0 2 * * *" \
  --db-type mysql \
  --database mydb \
  --retention-days 90
```
This will keep the last 3 months of backups.

## Scheduling Backups

Automatic backups use cron expressions:

```bash
# Daily at 2 AM
python dbbackup.py schedule --cron "0 2 * * *" --db-type mysql --database mydb
```

## Restore Operations

### List Available Backups
```bash
python dbbackup.py list-backups --storage local --output ./backups
```

### Restore Full Database
```bash
python dbbackup.py restore --db-type mysql --database mydb_restored --backup-file mydb_2023.sql.gz
```

## Best Practices

1. **3-2-1 Rule**: 3 copies of data, 2 different media, 1 offsite.
2. **Test Regularly**: A backup is only as good as your last successful restore.
3. **Use Encryption**: Always encrypt production backups stored in the cloud.
4. **Monitor**: Enable Slack notifications to catch failures early.

## Troubleshooting

- **Check Logs**: Detailed errors are in `./logs/backup.log`.
- **Connection Errors**: Use `test-connection` to verify credentials.
- **Permission Denied**: Ensure the system user has write access to the output directory and read access to the database.
