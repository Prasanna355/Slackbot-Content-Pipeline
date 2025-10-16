from typing import Optional
import logging
import requests
from app.config import settings

logger = logging.getLogger(__name__)


class SlackService:
    
    @staticmethod
    def download_file(file_id: str, url_private: str) -> Optional[str]:
        """
        Download file content from Slack
        """
        try:
            headers = {'Authorization': f'Bearer {settings.SLACK_BOT_TOKEN}'}
            response = requests.get(url_private, headers=headers)
            
            if response.status_code == 200:
                content = response.text
                logger.info(f"✅ Downloaded file {file_id}, size: {len(content)} bytes")
                return content
            else:
                logger.error(f"❌ Failed to download file: {response.status_code}")
                return None
                
        except Exception as e:
            logger.error(f"❌ Failed to download file: {e}")
            return None