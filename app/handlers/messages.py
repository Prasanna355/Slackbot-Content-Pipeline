import logging

logger = logging.getLogger(__name__)

def register_message_handlers(app):
    """Register all message handlers"""
    
    # Handle app mentions
    @app.event("app_mention")
    def handle_app_mention_events(event, say, logger):
        logger.info(f"App mentioned: {event}")
        user_id = event['user']
        text = event.get('text', '')
        
        say(
            f"Hi <@{user_id}>! 👋\n\n"
            f"I help process keywords for content creation!\n\n"
            f"*Available Commands:*\n"
            f"• `/process-keywords` - Start processing keywords\n"
            f"• `/list-batches` - View your recent batches\n"
            f"• `/view-batch <batch_id>` - View details for a specific batch\n"
            f"• `/email-report <batch_id> [email]` - Email PDF report\n\n"
            f"You said: _{text}_"
        )
    
    # Test handler for "hello" messages
    @app.message("hello")
    def handle_hello(message, say, logger):
        user_id = message['user']
        say(
            f"Hello <@{user_id}>! 👋\n\n"
            f"I'm the Content Pipeline Bot. Here's what I can do:\n\n"
            f"*Commands:*\n"
            f"• `/process-keywords` - Process keywords and generate content strategies\n"
            f"• `/list-batches` - View your recent batches\n"
            f"• `/view-batch <batch_id>` - View details for a specific batch\n"
            f"• `/email-report <batch_id> [email]` - Email PDF report to your inbox\n\n"
            f"Use `/process-keywords` to get started!"
        )
    
    # Main message handler for other messages
    @app.message(".*")
    def message_handler(message, say, logger):
        text = message.get('text', '').lower().strip()
        
        # Skip if already handled
        if text == "hello":
            return
        
        user_id = message['user']
        
        # Helpful response
        say(
            f"Hi <@{user_id}>! 👋\n\n"
            f"I'm here to help with keyword processing for content creation.\n\n"
            f"*Available Commands:*\n"
            f"• `/process-keywords` - Start processing keywords\n"
            f"• `/list-batches` - View your recent batches\n"
            f"• `/view-batch <batch_id>` - View batch details\n"
            f"• `/email-report <batch_id> [email]` - Email PDF report\n\n"
            f"Need help? Just mention me or use a command!"
        )