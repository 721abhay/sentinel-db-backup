"""
Database Backup Utility - Main CLI Entry Point
"""

import click
import os
import sys
import time
from dotenv import load_dotenv
from pathlib import Path

# Load environment variables
load_dotenv()

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from core.backup_manager import BackupManager
from core.restore_manager import RestoreManager
from core.scheduler import BackupScheduler
from utils.logger import setup_logger
from utils.connection_tester import ConnectionTester

# Setup logger
logger = setup_logger()


@click.group()
@click.version_option(version='1.0.0')
def cli():
    """
    DBBackup Pro - Advanced Database Backup Utility
    
    Supports MySQL, PostgreSQL, MongoDB, SQLite, and SQL Server
    with cloud storage, compression, and scheduling capabilities.
    """
    pass


def get_default_port(db_type):
    """Get default port for database type"""
    ports = {
        'mysql': 3306,
        'postgres': 5432,
        'mongodb': 27017,
        'sqlite': 0,
        'mssql': 1433,
    }
    return ports.get(db_type, 0)


def load_config_file(config_path):
    """Helper to load YAML config file"""
    if not config_path or not os.path.exists(config_path):
        return {}
    
    import yaml
    try:
        with open(config_path, 'r') as f:
            return yaml.safe_load(f) or {}
    except Exception as e:
        logger.warning(f"Could not load config file: {str(e)}")
        return {}


def get_val(arg_val, config_data, config_path, default=None):
    """Helper to prioritize: CLI arg > Config File > Environment Variable > Default"""
    # 1. CLI Argument
    if arg_val is not None:
        return arg_val
    
    # 2. Config File
    curr = config_data
    found = True
    for key in config_path:
        if isinstance(curr, dict) and key in curr:
            curr = curr[key]
        else:
            found = False
            break
    if found:
        return curr
        
    # 3. Environment Variable (handled in the command logic using defaults or env lookups)
    return default


@cli.command()
@click.option('--db-type', type=click.Choice(['mysql', 'postgres', 'mongodb', 'sqlite', 'mssql']),
              help='Type of database')
@click.option('--host', help='Database host')
@click.option('--port', type=int, help='Database port')
@click.option('--user', help='Database username')
@click.option('--password', help='Database password')
@click.option('--database', help='Database name')
@click.option('--backup-type', type=click.Choice(['full', 'incremental', 'differential']), default='full',
              help='Type of backup')
@click.option('--compress/--no-compress', default=True, help='Compress backup files')
@click.option('--storage', type=click.Choice(['local', 's3', 'gcs', 'azure']), default='local',
              help='Storage destination')
