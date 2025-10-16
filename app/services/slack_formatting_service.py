"""
Slack Message Formatting Service
Provides reusable, rich-formatted Slack message blocks for various scenarios
"""

import logging
from typing import List, Dict, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class SlackFormattingService:
    """Service for creating formatted Slack messages using Block Kit"""

    @staticmethod
    def create_progress_message(
        step: str,
        current: int,
        total: int,
        message: str,
        user_id: Optional[str] = None
    ) -> Dict:
        """
        Create a progress update message

        Args:
            step: Current step name (e.g., "Clustering", "Searching")
            current: Current item number
            total: Total items to process
            message: Additional context message
            user_id: Optional user ID to mention
        """
        percentage = int((current / total) * 100) if total > 0 else 0
        progress_bar = SlackFormattingService._create_progress_bar(percentage)

        mention = f"<@{user_id}> " if user_id else ""

        return {
            "blocks": [
                {
                    "type": "header",
                    "text": {
                        "type": "plain_text",
                        "text": f"Processing: {step}"
                    }
                },
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"{mention}{message}"
                    }
                },
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"*Progress:* {current}/{total} ({percentage}%)\n{progress_bar}"
                    }
                },
                {
                    "type": "context",
                    "elements": [
                        {
                            "type": "mrkdwn",
                            "text": f"_Last updated: {datetime.now().strftime('%H:%M:%S')}_"
                        }
                    ]
                }
            ],
            "text": f"{step}: {current}/{total} - {message}"
        }

    @staticmethod
    def _create_progress_bar(percentage: int, length: int = 20) -> str:
        """Create a text-based progress bar"""
        filled = int((percentage / 100) * length)
        bar = "█" * filled + "░" * (length - filled)
        return f"`{bar}` {percentage}%"

    @staticmethod
    def create_cluster_summary_blocks(
        cluster_num: int,
        keywords: List[str],
        post_idea: Dict,
        search_results: List[Dict],
        outline: Dict,
        compact: bool = False
    ) -> List[Dict]:
        """
        Create formatted blocks for cluster summary

        Args:
            cluster_num: Cluster number
            keywords: List of keywords in cluster
            post_idea: Post idea dict
            search_results: Search results list
            outline: Outline dict
            compact: If True, create condensed version
        """
        blocks = []

        # Cluster header
        keywords_preview = ', '.join(keywords[:5])
        if len(keywords) > 5:
            keywords_preview += f" (+{len(keywords) - 5} more)"

        blocks.append({
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": f"*Cluster {cluster_num}: {keywords[0].title()}*\n_{keywords_preview}_"
            }
        })

        if not compact:
            # Post Idea
            key_points_text = '\n'.join([f"• {p}" for p in post_idea.get('key_points', [])[:3]])

            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": (
                        f"*Post Idea*\n*{post_idea['title']}*\n\n"
                        f"{post_idea['description']}\n\n"
                        f"*Target:* {post_idea.get('target_audience', 'General audience')}\n"
                        f"*Length:* ~{post_idea.get('estimated_word_count', 1500)} words\n\n"
                        f"*Key Points:*\n{key_points_text}"
                    )
                }
            })

            # Top Search Results
            if search_results:
                search_text = "*Top Sources:*\n"
                for result in search_results[:3]:
                    search_text += f"• <{result['url']}|{result['title']}>\n"

                blocks.append({
                    "type": "section",
                    "text": {"type": "mrkdwn", "text": search_text}
                })

            # Outline
            outline_text = "*Content Outline:*\n\n"
            outline_text += f"_{outline.get('intro', 'N/A')}_\n\n"

            for i, section in enumerate(outline.get('sections', [])[:4], 1):
                outline_text += f"*{i}. {section['heading']}*\n"
                for sub in section.get('subheadings', [])[:2]:
                    outline_text += f"  • {sub}\n"
                outline_text += "\n"

            blocks.append({
                "type": "section",
                "text": {"type": "mrkdwn", "text": outline_text}
            })

        blocks.append({"type": "divider"})

        return blocks

    @staticmethod
    def create_completion_message(
        user_id: str,
        batch_id: str,
        total_keywords: int,
        clusters_processed: int,
        processing_time: Optional[str] = None,
        has_pdf: bool = False
    ) -> Dict:
        """Create completion message with summary"""

        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": "Complete Content Strategy Generated!"
                }
            },
            {
                "type": "section",
                "fields": [
                    {"type": "mrkdwn", "text": f"*Total Keywords:*\n{total_keywords}"},
                    {"type": "mrkdwn", "text": f"*Clusters:*\n{clusters_processed}"},
                    {"type": "mrkdwn", "text": f"*Batch ID:*\n`{batch_id}`"},
                    {"type": "mrkdwn", "text": f"*Processing Time:*\n{processing_time or 'N/A'}"}
                ]
            },
            {"type": "divider"}
        ]

        # Add action buttons
        action_buttons = {
            "type": "actions",
            "elements": []
        }

        if has_pdf:
            action_buttons["elements"].append({
                "type": "button",
                "text": {"type": "plain_text", "text": "View Full Report"},
                "style": "primary",
                "value": f"view_report_{batch_id}",
                "action_id": "view_report"
            })

        if action_buttons["elements"]:
            blocks.append(action_buttons)

        return {
            "blocks": blocks,
            "text": f"<@{user_id}> Complete content strategy generated for {clusters_processed} clusters!"
        }

    @staticmethod
    def create_error_message(
        user_id: str,
        error_message: str,
        batch_id: Optional[str] = None,
        step: Optional[str] = None
    ) -> Dict:
        """Create error notification message"""

        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": "Processing Error"
                }
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"<@{user_id}> An error occurred during processing."
                }
            }
        ]

        if step:
            blocks.append({
                "type": "section",
                "fields": [
                    {"type": "mrkdwn", "text": f"*Step:*\n{step}"},
                    {"type": "mrkdwn", "text": f"*Batch ID:*\n`{batch_id or 'N/A'}`"}
                ]
            })

        blocks.append({
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": f"*Error Details:*\n```{error_message[:200]}```"
            }
        })

        blocks.append({
            "type": "context",
            "elements": [
                {
                    "type": "mrkdwn",
                    "text": "Please try again or contact support if the issue persists."
                }
            ]
        })

        return {
            "blocks": blocks,
            "text": f"<@{user_id}> Error: {error_message[:100]}"
        }

    @staticmethod
    def create_simple_message(
        message: str,
        user_id: Optional[str] = None,
        emoji: str = "hourglass_flowing_sand"
    ) -> str:
        """Create a simple text message with optional user mention"""
        mention = f"<@{user_id}> " if user_id else ""
        return f"{mention}:{emoji}: {message}"

    @staticmethod
    def create_batch_list_message(batches: List[Dict], user_id: str) -> Dict:
        """Create message showing list of recent batches"""

        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": "Your Recent Batches"
                }
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"<@{user_id}> Here are your recent keyword processing batches:"
                }
            },
            {"type": "divider"}
        ]

        for batch in batches[:10]:  # Show last 10 batches
            created = batch.get('created_at', '')
            if created:
                try:
                    created_dt = datetime.fromisoformat(created.replace('Z', '+00:00'))
                    created = created_dt.strftime('%Y-%m-%d %H:%M')
                except:
                    pass

            status_emoji = {
                'processing': ':hourglass:',
                'cleaned': ':broom:',
                'clustered': ':brain:',
                'completed': ':white_check_mark:',
                'failed': ':x:'
            }.get(batch.get('status', ''), ':question:')

            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": (
                        f"{status_emoji} *Batch:* `{batch['id']}`\n"
                        f"*Status:* {batch.get('status', 'unknown').title()}\n"
                        f"*Keywords:* {batch.get('total_keywords', 0)}\n"
                        f"*Created:* {created}"
                    )
                },
                "accessory": {
                    "type": "button",
                    "text": {"type": "plain_text", "text": "View"},
                    "value": f"view_batch_{batch['id']}",
                    "action_id": f"view_batch_{batch['id']}"
                }
            })

        if not batches:
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": "_No batches found. Use `/process-keywords` to get started!_"
                }
            })

        return {
            "blocks": blocks,
            "text": f"<@{user_id}> Your recent batches"
        }

    @staticmethod
    def create_history_message(batches: List[Dict], user_id: str) -> Dict:
        """
        Create comprehensive history message with action buttons

        Args:
            batches: List of batch records
            user_id: Slack user ID

        Returns:
            Formatted Slack message dict
        """
        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": "Processing History"
                }
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"<@{user_id}> Here's your complete keyword processing history ({len(batches)} batches):"
                }
            },
            {"type": "divider"}
        ]

        for batch in batches:
            created = batch.get('created_at', '')
            if created:
                try:
                    created_dt = datetime.fromisoformat(created.replace('Z', '+00:00'))
                    created = created_dt.strftime('%Y-%m-%d %H:%M')
                except:
                    pass

            status_emoji = {
                'processing': ':hourglass:',
                'cleaned': ':broom:',
                'clustered': ':brain:',
                'completed': ':white_check_mark:',
                'failed': ':x:'
            }.get(batch.get('status', ''), ':question:')

            # Batch info block
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": (
                        f"{status_emoji} *Batch:* `{batch['id'][:8]}...`\n"
                        f"*Status:* {batch.get('status', 'unknown').title()}\n"
                        f"*Keywords:* {batch.get('total_keywords', 0)}\n"
                        f"*Created:* {created}"
                    )
                }
            })

            # Action buttons for each batch
            actions = {
                "type": "actions",
                "elements": [
                    {
                        "type": "button",
                        "text": {"type": "plain_text", "text": "View Details"},
                        "value": f"view_{batch['id']}",
                        "action_id": f"view_batch_history_{batch['id']}"
                    },
                    {
                        "type": "button",
                        "text": {"type": "plain_text", "text": "Download Report"},
                        "value": f"download_report_{batch['id']}",
                        "action_id": "download_report"
                    }
                ]
            }

            # Add Export to Notion button if batch is completed
            if batch.get('status') == 'completed':
                actions["elements"].append({
                    "type": "button",
                    "text": {"type": "plain_text", "text": "Export to Notion"},
                    "value": f"export_{batch['id']}",
                    "action_id": f"export_notion_{batch['id']}"
                })

            blocks.append(actions)
            blocks.append({"type": "divider"})

        # Footer with summary
        completed_count = sum(1 for b in batches if b.get('status') == 'completed')
        total_keywords = sum(b.get('total_keywords', 0) for b in batches)

        blocks.append({
            "type": "context",
            "elements": [
                {
                    "type": "mrkdwn",
                    "text": f"📊 *Summary:* {completed_count}/{len(batches)} completed | {total_keywords} total keywords processed"
                }
            ]
        })

        return {
            "blocks": blocks,
            "text": f"<@{user_id}> Your processing history ({len(batches)} batches)"
        }
