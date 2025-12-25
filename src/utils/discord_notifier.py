"""
Discord Notification Utility
"""

import requests
import json
from utils.logger import get_logger

logger = get_logger()


def send_discord_notification(webhook_url, operation, database, status, duration, size_mb=0, error=None):
    """
    Send backup status notification to Discord via webhook
    """
    if not webhook_url:
        return
        
    color = 0x00FF00 if status == 'SUCCESS' else 0xFF0000
    emoji = "✅" if status == 'SUCCESS' else "❌"
    
    payload = {
        "embeds": [
            {
                "title": f"{emoji} Backup Operation: {operation.upper()}",
                "color": color,
                "fields": [
                    {"name": "Database", "value": database, "inline": True},
                    {"name": "Status", "value": status, "inline": True},
                    {"name": "Duration", "value": f"{duration:.2f}s", "inline": True},
                    {"name": "Size", "value": f"{size_mb:.2f} MB", "inline": True}
                ],
                "timestamp": None # Discord auto-adds if left out but can be added
            }
        ]
    }
    
    if error:
        payload["embeds"][0]["fields"].append({"name": "Error", "value": f"```\n{error[:1000]}\n```", "inline": False})

    try:
        response = requests.post(
            webhook_url,
            data=json.dumps(payload),
            headers={'Content-Type': 'application/json'}
        )
        response.raise_for_status()
        return True
    except Exception as e:
        logger.error(f"Failed to send Discord notification: {str(e)}")
        return False
