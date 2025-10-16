from app.config import settings
from app.services.batch_service import BatchService
from app.services.slack_formatting_service import SlackFormattingService
from app.services.report_service import ReportService
from app.services.email_service import EmailService
from app.services.notion_service import get_notion_service
from app.services.outline_service import OutlineService
from app.services.llm_service import LLMService
import logging

logger = logging.getLogger(__name__)

slack_formatter = SlackFormattingService()
report_service = ReportService()
email_service = EmailService()
notion_service = get_notion_service()
outline_service = OutlineService()
llm_service = LLMService()

def register_command_handlers(app):
    """Register all slash command handlers"""

    @app.command("/process-keywords")
    def handle_process_keywords(ack, command, client):
        """
        Slash command to initiate keyword processing
        Shows a modal for input
        """
        ack()
        
        user_id = command['user_id']
        channel_id = command['channel_id']
        
        try:
            client.views_open(
                trigger_id=command['trigger_id'],
                view={
                    "type": "modal",
                    "callback_id": "keyword_input_modal",
                    "title": {"type": "plain_text", "text": "Process Keywords"},
                    "submit": {"type": "plain_text", "text": "Submit"},
                    "close": {"type": "plain_text", "text": "Cancel"},
                    "blocks": [
                        {
                            "type": "section",
                            "text": {
                                "type": "mrkdwn",
                                "text": "*Upload a CSV file or paste keywords below*\n(one per line or comma-separated)"
                            }
                        },
                        {
                            "type": "divider"
                        },
                        {
                            "type": "input",
                            "block_id": "keywords_input",
                            "element": {
                                "type": "plain_text_input",
                                "action_id": "keywords_text",
                                "multiline": True,
                                "placeholder": {
                                    "type": "plain_text",
                                    "text": "Enter keywords here...\n\nExample:\nSEO tips\nContent marketing\nDigital strategy"
                                }
                            },
                            "label": {"type": "plain_text", "text": "Keywords (Text)"},
                            "optional": True
                        },
                        {
                            "type": "input",
                            "block_id": "file_input",
                            "element": {
                                "type": "file_input",
                                "action_id": "csv_file",
                                "filetypes": ["csv", "txt"],
                                "max_files": 1
                            },
                            "label": {"type": "plain_text", "text": "Or Upload CSV File"},
                            "optional": True
                        }
                    ],
                    "private_metadata": f"{user_id}|{channel_id}"
                }
            )
            logger.info(f"✅ Opened modal for user {user_id}")
        except Exception as e:
            logger.error(f"❌ Error opening modal: {e}")
            client.chat_postMessage(
                channel=channel_id,
                text=f"❌ Sorry <@{user_id}>, I couldn't open the input form. Please try again."
            )

    @app.command("/list-batches")
    def handle_list_batches(ack, command, client):
        """
        Show user's recent batches
        """
        ack()

        user_id = command['user_id']
        channel_id = command['channel_id']

        try:
            # Get user's batches (most recent 10)
            from app.database import db
            result = db.table('batches')\
                .select('*')\
                .eq('user_id', user_id)\
                .order('created_at', desc=True)\
                .limit(10)\
                .execute()

            batches = result.data if result.data else []

            # Send formatted list
            message = slack_formatter.create_batch_list_message(batches, user_id)
            client.chat_postMessage(
                channel=channel_id,
                **message
            )

        except Exception as e:
            logger.error(f"Failed to list batches: {e}", exc_info=True)
            client.chat_postMessage(
                channel=channel_id,
                text=f"<@{user_id}> ❌ Failed to retrieve batches. Please try again."
            )

    @app.command("/email-report")
    def handle_email_report(ack, command, client):
        """
        Email PDF report to user
        Usage: /email-report <batch_id> [email]
        """
        ack()

        user_id = command['user_id']
        channel_id = command['channel_id']
        text = command.get('text', '').strip()

        # Check if email service is enabled
        if not email_service.enabled:
            client.chat_postMessage(
                channel=channel_id,
                text=f"<@{user_id}> ❌ Email service is not configured. Please contact your administrator."
            )
            return

        try:
            # Parse command arguments
            parts = text.split()
            if len(parts) < 1:
                client.chat_postMessage(
                    channel=channel_id,
                    text=f"<@{user_id}> ❌ Usage: `/email-report <batch_id> [email]`\n"
                         f"Example: `/email-report abc123 user@example.com`"
                )
                return

            batch_id = parts[0]

            # Get email (from command or Slack profile)
            if len(parts) >= 2:
                to_email = parts[1]
            else:
                to_email = email_service.get_user_email_from_slack(client, user_id)
                if not to_email:
                    client.chat_postMessage(
                        channel=channel_id,
                        text=f"<@{user_id}> ❌ No email address found. Please provide one:\n"
                             f"Usage: `/email-report {batch_id} your@email.com`"
                    )
                    return

            # Verify batch exists
            batch = BatchService.get_batch(batch_id)
            if not batch:
                client.chat_postMessage(
                    channel=channel_id,
                    text=f"<@{user_id}> ❌ Batch `{batch_id}` not found."
                )
                return

            # Get or generate PDF report
            pdf_path = report_service.get_report_path(batch_id)
            if not pdf_path:
                client.chat_postMessage(
                    channel=channel_id,
                    text=f"<@{user_id}> 📊 Generating report for batch `{batch_id}`..."
                )
                pdf_path = report_service.generate_batch_report(batch_id, f"User {user_id}")

            if not pdf_path:
                client.chat_postMessage(
                    channel=channel_id,
                    text=f"<@{user_id}> ❌ Failed to generate report for batch `{batch_id}`."
                )
                return

            # Send email
            client.chat_postMessage(
                channel=channel_id,
                text=f"<@{user_id}> 📧 Sending report to {to_email}..."
            )

            success = email_service.send_report_email(to_email, batch_id, pdf_path, f"User {user_id}")

            if success:
                client.chat_postMessage(
                    channel=channel_id,
                    text=f"<@{user_id}> ✅ Report sent successfully to {to_email}!"
                )
            else:
                client.chat_postMessage(
                    channel=channel_id,
                    text=f"<@{user_id}> ❌ Failed to send email. Please check the email address and try again."
                )

        except Exception as e:
            logger.error(f"Failed to email report: {e}", exc_info=True)
            client.chat_postMessage(
                channel=channel_id,
                text=f"<@{user_id}> ❌ An error occurred while sending the email."
            )

    @app.command("/view-batch")
    def handle_view_batch(ack, command, client):
        """
        View details for a specific batch
        Usage: /view-batch <batch_id>
        """
        ack()

        user_id = command['user_id']
        channel_id = command['channel_id']
        text = command.get('text', '').strip()

        if not text:
            client.chat_postMessage(
                channel=channel_id,
                text=f"<@{user_id}> ❌ Usage: `/view-batch <batch_id>`"
            )
            return

        batch_id = text

        try:
            # Get batch info
            batch = BatchService.get_batch(batch_id)
            if not batch:
                client.chat_postMessage(
                    channel=channel_id,
                    text=f"<@{user_id}> ❌ Batch `{batch_id}` not found."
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

            client.chat_postMessage(
                channel=channel_id,
                blocks=blocks,
                text=f"<@{user_id}> Batch details for {batch_id}"
            )

        except Exception as e:
            logger.error(f"Failed to view batch: {e}", exc_info=True)
            client.chat_postMessage(
                channel=channel_id,
                text=f"<@{user_id}> ❌ Failed to retrieve batch details."
            )

    @app.command("/regenerate-outline")
    def handle_regenerate_outline(ack, command, client):
        """
        Regenerate outline for a specific cluster
        Usage: /regenerate-outline <batch_id> <cluster_number>
        """
        ack()

        user_id = command['user_id']
        channel_id = command['channel_id']
        text = command.get('text', '').strip()

        try:
            # Parse arguments
            parts = text.split()
            if len(parts) < 2:
                client.chat_postMessage(
                    channel=channel_id,
                    text=f"<@{user_id}> ❌ Usage: `/regenerate-outline <batch_id> <cluster_number>`\n"
                         f"Example: `/regenerate-outline abc123 1`"
                )
                return

            batch_id = parts[0]
            try:
                cluster_number = int(parts[1]) - 1  # Convert to 0-indexed
            except ValueError:
                client.chat_postMessage(
                    channel=channel_id,
                    text=f"<@{user_id}> ❌ Cluster number must be a number"
                )
                return

            # Verify batch exists
            batch = BatchService.get_batch(batch_id)
            if not batch:
                client.chat_postMessage(
                    channel=channel_id,
                    text=f"<@{user_id}> ❌ Batch `{batch_id}` not found."
                )
                return

            # Get clusters
            clusters = BatchService.get_clusters_by_batch(batch_id)

            # Find the specific cluster
            target_cluster = None
            for cluster in clusters:
                if cluster['cluster_number'] == cluster_number:
                    target_cluster = cluster
                    break

            if not target_cluster:
                client.chat_postMessage(
                    channel=channel_id,
                    text=f"<@{user_id}> ❌ Cluster {cluster_number + 1} not found in batch `{batch_id}`"
                )
                return

            # Send processing message
            client.chat_postMessage(
                channel=channel_id,
                text=f"<@{user_id}> 🔄 Regenerating outline for cluster {cluster_number + 1}: *{target_cluster['representative_keyword']}*..."
            )

            # Get cluster details
            cluster_id = target_cluster['id']
            details = BatchService.get_cluster_with_details(cluster_id)

            # Get keywords for this cluster
            keywords_data = BatchService.get_keywords_by_batch(batch_id)
            cluster_keywords = [
                kw['cleaned_keyword'] for kw in keywords_data
                if kw.get('cluster_id') == cluster_number
            ]

            # Get search results
            search_results = details.get('search_results', [])

            # Regenerate outline
            logger.info(f"Regenerating outline for cluster {cluster_id}")
            new_outline = outline_service.generate_outline(cluster_keywords, search_results)

            # Save new outline
            BatchService.save_outline(cluster_id, new_outline)

            # Also regenerate post idea with new outline
            new_post_idea = llm_service.generate_post_idea(cluster_keywords, new_outline)
            BatchService.save_post_idea(cluster_id, new_post_idea)

            # Format and send updated outline
            blocks = [
                {
                    "type": "header",
                    "text": {"type": "plain_text", "text": f"✅ Outline Regenerated"}
                },
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"<@{user_id}> Successfully regenerated outline for cluster {cluster_number + 1}: *{target_cluster['representative_keyword']}*"
                    }
                },
                {"type": "divider"}
            ]

            # Add post idea
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*💡 Updated Post Idea*\n*{new_post_idea['title']}*\n\n{new_post_idea['description']}"
                }
            })

            # Add outline
            outline_text = "*📝 Updated Outline:*\n\n"
            outline_text += f"_{new_outline.get('intro', 'N/A')}_\n\n"

            for i, section in enumerate(new_outline.get('sections', [])[:5], 1):
                outline_text += f"*{i}. {section['heading']}*\n"
                for sub in section.get('subheadings', [])[:3]:
                    outline_text += f"  • {sub}\n"
                outline_text += "\n"

            blocks.append({
                "type": "section",
                "text": {"type": "mrkdwn", "text": outline_text}
            })

            client.chat_postMessage(
                channel=channel_id,
                blocks=blocks,
                text=f"<@{user_id}> Outline regenerated for cluster {cluster_number + 1}"
            )

            logger.info(f"✅ Successfully regenerated outline for cluster {cluster_id}")

        except Exception as e:
            logger.error(f"Failed to regenerate outline: {e}", exc_info=True)
            client.chat_postMessage(
                channel=channel_id,
                text=f"<@{user_id}> ❌ Failed to regenerate outline. Please try again."
            )

    @app.command("/export-notion")
    def handle_export_notion(ack, command, client):
        """
        Export batch results to Notion
        Usage: /export-notion <batch_id>
        """
        ack()

        user_id = command['user_id']
        channel_id = command['channel_id']
        text = command.get('text', '').strip()

        # Check if Notion integration is enabled
        if not notion_service.enabled:
            client.chat_postMessage(
                channel=channel_id,
                text=f"<@{user_id}> ❌ Notion integration is not configured. Please contact your administrator."
            )
            return

        if not notion_service.database_id:
            client.chat_postMessage(
                channel=channel_id,
                text=f"<@{user_id}> ❌ Notion database not configured. Please create a Notion database and add `NOTION_DATABASE_ID` to your .env file.\n\n"
                     f"Instructions:\n"
                     f"1. Create a new database in Notion\n"
                     f"2. Share it with your integration\n"
                     f"3. Copy the database ID from the URL\n"
                     f"4. Add to .env: `NOTION_DATABASE_ID=your_database_id`"
            )
            return

        try:
            # Parse batch_id
            if not text:
                client.chat_postMessage(
                    channel=channel_id,
                    text=f"<@{user_id}> ❌ Usage: `/export-notion <batch_id>`\n"
                         f"Example: `/export-notion abc123`"
                )
                return

            batch_id = text

            # Verify batch exists
            batch = BatchService.get_batch(batch_id)
            if not batch:
                client.chat_postMessage(
                    channel=channel_id,
                    text=f"<@{user_id}> ❌ Batch `{batch_id}` not found."
                )
                return

            # Send processing message
            client.chat_postMessage(
                channel=channel_id,
                text=f"<@{user_id}> 📤 Exporting batch `{batch_id}` to Notion..."
            )

            # Export to Notion
            page_url = notion_service.export_batch_to_notion(batch_id, f"User {user_id}")

            if page_url:
                client.chat_postMessage(
                    channel=channel_id,
                    blocks=[
                        {
                            "type": "section",
                            "text": {
                                "type": "mrkdwn",
                                "text": f"<@{user_id}> ✅ Successfully exported batch `{batch_id}` to Notion!"
                            }
                        },
                        {
                            "type": "section",
                            "text": {
                                "type": "mrkdwn",
                                "text": f"*View in Notion:* <{page_url}|Open Page>"
                            }
                        }
                    ],
                    text=f"<@{user_id}> Successfully exported to Notion: {page_url}"
                )
                logger.info(f"✅ Exported batch {batch_id} to Notion: {page_url}")
            else:
                client.chat_postMessage(
                    channel=channel_id,
                    text=f"<@{user_id}> ❌ Failed to export to Notion. Please check the logs."
                )

        except Exception as e:
            logger.error(f"Failed to export to Notion: {e}", exc_info=True)
            client.chat_postMessage(
                channel=channel_id,
                text=f"<@{user_id}> ❌ An error occurred while exporting to Notion."
            )

    @app.command("/history")
    def handle_history(ack, command, client):
        """
        View past processed keyword batches
        Usage: /history [limit]
        """
        ack()

        user_id = command['user_id']
        channel_id = command['channel_id']
        text = command.get('text', '').strip()

        try:
            # Parse limit (default: 20)
            limit = 20
            if text:
                try:
                    limit = int(text)
                    if limit < 1 or limit > 50:
                        limit = 20
                except ValueError:
                    pass

            # Get user's batches
            from app.database import db
            result = db.table('batches')\
                .select('*')\
                .eq('user_id', user_id)\
                .order('created_at', desc=True)\
                .limit(limit)\
                .execute()

            batches = result.data if result.data else []

            if not batches:
                client.chat_postMessage(
                    channel=channel_id,
                    text=f"<@{user_id}> No batches found. Use `/process-keywords` to get started!"
                )
                return

            # Build history message
            message = slack_formatter.create_history_message(batches, user_id)
            client.chat_postMessage(
                channel=channel_id,
                **message
            )

            logger.info(f"✅ Displayed history for user {user_id} ({len(batches)} batches)")

        except Exception as e:
            logger.error(f"Failed to display history: {e}", exc_info=True)
            client.chat_postMessage(
                channel=channel_id,
                text=f"<@{user_id}> ❌ Failed to retrieve history. Please try again."
            )