@click.option('--output', default='./backups', help='Local output directory')
@click.option('--s3-bucket', help='AWS S3 bucket name')
@click.option('--s3-region', default='us-east-1', help='AWS S3 region')
@click.option('--gcs-bucket', help='Google Cloud Storage bucket name')
@click.option('--azure-container', help='Azure Blob Storage container name')
@click.option('--slack-webhook', help='Slack webhook URL for notifications')
@click.option('--discord-webhook', help='Discord webhook URL for notifications')
@click.option('--config', type=click.Path(exists=True), help='Path to configuration file')
@click.option('--tables', help='Specific tables to backup (comma-separated)')
@click.option('--encryption-key', help='Key for backup encryption (overrides env)')
@click.option('--retention-days', type=int, help='Delete backups older than X days')
def backup(db_type, host, port, user, password, database, backup_type, compress, storage,
           output, s3_bucket, s3_region, gcs_bucket, azure_container, slack_webhook, discord_webhook, config, tables,
           encryption_key, retention_days):
    """Create a database backup"""
    try:
        config_data = load_config_file(config)
        
        loaded_db_type = get_val(db_type, config_data, ['database', 'type'])
        if not loaded_db_type:
            # Fallback to env
            loaded_db_type = os.getenv('DB_TYPE')
            if not loaded_db_type:
                raise click.UsageError("Database type is required (via --db-type, config file, or DB_TYPE env)")

        db_config = {
            'type': loaded_db_type,
            'host': get_val(host, config_data, ['database', 'host'], os.getenv('DB_HOST', 'localhost')),
            'port': get_val(port, config_data, ['database', 'port'], int(os.getenv('DB_PORT', 0)) or get_default_port(loaded_db_type)),
            'user': get_val(user, config_data, ['database', 'user'], os.getenv('DB_USER')),
            'password': get_val(password, config_data, ['database', 'password'], os.getenv('DB_PASSWORD')),
            'database': get_val(database, config_data, ['database', 'database'], os.getenv('DB_NAME')),
        }
        
        if not db_config['database']:
            raise click.UsageError("Database name is required (via --database, config file, or DB_NAME env)")

        storage_config = {
            'type': get_val(storage, config_data, ['storage', 'type'], 'local'),
            'local_path': get_val(output, config_data, ['storage', 'local', 'path'], './backups'),
            's3_bucket': get_val(s3_bucket, config_data, ['storage', 's3', 'bucket'], os.getenv('S3_BUCKET')),
            's3_region': get_val(s3_region, config_data, ['storage', 's3', 'region'], os.getenv('AWS_REGION', 'us-east-1')),
            'gcs_bucket': get_val(gcs_bucket, config_data, ['storage', 'gcs', 'bucket'], os.getenv('GCS_BUCKET')),
            'azure_container': get_val(azure_container, config_data, ['storage', 'azure', 'container'], os.getenv('AZURE_CONTAINER')),
        }
        
        backup_config = {
            'type': get_val(backup_type, config_data, ['backup', 'type'], 'full'),
            'compress': get_val(compress, config_data, ['backup', 'compress'], True),
            'tables': tables.split(',') if tables else get_val(None, config_data, ['backup', 'tables']),
            'encryption_key': get_val(encryption_key, config_data, ['backup', 'encryption_key']),
            'retention_days': get_val(retention_days, config_data, ['backup', 'retention_days']),
        }
        
        notification_config = {
            'slack_webhook': get_val(slack_webhook, config_data, ['notifications', 'slack', 'webhook_url'], os.getenv('SLACK_WEBHOOK_URL')),
            'discord_webhook': get_val(discord_webhook, config_data, ['notifications', 'discord', 'webhook_url'], os.getenv('DISCORD_WEBHOOK_URL')),
        }
        
        click.echo(click.style(f'🚀 Starting {db_config["type"]} backup...', fg='cyan', bold=True))
        
        manager = BackupManager(db_config, storage_config, backup_config, notification_config)
        result = manager.execute_backup()
        
        if result['success']:
            click.echo(click.style(f'✅ Backup completed successfully!', fg='green', bold=True))
            click.echo(f"📁 Backup: {result.get('backup_file', 'N/A')}")
            click.echo(f"⏱️  Time: {result.get('duration', 0):.2f}s")
            click.echo(f"📦 Size: {result.get('size_mb', 0):.2f} MB")
        else:
            click.echo(click.style(f'❌ Backup failed: {result.get("error")}', fg='red', bold=True))
            sys.exit(1)
            
    except Exception as e:
        logger.error(f"Backup failed: {str(e)}", exc_info=True)
        click.echo(click.style(f'❌ Error: {str(e)}', fg='red', bold=True))
        sys.exit(1)


@cli.command()
@click.option('--db-type', type=click.Choice(['mysql', 'postgres', 'mongodb', 'sqlite', 'mssql']),
              help='Type of database')
@click.option('--host', help='Database host')
@click.option('--port', type=int, help='Database port')
@click.option('--user', help='Database username')
@click.option('--password', help='Database password')
@click.option('--database', help='Target database name')
@click.option('--backup-file', help='Path to backup file (local path or cloud URI)')
@click.option('--storage', type=click.Choice(['local', 's3', 'gcs', 'azure']),
              help='Storage source')
