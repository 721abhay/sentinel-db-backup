# Getting Started with Database Backup Utility

Welcome! This guide will help you get up and running with the Database Backup Utility in just a few minutes.

## 📋 Prerequisites

Before you begin, ensure you have:

- ✅ **Python 3.8 or higher** installed
- ✅ **pip** package manager
- ✅ A database you want to backup (MySQL, PostgreSQL, MongoDB, SQLite, or SQL Server)
- ✅ (Optional) Cloud storage account (AWS, GCP, or Azure)

## 🚀 Installation

### Step 1: Quick Setup

**On Windows:**
```bash
quick_start.bat
```

**On Linux/macOS:**
```bash
chmod +x quick_start.sh
./quick_start.sh
```

This will:
- Create a virtual environment
- Install all dependencies
- Create necessary directories

### Step 2: Manual Installation (Alternative)

If you prefer manual installation:

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Create directories
mkdir logs backups test_data test_backups
```

## ⚙️ Configuration

### Option 1: Environment Variables (Recommended)

1. Copy the example file:
```bash
cp .env.example .env
```

2. Edit `.env` with your credentials:
```env
# Database
DB_HOST=localhost
DB_PORT=3306
DB_USER=your_username
DB_PASSWORD=your_password
DB_NAME=your_database

# AWS S3 (if using)
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key
S3_BUCKET=your-bucket-name

# Slack (if using)
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/WEBHOOK
```

### Option 2: Command Line Arguments

You can also pass credentials directly:
```bash
python dbbackup.py backup --db-type mysql --host localhost --user root --password mypass --database mydb
```

## 🧪 Test Your Installation

Run the test suite to verify everything works:

```bash
python test_backup.py
```

You should see:
```
✅ All tests passed!
```

## 📚 Your First Backup

### Example 1: SQLite (Easiest - No Setup Required)

```bash
# Create a test SQLite database
python test_backup.py

# Backup it
python dbbackup.py backup \
  --db-type sqlite \
  --database ./test_data/test.db \
  --output ./backups \
  --compress
```

### Example 2: MySQL

```bash
# Test connection first
python dbbackup.py test-connection \
  --db-type mysql \
  --host localhost \
  --user root \
  --password mypass \
  --database mydb

# Create backup
python dbbackup.py backup \
  --db-type mysql \
  --host localhost \
  --user root \
  --password mypass \
  --database mydb \
  --output ./backups \
  --compress
```

### Example 3: PostgreSQL

```bash
python dbbackup.py backup \
  --db-type postgres \
  --host localhost \
  --port 5432 \
  --user postgres \
  --password mypass \
  --database mydb \
  --output ./backups \
  --compress
```

### Example 4: MongoDB

```bash
python dbbackup.py backup \
  --db-type mongodb \
  --host localhost \
  --port 27017 \
  --database mydb \
  --output ./backups \
  --compress
```

## ☁️ Backup to Cloud Storage

### AWS S3

1. Set up AWS credentials in `.env`:
```env
AWS_ACCESS_KEY_ID=your_key
AWS_SECRET_ACCESS_KEY=your_secret
S3_BUCKET=my-backups
```

2. Run backup:
```bash
python dbbackup.py backup \
  --db-type mysql \
  --host localhost \
  --user root \
  --password mypass \
  --database mydb \
  --storage s3 \
  --s3-bucket my-backups \
  --compress
```

### Google Cloud Storage

1. Download service account key from GCP
2. Set environment variable:
```bash
export GOOGLE_APPLICATION_CREDENTIALS=/path/to/credentials.json
```

3. Run backup:
```bash
python dbbackup.py backup \
  --db-type postgres \
  --host localhost \
  --user postgres \
  --password mypass \
  --database mydb \
  --storage gcs \
  --gcs-bucket my-gcs-backups \
  --compress
```

### Azure Blob Storage

1. Set connection string in `.env`:
```env
AZURE_STORAGE_CONNECTION_STRING=DefaultEndpointsProtocol=https;...
```

2. Run backup:
```bash
python dbbackup.py backup \
  --db-type mysql \
  --host localhost \
  --user root \
  --password mypass \
  --database mydb \
  --storage azure \
  --azure-container backups \
  --compress
```

## 📅 Schedule Automatic Backups

### Daily Backup at 2 AM

```bash
python dbbackup.py schedule \
  --cron "0 2 * * *" \
  --db-type mysql \
  --host localhost \
  --user root \
  --password mypass \
  --database mydb \
  --output ./backups \
  --compress
```

The scheduler will run in the foreground. Press `Ctrl+C` to stop.

### Run as Background Service

**Windows (using Task Scheduler):**
1. Open Task Scheduler
2. Create new task
3. Set trigger (e.g., daily at 2 AM)
4. Set action: `python C:\path\to\dbbackup.py backup ...`

**Linux (using systemd):**
Create `/etc/systemd/system/db-backup.service`:
```ini
[Unit]
Description=Database Backup Service

[Service]
Type=simple
ExecStart=/path/to/venv/bin/python /path/to/dbbackup.py schedule --cron "0 2 * * *" ...
Restart=always

