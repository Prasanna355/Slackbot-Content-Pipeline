"""
Slack Button Action Handlers
Handles interactive button clicks and other actions
"""

import logging
import re
from app.services.report_service import ReportService
from app.services.batch_service import BatchService
from app.services.notion_service import get_notion_service

logger = logging.getLogger(__name__)

# Initialize services
report_service = ReportService()
notion_service = get_notion_service()


def register_action_handlers(app):
    """Register all button action handlers"""

    @app.action("download_report")
    def handle_download_report(ack, body, client, logger):
        """
        Handle 'Download Full Report' button click
        Uploads the PDF report to Slack
        """
        ack()  # Acknowledge the action immediately

        try:
            # Extract information
            user_id = body['user']['id']
            channel_id = body['channel']['id']
            action_value = body['actions'][0]['value']

            # Extract batch_id from value (format: "download_report_{batch_id}")
            batch_id = action_value.replace('download_report_', '')

            logger.info(f"Download report requested by {user_id} for batch {batch_id}")

            # Verify batch exists
            batch = BatchService.get_batch(batch_id)
            if not batch:
                client.chat_postEphemeral(
                    channel=channel_id,
                    user=user_id,
                    text=f"❌ Batch `{batch_id}` not found."
                )
                return

            # Get report path
            pdf_path = report_service.get_report_path(batch_id)

            # If report doesn't exist, try to generate it
            if not pdf_path:
                logger.info(f"Report not found for batch {batch_id}, generating new one...")

                # Send "generating" message
                client.chat_postEphemeral(
                    channel=channel_id,
                    user=user_id,
                    text=f"📊 Generating report for batch `{batch_id}`... Please wait."
                )

                # Generate report
                pdf_path = report_service.generate_batch_report(batch_id, f"User {user_id}")

                if not pdf_path:
                    client.chat_postEphemeral(
                        channel=channel_id,
                        user=user_id,
                        text=f"❌ Failed to generate report for batch `{batch_id}`. Please contact support."
                    )
                    logger.error(f"Failed to generate report for batch {batch_id}")
                    return

            # Upload PDF to Slack
            logger.info(f"Uploading PDF to Slack: {pdf_path}")

            with open(pdf_path, 'rb') as pdf_file:
                upload_response = client.files_upload_v2(
                    channel=channel_id,
                    file=pdf_file,
                    filename=f"content_strategy_report_{batch_id[:8]}.pdf",
                    title=f"Content Strategy Report - {batch_id[:8]}",
                    initial_comment=f"<@{user_id}> Here's your requested report! 📄"
                )

            logger.info(f"✅ PDF uploaded successfully for batch {batch_id}")

            # Send ephemeral confirmation
            client.chat_postEphemeral(
                channel=channel_id,
                user=user_id,
                text=f"✅ Report uploaded successfully! Check the file above."
            )

        except FileNotFoundError:
            logger.error(f"PDF file not found: {pdf_path}")
            client.chat_postEphemeral(
                channel=channel_id,
                user=user_id,
                text=f"❌ Report file not found. It may have been deleted. Try regenerating with `/view-batch {batch_id}`"
            )

        except Exception as e:
            logger.error(f"Failed to handle download report action: {e}", exc_info=True)
            client.chat_postEphemeral(
                channel=channel_id,
                user=user_id,
                text=f"❌ An error occurred while downloading the report. Please try again."
            )

    @app.action("view_report")
    def handle_view_report(ack, body, client, logger):
        """
        Handle 'View Full Report' button click (alias for download)
        """
        # Reuse the download handler
        handle_download_report(ack, body, client, logger)

    @app.action(re.compile("export_notion_.*"))
    def handle_export_notion_button(ack, body, client, logger):
        """
        Handle 'Export to Notion' button click from history view
        """
        ack()

        try:
            user_id = body['user']['id']
            channel_id = body['channel']['id']
            action_value = body['actions'][0]['value']

            # Extract batch_id from value (format: "export_{batch_id}")
            batch_id = action_value.replace('export_', '')

            logger.info(f"Export to Notion requested by {user_id} for batch {batch_id}")

            # Check if Notion integration is enabled
            if not notion_service.enabled:
                client.chat_postEphemeral(
                    channel=channel_id,
                    user=user_id,
                    text=f"❌ Notion integration is not configured."
                )
                return

            if not notion_service.database_id:
                client.chat_postEphemeral(
                    channel=channel_id,
                    user=user_id,
                    text=f"❌ Notion database not configured. Please set `NOTION_DATABASE_ID` in your .env file."
                )
                return

            # Verify batch exists
            batch = BatchService.get_batch(batch_id)
            if not batch:
                client.chat_postEphemeral(
                    channel=channel_id,
                    user=user_id,
                    text=f"❌ Batch `{batch_id}` not found."
                )
                return

            # Send processing message
            client.chat_postEphemeral(
                channel=channel_id,
                user=user_id,
                text=f"📤 Exporting batch `{batch_id}` to Notion..."
            )

            # Export to Notion
            page_url = notion_service.export_batch_to_notion(batch_id, f"User {user_id}")

            if page_url:
                client.chat_postEphemeral(
                    channel=channel_id,
                    user=user_id,
                    text=f"✅ Successfully exported to Notion!\nView here: {page_url}"
                )
                logger.info(f"✅ Exported batch {batch_id} to Notion: {page_url}")
            else:
                client.chat_postEphemeral(
                    channel=channel_id,
                    user=user_id,
                    text=f"❌ Failed to export to Notion. Please try again or use `/export-notion {batch_id}`"
                )

        except Exception as e:
            logger.error(f"Failed to handle export notion button: {e}", exc_info=True)
            client.chat_postEphemeral(
                channel=channel_id,
                user=user_id,
                text=f"❌ An error occurred while exporting to Notion."
            )

    @app.action(re.compile("view_batch_history_.*"))
    def handle_view_batch_history(ack, body, client, logger):
        """
        Handle 'View Details' button click from history view
        """
        ack()

        try:
            user_id = body['user']['id']
            channel_id = body['channel']['id']
            action_value = body['actions'][0]['value']

            # Extract batch_id from value (format: "view_{batch_id}")
            batch_id = action_value.replace('view_', '')

            logger.info(f"View batch details requested by {user_id} for batch {batch_id}")

            # Get batch info
            batch = BatchService.get_batch(batch_id)
            if not batch:
                client.chat_postEphemeral(
                    channel=channel_id,
                    user=user_id,
                    text=f"❌ Batch `{batch_id}` not found."
                )
                return

            # Get clusters
            clusters = BatchService.get_clusters_by_batch(batch_id)

            # Build summary message
            from datetime import datetime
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

            blocks = [
                {
                    "type": "header",
                    "text": {"type": "plain_text", "text": f"Batch Details"}
                },
                {
                    "type": "section",
                    "fields": [
                        {"type": "mrkdwn", "text": f"*Batch ID:*\n`{batch['id']}`"},
                        {"type": "mrkdwn", "text": f"*Status:*\n{status_emoji} {batch.get('status', 'unknown').title()}"},
                        {"type": "mrkdwn", "text": f"*Keywords:*\n{batch.get('total_keywords', 0)}"},
                        {"type": "mrkdwn", "text": f"*Clusters:*\n{len(clusters)}"},
                        {"type": "mrkdwn", "text": f"*Created:*\n{created}"},
                        {"type": "mrkdwn", "text": f"*Channel:*\n<#{batch.get('channel_id')}>"}
                    ]
                },
                {"type": "divider"}
            ]

            # Add cluster summary
            if clusters:
                blocks.append({
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": "*Clusters:*"
                    }
                })

                for cluster in clusters[:5]:  # Show first 5
                    blocks.append({
                        "type": "section",
                        "text": {
                            "type": "mrkdwn",
                            "text": f"• *{cluster['representative_keyword']}* ({cluster['keywords_count']} keywords)"
                        }
                    })

                if len(clusters) > 5:
                    blocks.append({
                        "type": "context",
                        "elements": [
                            {"type": "mrkdwn", "text": f"_...and {len(clusters) - 5} more clusters_"}
                        ]
                    })

            client.chat_postEphemeral(
                channel=channel_id,
                user=user_id,
                blocks=blocks,
                text=f"Batch details for {batch_id}"
            )

        except Exception as e:
            logger.error(f"Failed to view batch from history: {e}", exc_info=True)
            client.chat_postEphemeral(
                channel=channel_id,
                user=user_id,
                text=f"❌ Failed to retrieve batch details."
            )