@click.option('--output', help='Local directory or cloud bucket')
@click.option('--encryption-key', help='Key for backup decryption')
@click.option('--tables', help='Specific tables to restore (comma-separated)')
@click.option('--drop-existing/--no-drop-existing', default=False, help='Drop existing tables before restore')
@click.option('--config', type=click.Path(exists=True), help='Path to configuration file')
def restore(db_type, host, port, user, password, database, backup_file, storage, output, encryption_key, tables, drop_existing, config):
    """Restore database from a backup file"""
    try:
        config_data = load_config_file(config)
        
        loaded_db_type = get_val(db_type, config_data, ['database', 'type'])
        if not loaded_db_type:
            loaded_db_type = os.getenv('DB_TYPE')
            if not loaded_db_type:
                raise click.UsageError("Database type is required (via --db-type, config file, or DB_TYPE env)")

        db_config = {
            'type': loaded_db_type,
            'host': get_val(host, config_data, ['database', 'host'], os.getenv('DB_HOST', 'localhost')),
            'port': get_val(port, config_data, ['database', 'port'], int(os.getenv('DB_PORT', 0)) or get_default_port(loaded_db_type)),
            'user': get_val(user, config_data, ['database', 'user'], os.getenv('DB_USER')),
            'password': get_val(password, config_data, ['database', 'password'], os.getenv('DB_PASSWORD')),
            'database': get_val(database, config_data, ['database', 'database'], os.getenv('DB_NAME')),
        }
        
        if not db_config['database']:
            raise click.UsageError("Database name is required (via --database, config file, or DB_NAME env)")

        restore_config = {
            'backup_file': get_val(backup_file, config_data, ['restore', 'backup_file']),
            'storage_type': get_val(storage, config_data, ['storage', 'type'], 'local'),
            'local_path': get_val(output, config_data, ['storage', 'local', 'path'], './backups'),
            'encryption_key': get_val(encryption_key, config_data, ['backup', 'encryption_key'], os.getenv('BACKUP_ENCRYPTION_KEY')),
            'tables': tables.split(',') if tables else get_val(None, config_data, ['restore', 'tables']),
            'drop_existing': drop_existing,
        }
        
        if not restore_config['backup_file']:
            raise click.UsageError("Backup file is required (via --backup-file or config file)")
        
        click.echo(click.style(f'🔄 Starting {db_config["type"]} restore...', fg='cyan', bold=True))
        
        manager = RestoreManager(db_config, restore_config)
        result = manager.execute_restore()
        
        if result['success']:
            click.echo(click.style(f'✅ Restore completed successfully!', fg='green', bold=True))
            click.echo(f"⏱️  Duration: {result.get('duration', 0):.2f} seconds")
        else:
            click.echo(click.style(f'❌ Restore failed: {result.get("error")}', fg='red', bold=True))
            sys.exit(1)
            
    except Exception as e:
        logger.error(f"Restore failed: {str(e)}", exc_info=True)
        click.echo(click.style(f'❌ Error: {str(e)}', fg='red', bold=True))
        sys.exit(1)


@cli.command()
@click.option('--db-type', required=True, type=click.Choice(['mysql', 'postgres', 'mongodb', 'sqlite', 'mssql']),
              help='Type of database')
@click.option('--host', default='localhost', help='Database host')
@click.option('--port', type=int, help='Database port')
@click.option('--user', help='Database username')
@click.option('--password', help='Database password')
@click.option('--database', help='Database name')
def test_connection(db_type, host, port, user, password, database):
    """Test database connection"""
    try:
        click.echo(click.style('🔌 Testing database connection...', fg='cyan', bold=True))
        
        db_config = {
            'type': db_type,
            'host': host or os.getenv('DB_HOST', 'localhost'),
            'port': port or int(os.getenv('DB_PORT', 0)) or get_default_port(db_type),
            'user': user or os.getenv('DB_USER'),
            'password': password or os.getenv('DB_PASSWORD'),
            'database': database or os.getenv('DB_NAME'),
        }
        
        tester = ConnectionTester(db_config)
        result = tester.test()
        
        if result['success']:
            click.echo(click.style(f'✅ Connection successful!', fg='green', bold=True))
            click.echo(f"📊 Database: {result['database']}")
            click.echo(f"🔢 Version: {result.get('version', 'N/A')}")
            if result.get('size'):
                click.echo(f"💾 Size: {result['size']}")
        else:
            click.echo(click.style(f'❌ Connection failed: {result["error"]}', fg='red', bold=True))
            sys.exit(1)
            
    except Exception as e:
        logger.error(f"Connection test failed: {str(e)}", exc_info=True)
        click.echo(click.style(f'❌ Error: {str(e)}', fg='red', bold=True))
        sys.exit(1)


