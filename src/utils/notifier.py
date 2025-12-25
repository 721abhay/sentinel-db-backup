"""
Slack notification utility
"""

import requests
from utils.logger import get_logger

logger = get_logger()


def send_slack_notification(webhook_url, message):
    """
    Send notification to Slack
    
    Args:
        webhook_url: Slack webhook URL
        message: Message text to send
    
    Returns:
        bool: True if successful
    """
    try:
        if not webhook_url:
            logger.warning("Slack webhook URL not provided")
            return False
        
        payload = {
            'text': message,
            'mrkdwn': True
        }
        
        response = requests.post(
            webhook_url,
            json=payload,
            timeout=10
        )
        
        if response.status_code == 200:
            logger.debug("Slack notification sent successfully")
            return True
        else:
            logger.warning(f"Slack notification failed: {response.status_code} - {response.text}")
            return False
            
    except Exception as e:
        logger.warning(f"Failed to send Slack notification: {str(e)}")
        return False
