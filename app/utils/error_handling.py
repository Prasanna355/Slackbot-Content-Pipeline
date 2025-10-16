import logging
from typing import Optional, Callable, Any
from functools import wraps
from app.config import settings

logger = logging.getLogger(__name__)


class ValidationError(Exception):
    """Custom exception for validation errors"""
    pass


class ProcessingError(Exception):
    """Custom exception for processing errors"""
    pass


class DatabaseError(Exception):
    """Custom exception for database errors"""
    pass


class ExternalAPIError(Exception):
    """Custom exception for external API errors"""
    pass


def validate_keyword_count(count: int) -> None:
    """
    Validate keyword count against limits

    Raises:
        ValidationError: If count exceeds limits
    """
    if count <= 0:
        raise ValidationError("Keyword count must be greater than 0")

    if count > settings.MAX_KEYWORDS_PER_BATCH:
        raise ValidationError(
            f"Keyword count ({count}) exceeds maximum allowed ({settings.MAX_KEYWORDS_PER_BATCH})"
        )


def validate_batch_id(batch_id: str) -> None:
    """
    Validate batch ID format

    Raises:
        ValidationError: If batch_id is invalid
    """
    if not batch_id or not isinstance(batch_id, str):
        raise ValidationError("Batch ID must be a non-empty string")

    # Basic UUID validation
    if len(batch_id) < 8:
        raise ValidationError("Invalid batch ID format")


def validate_user_input(text: str, max_length: int = 10000) -> None:
    """
    Validate user text input

    Raises:
        ValidationError: If input is invalid
    """
    if not text or not isinstance(text, str):
        raise ValidationError("Input must be a non-empty string")

    if len(text) > max_length:
        raise ValidationError(f"Input exceeds maximum length ({max_length} characters)")


def safe_execute(
    func: Callable,
    error_message: str = "Operation failed",
    default_return: Any = None,
    raise_on_error: bool = False
) -> Any:
    """
    Safely execute a function with error handling

    Args:
        func: Function to execute
        error_message: Message to log on error
        default_return: Value to return on error
        raise_on_error: If True, re-raise the exception

    Returns:
        Function result or default_return on error
    """
    try:
        return func()
    except Exception as e:
        logger.error(f"{error_message}: {e}", exc_info=True)

        if raise_on_error:
            raise

        return default_return


def handle_slack_errors(func: Callable) -> Callable:
    """
    Decorator to handle Slack-specific errors gracefully

    Usage:
        @handle_slack_errors
        def my_slack_handler(ack, body, client):
            # handler code
    """

    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except ValidationError as e:
            logger.warning(f"Validation error in {func.__name__}: {e}")
            # Try to send error message to user if client is available
            if 'client' in kwargs and 'body' in kwargs:
                try:
                    client = kwargs['client']
                    user_id = kwargs['body'].get('user', {}).get('id')
                    channel_id = kwargs['body'].get('channel', {}).get('id')

                    if user_id and channel_id:
                        client.chat_postMessage(
                            channel=channel_id,
                            text=f"❌ Validation Error: {str(e)}"
                        )
                except Exception as send_error:
                    logger.error(f"Failed to send error message: {send_error}")
        except ProcessingError as e:
            logger.error(f"Processing error in {func.__name__}: {e}")
            # Notify user of processing error
            if 'client' in kwargs and 'body' in kwargs:
                try:
                    client = kwargs['client']
                    user_id = kwargs['body'].get('user', {}).get('id')
                    channel_id = kwargs['body'].get('channel', {}).get('id')

                    if user_id and channel_id:
                        client.chat_postMessage(
                            channel=channel_id,
                            text=f"❌ Processing Error: Something went wrong. Please try again."
                        )
                except Exception as send_error:
                    logger.error(f"Failed to send error message: {send_error}")
        except Exception as e:
            logger.error(f"Unexpected error in {func.__name__}: {e}", exc_info=True)
            # Generic error notification
            if 'client' in kwargs and 'body' in kwargs:
                try:
                    client = kwargs['client']
                    user_id = kwargs['body'].get('user', {}).get('id')
                    channel_id = kwargs['body'].get('channel', {}).get('id')

                    if user_id and channel_id:
                        client.chat_postMessage(
                            channel=channel_id,
                            text="❌ An unexpected error occurred. Our team has been notified."
                        )
                except Exception as send_error:
                    logger.error(f"Failed to send error message: {send_error}")

    return wrapper


def format_error_for_user(error: Exception) -> str:
    """
    Format an error message for display to users

    Args:
        error: Exception to format

    Returns:
        User-friendly error message
    """
    if isinstance(error, ValidationError):
        return f"❌ Validation Error: {str(error)}"
    elif isinstance(error, ProcessingError):
        return "❌ Processing Error: We couldn't process your request. Please try again."
    elif isinstance(error, DatabaseError):
        return "❌ Database Error: We're having trouble saving your data. Please try again later."
    elif isinstance(error, ExternalAPIError):
        return "❌ External API Error: We're having trouble connecting to external services. Please try again later."
    else:
        return "❌ An unexpected error occurred. Please try again or contact support."


class ErrorContext:
    """
    Context manager for catching and logging errors with context

    Usage:
        with ErrorContext("processing keywords", user_id=user_id):
            # code that might raise errors
    """

    def __init__(self, operation: str, **context):
        self.operation = operation
        self.context = context

    def __enter__(self):
        logger.debug(f"Starting: {self.operation}", extra={'extra_data': self.context})
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            logger.error(
                f"Error in {self.operation}: {exc_val}",
                extra={'extra_data': self.context},
                exc_info=(exc_type, exc_val, exc_tb)
            )
            # Don't suppress the exception
            return False
        else:
            logger.debug(f"Completed: {self.operation}", extra={'extra_data': self.context})
            return True