@cli.command()
@click.option('--cron', required=True, help='Cron expression (e.g., "0 2 * * *" for daily at 2 AM)')
@click.option('--db-type', type=click.Choice(['mysql', 'postgres', 'mongodb', 'sqlite', 'mssql']))
@click.option('--host', help='Database host')
@click.option('--port', type=int, help='Database port')
@click.option('--user', help='Database username')
@click.option('--password', help='Database password')
@click.option('--database', help='Database name')
@click.option('--backup-type', type=click.Choice(['full', 'incremental', 'differential']), default='full')
@click.option('--compress/--no-compress', default=True)
@click.option('--storage', type=click.Choice(['local', 's3', 'gcs', 'azure']))
@click.option('--output', help='Local output directory')
@click.option('--s3-bucket', help='AWS S3 bucket name')
@click.option('--slack-webhook', help='Slack webhook URL for notifications')
@click.option('--discord-webhook', help='Discord webhook URL for notifications')
@click.option('--encryption-key', help='Key for backup encryption')
@click.option('--retention-days', type=int, help='Delete backups older than X days')
@click.option('--config', type=click.Path(exists=True), help='Path to configuration file')
def schedule(cron, db_type, host, port, user, password, database, backup_type, compress,
             storage, output, s3_bucket, slack_webhook, discord_webhook, encryption_key, retention_days, config):
    """Schedule automatic backups"""
    try:
        config_data = load_config_file(config)
        
        loaded_db_type = get_val(db_type, config_data, ['database', 'type'])
        if not loaded_db_type:
            loaded_db_type = os.getenv('DB_TYPE')
            if not loaded_db_type:
                raise click.UsageError("Database type is required")

        db_config = {
            'type': loaded_db_type,
            'host': get_val(host, config_data, ['database', 'host'], os.getenv('DB_HOST', 'localhost')),
            'port': get_val(port, config_data, ['database', 'port'], int(os.getenv('DB_PORT', 0)) or get_default_port(loaded_db_type)),
            'user': get_val(user, config_data, ['database', 'user'], os.getenv('DB_USER')),
            'password': get_val(password, config_data, ['database', 'password'], os.getenv('DB_PASSWORD')),
            'database': get_val(database, config_data, ['database', 'database'], os.getenv('DB_NAME')),
        }
        
        if not db_config['database']:
            raise click.UsageError("Database name is required")

        storage_config = {
            'type': get_val(storage, config_data, ['storage', 'type'], 'local'),
            'local_path': get_val(output, config_data, ['storage', 'local', 'path'], './backups'),
            's3_bucket': get_val(s3_bucket, config_data, ['storage', 's3', 'bucket'], os.getenv('S3_BUCKET')),
        }
        
        backup_config = {
            'type': get_val(backup_type, config_data, ['backup', 'type'], 'full'),
            'compress': get_val(compress, config_data, ['backup', 'compress'], True),
            'encryption_key': get_val(encryption_key, config_data, ['backup', 'encryption_key'], os.getenv('BACKUP_ENCRYPTION_KEY')),
            'retention_days': get_val(retention_days, config_data, ['backup', 'retention_days']),
        }
        
        notification_config = {
            'slack_webhook': get_val(slack_webhook, config_data, ['notifications', 'slack', 'webhook_url'], os.getenv('SLACK_WEBHOOK_URL')),
            'discord_webhook': get_val(discord_webhook, config_data, ['notifications', 'discord', 'webhook_url'], os.getenv('DISCORD_WEBHOOK_URL')),
        }
        
        click.echo(click.style(f'⏰ Setting up scheduled backups with cron: {cron}', fg='cyan', bold=True))
        
        scheduler = BackupScheduler(cron, db_config, storage_config, backup_config, notification_config)
        scheduler.start()
        
        click.echo(click.style('✅ Scheduler started! Press Ctrl+C to stop.', fg='green', bold=True))
        
        while True:
            time.sleep(1)
            
    except Exception as e:
        logger.error(f"Scheduler failed: {str(e)}", exc_info=True)
        click.echo(click.style(f'❌ Error: {str(e)}', fg='red', bold=True))
        sys.exit(1)


