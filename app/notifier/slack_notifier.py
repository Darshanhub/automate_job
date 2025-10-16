"""Slack notification system with interactive buttons."""
import json
from typing import Optional
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError
from app.core.config import settings
from app.core.logging import get_logger
from app.core.utils import time_ago

logger = get_logger(__name__)


class SlackNotifier:
    """Send interactive notifications to Slack."""
    
    def __init__(self):
        self.client = WebClient(token=settings.SLACK_BOT_TOKEN)
        self.user_id = settings.SLACK_USER_ID
    
    async def send_yes_no_prompt(
        self,
        job_id: str,
        title: str,
        company: str,
        location: str,
        url: str,
        fit_score: float,
        keywords: list[str],
        posted_at: Optional[str] = None,
    ) -> bool:
        """
        Send interactive Yes/No prompt for job application.
        
        Returns:
            True if sent successfully, False otherwise
        """
        # Build blocks
        blocks = self._build_job_blocks(
            job_id=job_id,
            title=title,
            company=company,
            location=location,
            url=url,
            fit_score=fit_score,
            keywords=keywords,
            posted_at=posted_at,
        )
        
        try:
            response = self.client.chat_postMessage(
                channel=self.user_id,
                text=f"New job match: {title} at {company} (Fit: {fit_score:.0%})",
                blocks=blocks,
            )
            
            logger.info(
                "Sent Slack notification",
                job_id=job_id,
                title=title,
                message_ts=response["ts"],
            )
            return True
        
        except SlackApiError as e:
            logger.error("Failed to send Slack message", error=str(e))
            return False
    
    def _build_job_blocks(
        self,
        job_id: str,
        title: str,
        company: str,
        location: str,
        url: str,
        fit_score: float,
        keywords: list[str],
        posted_at: Optional[str] = None,
    ) -> list[dict]:
        """Build Slack Block Kit blocks for job notification."""
        
        # Fit score emoji
        if fit_score >= 0.85:
            emoji = "🔥"
        elif fit_score >= 0.70:
            emoji = "✨"
        elif fit_score >= 0.55:
            emoji = "👍"
        else:
            emoji = "🤔"
        
        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"{emoji} {title}",
                }
            },
            {
                "type": "section",
                "fields": [
                    {
                        "type": "mrkdwn",
                        "text": f"*Company:*\n{company}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Location:*\n{location}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Fit Score:*\n{fit_score:.0%}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Posted:*\n{posted_at or 'Recently'}"
                    },
                ]
            },
        ]
        
        # Add keywords if any
        if keywords:
            keywords_text = ", ".join(keywords[:10])
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*Keywords:* {keywords_text}"
                }
            })
        
        # Add link
        blocks.append({
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": f"<{url}|View Job Posting>"
            }
        })
        
        # Add action buttons
        blocks.append({
            "type": "actions",
            "block_id": job_id,
            "elements": [
                {
                    "type": "button",
                    "text": {
                        "type": "plain_text",
                        "text": "✅ Yes, Apply"
                    },
                    "style": "primary",
                    "value": "yes",
                    "action_id": "apply_yes"
                },
                {
                    "type": "button",
                    "text": {
                        "type": "plain_text",
                        "text": "❌ No, Skip"
                    },
                    "style": "danger",
                    "value": "no",
                    "action_id": "apply_no"
                }
            ]
        })
        
        return blocks
    
    async def update_message_applied(self, channel: str, ts: str, title: str):
        """Update message to show application was submitted."""
        try:
            self.client.chat_update(
                channel=channel,
                ts=ts,
                text=f"✅ Applied to: {title}",
                blocks=[
                    {
                        "type": "section",
                        "text": {
                            "type": "mrkdwn",
                            "text": f"✅ *Application submitted for:* {title}"
                        }
                    }
                ]
            )
        except SlackApiError as e:
            logger.error("Failed to update Slack message", error=str(e))
    
    async def update_message_dismissed(self, channel: str, ts: str, title: str):
        """Update message to show job was dismissed."""
        try:
            self.client.chat_update(
                channel=channel,
                ts=ts,
                text=f"Dismissed: {title}",
                blocks=[
                    {
                        "type": "section",
                        "text": {
                            "type": "mrkdwn",
                            "text": f"❌ *Dismissed:* {title}"
                        }
                    }
                ]
            )
        except SlackApiError as e:
            logger.error("Failed to update Slack message", error=str(e))
    
    async def send_status_update(self, message: str):
        """Send a simple status update message."""
        try:
            self.client.chat_postMessage(
                channel=self.user_id,
                text=message,
            )
        except SlackApiError as e:
            logger.error("Failed to send status update", error=str(e))
