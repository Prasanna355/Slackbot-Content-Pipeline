# # import os
# # from slack_bolt import App
# # from slack_bolt.adapter.socket_mode import SocketModeHandler
# # from dotenv import load_dotenv

# # # Load environment variables from .env file
# # load_dotenv('.env')

# # # Initializes your app with your bot token and socket mode handler
# # app = App(token=os.environ.get("SLACK_BOT_TOKEN"))


# # # Test handler for "hello" messages
# # @app.message("hello")
# # def handle_hello(message, say, logger):
# #     user_id = message['user']
# #     say(f"Hello <@{user_id}>! 👋 I'm working!")


# # # Main message handler for all other messages
# # @app.message(".*")
# # def message_handler(message, say, logger):
# #     # Skip if message is just "hello" (already handled above)
# #     if message['text'].lower().strip() == "hello":
# #         return
    
# #     # Hardcoded response
# #     user_message = message['text']
# #     response = f"You said: '{user_message}'. This is a hardcoded response for testing! 🤖"
    
# #     say(response)


# # # Start your app
# # if __name__ == "__main__":
# #     SocketModeHandler(app, os.environ["SLACK_APP_TOKEN"]).start()


# import os
# from slack_bolt import App
# from slack_bolt.adapter.socket_mode import SocketModeHandler
# from dotenv import load_dotenv

# # Load environment variables from .env file
# load_dotenv('.env')

# # Initializes your app with your bot token and socket mode handler
# app = App(token=os.environ.get("SLACK_BOT_TOKEN"))


# # Handle app mentions (when someone @mentions the bot)
# @app.event("app_mention")
# def handle_app_mention_events(event, say, logger):
#     logger.info(event)
#     user_id = event['user']
#     text = event['text']
#     say(f"Hi <@{user_id}>! You mentioned me and said: {text}")


# # Test handler for "hello" messages
# @app.message("hello")
# def handle_hello(message, say, logger):
#     user_id = message['user']
#     say(f"Hello <@{user_id}>! 👋 I'm working!")


# # Main message handler for all other messages
# @app.message(".*")
# def message_handler(message, say, logger):
#     # Skip if message is just "hello" (already handled above)
#     if message['text'].lower().strip() == "hello":
#         return
    
#     # Hardcoded response
#     user_message = message['text']
#     response = f"You said: '{user_message}'. This is a hardcoded response for testing! 🤖"
    
#     say(response)


# # Start your app
# if __name__ == "__main__":
#     SocketModeHandler(app, os.environ["SLACK_APP_TOKEN"]).start()

import os
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler
from dotenv import load_dotenv
import logging

# Import handlers
from app.handlers.commands import register_command_handlers
from app.handlers.modals import register_modal_handlers
from app.handlers.messages import register_message_handlers
from app.handlers.actions import register_action_handlers

# Load environment variables
load_dotenv('.env')

# Configure logging with correlation IDs
from app.utils.logging_config import setup_logging, set_correlation_id
from app.config import settings

setup_logging(
    level="INFO" if settings.APP_ENV == "production" else "DEBUG",
    structured=settings.APP_ENV == "production"
)
logger = logging.getLogger(__name__)

# Initialize Slack app
app = App(token=os.environ.get("SLACK_BOT_TOKEN"))

# Register all handlers
logger.info("🔧 Registering handlers...")
register_command_handlers(app)
register_modal_handlers(app)
register_message_handlers(app)
register_action_handlers(app)
logger.info("✅ All handlers registered")

# Start the app
if __name__ == "__main__":
    logger.info("🚀 Starting Content Pipeline Slackbot...")
    logger.info("🔌 Using Socket Mode for connection")
    
    try:
        handler = SocketModeHandler(app, os.environ["SLACK_APP_TOKEN"])
        logger.info("✅ Bot is running! Press Ctrl+C to stop.")
        handler.start()
    except KeyboardInterrupt:
        logger.info("👋 Bot stopped by user")
    except Exception as e:
        logger.error(f"❌ Failed to start bot: {e}")