[Install]
WantedBy=multi-user.target
```

Then:
```bash
sudo systemctl enable db-backup
sudo systemctl start db-backup
```

## 🔄 Restore a Backup

### List Available Backups

```bash
python dbbackup.py list-backups \
  --storage local \
  --output ./backups
```

### Restore Full Database

```bash
python dbbackup.py restore \
  --db-type mysql \
  --host localhost \
  --user root \
  --password mypass \
  --database restored_db \
  --backup-file ./backups/mydb_20231225_020000.sql.gz
```

### Restore Specific Tables

```bash
python dbbackup.py restore \
  --db-type mysql \
  --host localhost \
  --user root \
  --password mypass \
  --database mydb \
  --backup-file ./backups/mydb_20231225_020000.sql.gz \
  --tables users,orders \
  --drop-existing
```

## 🔔 Enable Slack Notifications

1. Create a Slack webhook:
   - Go to https://api.slack.com/apps
   - Create new app
   - Enable Incoming Webhooks
   - Copy webhook URL

2. Add to `.env`:
```env
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/WEBHOOK/URL
```

3. Use in backup:
```bash
python dbbackup.py backup \
  --db-type mysql \
  --host localhost \
  --user root \
  --password mypass \
  --database mydb \
  --output ./backups \
  --slack-webhook $SLACK_WEBHOOK_URL
```

## 📊 View Logs

Logs are stored in `./logs/backup.log`

```bash
# View recent logs
tail -f ./logs/backup.log

# Windows
type .\logs\backup.log
```

## 🆘 Troubleshooting

### "Command not found: mysqldump"

**Solution**: Install MySQL client tools or the utility will use Python fallback automatically.

### "Connection refused"

**Solution**: 
1. Check database is running
2. Verify host and port
3. Check firewall rules
4. Test connection: `python dbbackup.py test-connection ...`

### "Permission denied"

**Solution**: Grant backup user appropriate permissions:

```sql
-- MySQL
GRANT SELECT, LOCK TABLES, SHOW VIEW ON mydb.* TO 'backup_user'@'localhost';

-- PostgreSQL
GRANT CONNECT ON DATABASE mydb TO backup_user;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO backup_user;
```

### "Out of disk space"

**Solution**:
1. Use cloud storage instead of local
2. Enable compression (--compress)
3. Clean up old backups
4. Use selective table backup

## 📖 Next Steps

Now that you're set up, explore more features:

1. **Read the Usage Guide**: `USAGE_GUIDE.md` - Comprehensive examples
2. **Check Technical Docs**: `TECHNICAL_DOCS.md` - Architecture details
3. **Review Best Practices**: Security, performance, retention policies
4. **Set up monitoring**: Enable Slack notifications
5. **Test restores**: Regularly verify your backups work

## 🎯 Common Workflows

### Development Workflow
```bash
# Daily local backup
python dbbackup.py backup --db-type mysql --database dev_db --output ./backups
```

### Production Workflow
```bash
# Scheduled backup to S3 with notifications
python dbbackup.py schedule \
  --cron "0 2 * * *" \
  --db-type postgres \
  --database prod_db \
  --storage s3 \
  --s3-bucket prod-backups \
  --slack-webhook $SLACK_WEBHOOK_URL
```

### Migration Workflow
```bash
# 1. Backup from old server
python dbbackup.py backup --db-type mysql --host old-server --database mydb --output ./migration

# 2. Restore to new server
python dbbackup.py restore --db-type mysql --host new-server --database mydb --backup-file ./migration/mydb_*.sql.gz
```

## 💡 Tips

1. **Always test connections first** using `test-connection` command
2. **Use compression** to save storage space
3. **Enable notifications** for production backups
4. **Test restores regularly** to ensure backups are valid
5. **Use environment variables** to avoid exposing credentials
6. **Schedule during off-peak hours** to minimize impact
7. **Keep multiple backup generations** for safety
8. **Use cloud storage** for offsite backups

## 🎓 Learning Resources

- **README.md** - Quick overview and features
- **USAGE_GUIDE.md** - Detailed usage examples
- **TECHNICAL_DOCS.md** - Architecture and design
- **PROJECT_SUMMARY.md** - Complete project overview

## 🤝 Getting Help

If you encounter issues:

1. Check the logs: `./logs/backup.log`
2. Review troubleshooting section above
3. Read the documentation
4. Open a GitHub issue
5. Contact maintainers

## ✅ Checklist

Before going to production:

- [ ] Tested backup on development database
- [ ] Tested restore operation
- [ ] Configured cloud storage
- [ ] Set up scheduled backups
- [ ] Enabled notifications
- [ ] Reviewed logs
- [ ] Documented backup procedures
- [ ] Tested disaster recovery plan
- [ ] Set up monitoring
- [ ] Configured retention policy

---

**Congratulations!** 🎉 You're now ready to use the Database Backup Utility!

For detailed information, see:
- `USAGE_GUIDE.md` - Comprehensive usage guide
- `TECHNICAL_DOCS.md` - Technical documentation
- `PROJECT_SUMMARY.md` - Project overview

Happy backing up! 🚀
