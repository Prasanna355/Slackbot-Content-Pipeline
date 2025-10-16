"""
Email Service for sending PDF reports via SendGrid
"""

import logging
import os
from typing import Optional
from pathlib import Path
import base64
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail, Attachment, FileContent, FileName, FileType, Disposition
from app.config import settings

logger = logging.getLogger(__name__)


class EmailService:
    """Service for sending emails via SendGrid"""

    def __init__(self):
        self.api_key = settings.SENDGRID_API_KEY
        self.from_email = settings.SENDGRID_FROM_EMAIL
        self.enabled = bool(self.api_key and self.from_email)

        if not self.enabled:
            logger.warning("SendGrid not configured. Email features will be disabled.")
        else:
            logger.info("Email service initialized with SendGrid")

    def send_report_email(
        self,
        to_email: str,
        batch_id: str,
        pdf_path: str,
        user_name: str = "User"
    ) -> bool:
        """
        Send PDF report via email

        Args:
            to_email: Recipient email address
            batch_id: Batch ID
            pdf_path: Path to PDF file
            user_name: Name of user

        Returns:
            True if email sent successfully, False otherwise
        """
        if not self.enabled:
            logger.error("Email service not configured")
            return False

        try:
            # Validate PDF exists
            pdf_file = Path(pdf_path)
            if not pdf_file.exists():
                logger.error(f"PDF file not found: {pdf_path}")
                return False

            # Create email content
            subject = f"Content Strategy Report - Batch {batch_id[:8]}"
            html_content = self._create_email_html(batch_id, user_name)
            plain_content = self._create_email_plain(batch_id, user_name)

            # Create message
            message = Mail(
                from_email=self.from_email,
                to_emails=to_email,
                subject=subject,
                plain_text_content=plain_content,
                html_content=html_content
            )

            # Attach PDF
            with open(pdf_path, 'rb') as f:
                pdf_data = f.read()

            encoded_pdf = base64.b64encode(pdf_data).decode()

            attachment = Attachment(
                FileContent(encoded_pdf),
                FileName(pdf_file.name),
                FileType('application/pdf'),
                Disposition('attachment')
            )
            message.attachment = attachment

            # Send email
            sg = SendGridAPIClient(self.api_key)
            response = sg.send(message)

            if response.status_code in [200, 201, 202]:
                logger.info(f"Email sent successfully to {to_email}")
                return True
            else:
                logger.error(f"Failed to send email. Status: {response.status_code}")
                return False

        except Exception as e:
            logger.error(f"Failed to send email: {e}", exc_info=True)
            return False

    def _create_email_html(self, batch_id: str, user_name: str) -> str:
        """Create HTML email content"""
        return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{
                    font-family: Arial, sans-serif;
                    line-height: 1.6;
                    color: #333;
                }}
                .container {{
                    max-width: 600px;
                    margin: 0 auto;
                    padding: 20px;
                }}
                .header {{
                    background-color: #3498db;
                    color: white;
                    padding: 30px;
                    text-align: center;
                    border-radius: 5px 5px 0 0;
                }}
                .content {{
                    background-color: #f8f9fa;
                    padding: 30px;
                    border-radius: 0 0 5px 5px;
                }}
                .button {{
                    display: inline-block;
                    background-color: #27ae60;
                    color: white;
                    padding: 12px 30px;
                    text-decoration: none;
                    border-radius: 5px;
                    margin-top: 20px;
                }}
                .footer {{
                    text-align: center;
                    margin-top: 30px;
                    color: #7f8c8d;
                    font-size: 12px;
                }}
                code {{
                    background-color: #ecf0f1;
                    padding: 2px 6px;
                    border-radius: 3px;
                    font-family: monospace;
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>Your Content Strategy Report is Ready!</h1>
                </div>
                <div class="content">
                    <p>Hi {user_name},</p>

                    <p>Your comprehensive content strategy report has been generated successfully.</p>

                    <p><strong>Batch ID:</strong> <code>{batch_id}</code></p>

                    <p>The attached PDF contains:</p>
                    <ul>
                        <li>Keyword analysis and clustering</li>
                        <li>AI-generated post ideas for each topic</li>
                        <li>Content outlines with structured sections</li>
                        <li>Top-ranking content research</li>
                    </ul>

                    <p>Use this report to plan your content strategy and create compelling articles.</p>

                    <p style="margin-top: 30px;">
                        <em>Happy content creating!</em>
                    </p>
                </div>
                <div class="footer">
                    <p>Generated by Content Pipeline Slackbot</p>
                    <p>This is an automated email. Please do not reply.</p>
                </div>
            </div>
        </body>
        </html>
        """

    def _create_email_plain(self, batch_id: str, user_name: str) -> str:
        """Create plain text email content"""
        return f"""
Hi {user_name},

Your comprehensive content strategy report has been generated successfully.

Batch ID: {batch_id}

The attached PDF contains:
- Keyword analysis and clustering
- AI-generated post ideas for each topic
- Content outlines with structured sections
- Top-ranking content research

Use this report to plan your content strategy and create compelling articles.

Happy content creating!

---
Generated by Content Pipeline Slackbot
This is an automated email. Please do not reply.
        """

    def get_user_email_from_slack(self, client, user_id: str) -> Optional[str]:
        """
        Retrieve user's email from Slack profile

        Args:
            client: Slack client
            user_id: Slack user ID

        Returns:
            Email address or None
        """
        try:
            response = client.users_info(user=user_id)
            if response["ok"]:
                email = response["user"]["profile"].get("email")
                return email
            return None

        except Exception as e:
            logger.error(f"Failed to get user email from Slack: {e}")
            return None