@cli.command()
@click.option('--storage', type=click.Choice(['local', 's3', 'gcs', 'azure']), default='local')
@click.option('--output', default='./backups', help='Local directory or cloud bucket')
@click.option('--limit', default=20, help='Number of backups to list')
def list_backups(storage, output, limit):
    """List available backups"""
    try:
        click.echo(click.style(f'📋 Listing backups from {storage}...', fg='cyan', bold=True))
        
        from core.backup_lister import BackupLister
        
        lister = BackupLister(storage, output)
        backups = lister.list(limit=limit)
        
        if not backups:
            click.echo(click.style('No backups found.', fg='yellow'))
            return
        
        click.echo(f"\nFound {len(backups)} backup(s):\n")
        
        for i, backup in enumerate(backups, 1):
            click.echo(f"{i}. {backup['name']}")
            click.echo(f"   📅 Date: {backup['date']}")
            click.echo(f"   💾 Size: {backup['size']}")
            click.echo(f"   📍 Location: {backup['location']}")
            click.echo()
            
    except Exception as e:
        logger.error(f"List backups failed: {str(e)}", exc_info=True)
        click.echo(click.style(f'❌ Error: {str(e)}', fg='red', bold=True))
        sys.exit(1)


@cli.command()
@click.option('--days', default=7, help='Number of days to include in the report')
def report(days):
    """Generate a backup health report from logs"""
    try:
        click.echo(click.style(f'📊 Generating health report for the last {days} days...', fg='cyan', bold=True))
        
        from utils.reporter import BackupReporter
        
        reporter = BackupReporter()
        stats = reporter.generate_summary(days=days)
        
        if "error" in stats:
            click.echo(click.style(f"❌ {stats['error']}", fg='red'))
            return
            
        click.echo(f"\nSummary:")
        click.echo(f"{'='*30}")
        click.echo(f"Total Backups:  {stats['total']}")
        click.echo(f"✅ Successes:   {click.style(str(stats['success']), fg='green')}")
        click.echo(f"❌ Failures:    {click.style(str(stats['failed']), fg='red' if stats['failed'] > 0 else 'green')}")
        
        if stats['last_backup']:
            lb = stats['last_backup']
            click.echo(f"\nLast Backup: {lb['timestamp']} ({lb['status']})")
            click.echo(f"Database:    {lb['database']}")
        
        if stats['backups']:
            click.echo(f"\nRecent History:")
            click.echo(f"{'-'*60}")
            click.echo(f"{'Timestamp':<20} | {'Database':<20} | {'Status':<10}")
            click.echo(f"{'-'*60}")
            for b in sorted(stats['backups'], key=lambda x: x['timestamp'], reverse=True)[:10]:
                status_colored = click.style(b['status'], fg='green' if b['status'] == 'SUCCESS' else 'red')
                click.echo(f"{b['timestamp']:<20} | {b['database']:<20} | {status_colored:<10}")
        
    except Exception as e:
        logger.error(f"Report generation failed: {str(e)}", exc_info=True)
        click.echo(click.style(f'❌ Error: {str(e)}', fg='red', bold=True))
        sys.exit(1)


@cli.command()
@click.option('--age', default=24, help='Max age of temp files in hours')
def cleanup(age):
    """Manually clean up old temporary files"""
    try:
        click.echo(click.style(f'🧹 Cleaning up temporary files older than {age} hours...', fg='cyan', bold=True))
        
        count = 0
        temp_dirs = [Path('./temp_backups'), Path('./temp_restore')]
        for temp_dir in temp_dirs:
            if not temp_dir.exists():
                continue
                
            for file_path in temp_dir.iterdir():
                if file_path.is_file():
                    file_age_hours = (time.time() - file_path.stat().st_mtime) / 3600
                    if file_age_hours > age:
                        file_path.unlink()
                        count += 1
                        
        click.echo(click.style(f'✅ Cleanup complete! Removed {count} file(s).', fg='green', bold=True))
        
    except Exception as e:
        logger.error(f"Cleanup failed: {str(e)}", exc_info=True)
        click.echo(click.style(f'❌ Error: {str(e)}', fg='red', bold=True))
        sys.exit(1)


if __name__ == '__main__':
    cli()
