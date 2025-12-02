"""Structured logging setup with correlation IDs."""

import logging
import json
from datetime import datetime
from typing import Any, Dict, Optional


class StructuredFormatter(logging.Formatter):
    """Custom formatter that outputs structured JSON logs."""

    def format(self, record: logging.LogRecord) -> str:
        """Format log record as structured JSON."""
        log_data: Dict[str, Any] = {
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
        }

        # Add correlation ID if present
        if hasattr(record, 'correlation_id'):
            log_data['correlation_id'] = record.correlation_id

        # Add agent name if present
        if hasattr(record, 'agent_name'):
            log_data['agent_name'] = record.agent_name

        # Add any extra fields
        if hasattr(record, 'extra_fields'):
            log_data.update(record.extra_fields)

        # Add exception info if present
        if record.exc_info:
            log_data['exception'] = self.formatException(record.exc_info)

        return json.dumps(log_data)


class CorrelatedLogger(logging.LoggerAdapter):
    """Logger adapter that adds correlation ID to all log messages."""

    def __init__(self, logger: logging.Logger, correlation_id: str, agent_name: Optional[str] = None):
        """Initialize correlated logger.

        Args:
            logger: Base logger instance
            correlation_id: Correlation ID for tracking related events
            agent_name: Name of the agent logging messages
        """
        super().__init__(logger, {})
        self.correlation_id = correlation_id
        self.agent_name = agent_name

    def process(self, msg: str, kwargs: Dict[str, Any]) -> tuple:
        """Process log message to add correlation ID."""
        extra = kwargs.get('extra', {})
        extra['correlation_id'] = self.correlation_id
        if self.agent_name:
            extra['agent_name'] = self.agent_name
        kwargs['extra'] = extra
        return msg, kwargs


def setup_logger(name: str, level: int = logging.INFO) -> logging.Logger:
    """Setup a structured logger.

    Args:
        name: Logger name
        level: Logging level

    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)
    logger.handlers.clear()

    handler = logging.StreamHandler()
    handler.setFormatter(StructuredFormatter())
    logger.addHandler(handler)

    return logger


def get_logger(name: str, correlation_id: str, agent_name: Optional[str] = None) -> CorrelatedLogger:
    """Get a correlated logger instance.

    Args:
        name: Logger name
        correlation_id: Correlation ID for tracking
        agent_name: Optional agent name

    Returns:
        Correlated logger instance
    """
    base_logger = logging.getLogger(name)
    return CorrelatedLogger(base_logger, correlation_id, agent_name)
