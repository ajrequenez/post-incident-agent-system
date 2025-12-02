"""Base communication tool interface for Slack, Teams, etc."""

from abc import ABC, abstractmethod
from typing import List, Dict, Any
from datetime import datetime


class BaseCommunicationTool(ABC):
    """Abstract base class for communication platform integrations."""

    @abstractmethod
    async def fetch_messages(
        self,
        channel: str,
        start_time: datetime,
        end_time: datetime,
        keywords: List[str] = None
    ) -> List[Dict[str, Any]]:
        """Fetch messages from a channel.

        Args:
            channel: Channel identifier or name
            start_time: Start of time range
            end_time: End of time range
            keywords: Optional keywords to filter messages

        Returns:
            List of formatted message dictionaries
        """
        pass

    @abstractmethod
    def get_tool_name(self) -> str:
        """Return the name of this communication tool.

        Returns:
            Tool name (e.g., 'Microsoft Teams', 'Slack')
        """
        pass

    def format_messages_for_evidence(self, messages: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Format messages for inclusion in evidence collection.

        Args:
            messages: List of raw message dictionaries

        Returns:
            Formatted evidence dictionary
        """
        return {
            'source': self.get_tool_name(),
            'message_count': len(messages),
            'messages': messages,
            'timeline_events': self._extract_timeline_events(messages)
        }

    def _extract_timeline_events(self, messages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Extract timeline events from messages.

        Args:
            messages: List of message dictionaries

        Returns:
            List of timeline events
        """
        events = []
        for msg in sorted(messages, key=lambda x: x.get('timestamp', '')):
            events.append({
                'timestamp': msg.get('timestamp'),
                'type': f"{self.get_tool_name().lower().replace(' ', '_')}_message",
                'severity': self._assess_message_severity(msg),
                'description': f"[{msg.get('channel', 'unknown')}] {msg.get('user', 'Unknown')}: {msg.get('message', '')[:100]}",
                'source': self.get_tool_name().lower().replace(' ', '_'),
                'metadata': {
                    'channel': msg.get('channel'),
                    'user': msg.get('user'),
                    'importance': msg.get('importance', 'normal'),
                    'mentions': msg.get('mentions', [])
                }
            })
        return events

    def _assess_message_severity(self, message: Dict[str, Any]) -> str:
        """Assess message severity based on content and metadata.

        Args:
            message: Message dictionary

        Returns:
            Severity level (critical, error, warning, info)
        """
        text = message.get('message', '').lower()
        importance = message.get('importance', 'normal').lower()

        # Check importance first
        if importance in ['urgent', 'high']:
            return 'critical'

        # Check content
        critical_keywords = ['critical', 'outage', 'down', '🚨', 'incident', 'p1', 'sev1']
        error_keywords = ['error', 'failed', 'failure', '⚠️', 'alert', 'p2', 'sev2']
        warning_keywords = ['issue', 'problem', 'slow', 'degraded', 'warning']

        if any(kw in text for kw in critical_keywords):
            return 'critical'
        elif any(kw in text for kw in error_keywords):
            return 'error'
        elif any(kw in text for kw in warning_keywords):
            return 'warning'
        else:
            return 'info'
