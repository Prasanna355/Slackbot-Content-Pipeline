import logging
import json
import sys
from datetime import datetime
from typing import Optional
import uuid
from contextvars import ContextVar

# Context variable to store correlation ID for the current request
correlation_id_var: ContextVar[Optional[str]] = ContextVar('correlation_id', default=None)


class CorrelationIDFilter(logging.Filter):
    """
    Logging filter that adds correlation ID to log records
    """

    def filter(self, record):
        record.correlation_id = correlation_id_var.get() or 'N/A'
        return True


class StructuredFormatter(logging.Formatter):
    """
    Formatter that outputs logs as structured JSON
    """

    def format(self, record):
        log_data = {
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'correlation_id': getattr(record, 'correlation_id', 'N/A'),
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno
        }

        # Add exception info if present
        if record.exc_info:
            log_data['exception'] = self.formatException(record.exc_info)

        # Add extra fields if present
        if hasattr(record, 'extra_data'):
            log_data.update(record.extra_data)

        return json.dumps(log_data)


class StandardFormatter(logging.Formatter):
    """
    Standard readable formatter with correlation ID
    """

    def __init__(self):
        super().__init__(
            fmt='%(asctime)s [%(correlation_id)s] %(levelname)-8s %(name)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )


def setup_logging(
    level: str = "INFO",
    structured: bool = False,
    log_file: Optional[str] = None
):
    """
    Setup application logging with correlation IDs

    Args:
        level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        structured: If True, use JSON structured logging
        log_file: Optional file path to write logs to
    """
    # Convert string level to logging constant
    numeric_level = getattr(logging, level.upper(), logging.INFO)

    # Create formatter
    if structured:
        formatter = StructuredFormatter()
    else:
        formatter = StandardFormatter()

    # Create filter
    correlation_filter = CorrelationIDFilter()

    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(numeric_level)

    # Remove existing handlers
    root_logger.handlers.clear()

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(numeric_level)
    console_handler.setFormatter(formatter)
    console_handler.addFilter(correlation_filter)
    root_logger.addHandler(console_handler)

    # File handler (optional)
    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(numeric_level)
        file_handler.setFormatter(formatter)
        file_handler.addFilter(correlation_filter)
        root_logger.addHandler(file_handler)

    logging.info(f"✅ Logging configured (level={level}, structured={structured})")


def set_correlation_id(correlation_id: Optional[str] = None) -> str:
    """
    Set correlation ID for the current context

    Args:
        correlation_id: Optional correlation ID, generates one if not provided

    Returns:
        The correlation ID that was set
    """
    if correlation_id is None:
        correlation_id = str(uuid.uuid4())[:8]

    correlation_id_var.set(correlation_id)
    return correlation_id


def get_correlation_id() -> Optional[str]:
    """
    Get the current correlation ID
    """
    return correlation_id_var.get()


def clear_correlation_id():
    """
    Clear the correlation ID from current context
    """
    correlation_id_var.set(None)


class CorrelationIDContext:
    """
    Context manager for setting correlation ID for a block of code
    """

    def __init__(self, correlation_id: Optional[str] = None):
        self.correlation_id = correlation_id
        self.previous_id = None

    def __enter__(self):
        self.previous_id = get_correlation_id()
        self.correlation_id = set_correlation_id(self.correlation_id)
        return self.correlation_id

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.previous_id:
            correlation_id_var.set(self.previous_id)
        else:
            clear_correlation_id()


def log_with_extra(logger: logging.Logger, level: str, message: str, **extra_data):
    """
    Log a message with extra structured data

    Args:
        logger: Logger instance
        level: Log level (debug, info, warning, error, critical)
        message: Log message
        **extra_data: Additional key-value pairs to include in log
    """
    log_func = getattr(logger, level.lower())
    log_func(message, extra={'extra_data': extra_data})
