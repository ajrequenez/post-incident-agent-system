"""Slack integration tool for collecting incident-related communications."""

import os
import asyncio
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta

from tools.base_tool import BaseCommunicationTool


class SlackTool(BaseCommunicationTool):
    """Slack integration for incident investigation using Slack API."""

    # Incident-related keywords to search for
    INCIDENT_KEYWORDS = [
        'error', 'down', 'failed', 'failure', 'issue', 'problem',
        'incident', 'outage', 'alert', 'critical', 'degraded',
        'timeout', 'unavailable', 'broken', 'crash', 'bug',
        'sev1', 'sev2', 'p1', 'p2'
    ]

    # Rate limiting: Slack allows ~1 request per second for most methods
    # We'll use 3 requests per second as documented
    RATE_LIMIT_DELAY = 0.34  # ~3 requests per second

    def __init__(
        self,
        token: Optional[str] = None,
        channels: Optional[List[str]] = None
    ):
        """Initialize Slack tool.

        Args:
            token: Slack bot token (xoxb-...)
            channels: List of channel IDs or names to monitor
        """
        self.token = token or os.getenv('SLACK_TOKEN')
        self.channels = channels or self._parse_channels_from_env()
        self.client = None
        self.use_mock = not self.token

        if self.token and not self.use_mock:
            self._init_slack_client()

    def _parse_channels_from_env(self) -> List[str]:
        """Parse channels from environment variable."""
        channels_str = os.getenv('SLACK_CHANNELS', '#incidents,#alerts,#engineering')
        return [ch.strip() for ch in channels_str.split(',')]

    def _init_slack_client(self):
        """Initialize Slack WebClient."""
        try:
            from slack_sdk import WebClient
            from slack_sdk.errors import SlackApiError
            self.client = WebClient(token=self.token)
            self.SlackApiError = SlackApiError
            # Test the connection
            self.client.auth_test()
            self.use_mock = False
        except ImportError:
            print("Warning: slack_sdk not installed. Using mock data. Install with: pip install slack-sdk")
            self.use_mock = True
        except Exception as e:
            print(f"Warning: Slack authentication failed: {e}. Using mock data.")
            self.use_mock = True

    async def fetch_messages(
        self,
        channel: str,
        start_time: datetime,
        end_time: datetime,
        keywords: List[str] = None
    ) -> List[Dict[str, Any]]:
        """Fetch messages from Slack channel.

        Args:
            channel: Channel name (with or without #) or ID
            start_time: Start of time range
            end_time: End of time range
            keywords: Optional keywords to filter messages

        Returns:
            List of formatted message dictionaries
        """
        if self.use_mock:
            return await self._get_mock_slack_data(start_time, end_time, keywords)
        else:
            return await self._fetch_real_messages(channel, start_time, end_time, keywords)

    async def _fetch_real_messages(
        self,
        channel: str,
        start_time: datetime,
        end_time: datetime,
        keywords: List[str] = None
    ) -> List[Dict[str, Any]]:
        """Fetch messages from real Slack API.

        Args:
            channel: Channel name or ID
            start_time: Start timestamp
            end_time: End timestamp
            keywords: Optional keywords to filter

        Returns:
            List of message dictionaries
        """
        messages = []
        search_keywords = keywords or self.INCIDENT_KEYWORDS

        # Convert datetime to Unix timestamps
        start_ts = start_time.timestamp()
        end_ts = end_time.timestamp()

        try:
            # Rate limiting
            await asyncio.sleep(self.RATE_LIMIT_DELAY)

            # Get channel ID if name is provided
            channel_id = await self._resolve_channel_id(channel)
            if not channel_id:
                print(f"Warning: Could not resolve channel: {channel}")
                return []

            # Fetch messages
            result = self.client.conversations_history(
                channel=channel_id,
                oldest=str(start_ts),
                latest=str(end_ts),
                limit=100
            )

            # Process messages
            for msg in result.get('messages', []):
                # Filter by keywords
                text = msg.get('text', '').lower()
                if not any(keyword.lower() in text for keyword in search_keywords):
                    continue

                # Fetch thread replies if exists
                replies = []
                if msg.get('thread_ts'):
                    await asyncio.sleep(self.RATE_LIMIT_DELAY)
                    replies = await self._fetch_thread_replies(channel_id, msg['thread_ts'])

                # Format message
                formatted_msg = await self._format_message(msg, channel, replies)
                messages.append(formatted_msg)

        except Exception as e:
            print(f"Error fetching Slack messages from channel {channel}: {e}")
            return []

        return messages

    async def _resolve_channel_id(self, channel: str) -> Optional[str]:
        """Resolve channel name to ID.

        Args:
            channel: Channel name (with or without #) or ID

        Returns:
            Channel ID or None
        """
        # If already an ID, return it
        if channel.startswith('C'):
            return channel

        # Remove # if present
        channel_name = channel.lstrip('#')

        try:
            # List all channels
            result = self.client.conversations_list(types='public_channel,private_channel')
            for ch in result.get('channels', []):
                if ch.get('name') == channel_name:
                    return ch.get('id')
        except Exception as e:
            print(f"Error resolving channel {channel}: {e}")

        return None

    async def _fetch_thread_replies(
        self,
        channel_id: str,
        thread_ts: str
    ) -> List[Dict[str, Any]]:
        """Fetch replies to a thread.

        Args:
            channel_id: Channel ID
            thread_ts: Thread timestamp

        Returns:
            List of reply messages
        """
        try:
            result = self.client.conversations_replies(
                channel=channel_id,
                ts=thread_ts
            )
            # Skip the parent message (first in the list)
            return result.get('messages', [])[1:]
        except Exception as e:
            print(f"Error fetching thread replies: {e}")
            return []

    async def _format_message(
        self,
        msg: Dict[str, Any],
        channel: str,
        replies: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Format Slack message to standard format.

        Args:
            msg: Raw message from Slack API
            channel: Channel name
            replies: List of reply messages

        Returns:
            Formatted message dictionary
        """
        # Get user name
        user_id = msg.get('user')
        user_name = await self._get_user_name(user_id) if user_id else 'Unknown'

        # Extract timestamp
        timestamp = datetime.fromtimestamp(float(msg['ts'])).isoformat() + 'Z'

        # Extract mentions
        mentions = self._extract_mentions(msg.get('text', ''))

        # Extract channel mentions
        channel_mentions = self._extract_channel_mentions(msg.get('text', ''))

        # Format replies
        formatted_replies = []
        for reply in replies:
            reply_user_id = reply.get('user')
            reply_user = await self._get_user_name(reply_user_id) if reply_user_id else 'Unknown'
            reply_ts = datetime.fromtimestamp(float(reply['ts'])).isoformat() + 'Z'

            formatted_replies.append({
                'user': reply_user,
                'message': reply.get('text', ''),
                'timestamp': reply_ts
            })

        # Extract reactions
        reactions = []
        for reaction in msg.get('reactions', []):
            reactions.append({
                'type': f":{reaction.get('name')}:",
                'count': reaction.get('count', 0)
            })

        # Determine importance based on content
        importance = self._assess_importance(msg.get('text', ''))

        return {
            'timestamp': timestamp,
            'user': user_name,
            'message': msg.get('text', ''),
            'channel': channel,
            'importance': importance,
            'mentions': mentions,
            'reactions': reactions,
            'replies': formatted_replies,
            'attachments': msg.get('files', []),
            'platform': 'slack',
            'message_id': msg.get('ts'),
            'thread_ts': msg.get('thread_ts'),
            'mentioned_users': mentions,
            'mentioned_channels': channel_mentions
        }

    async def _get_user_name(self, user_id: Optional[str]) -> str:
        """Get user name from ID.

        Args:
            user_id: Slack user ID

        Returns:
            User name or 'Unknown'
        """
        if not user_id:
            return 'Unknown'

        try:
            result = self.client.users_info(user=user_id)
            user = result.get('user', {})
            return user.get('real_name') or user.get('name', 'Unknown')
        except Exception:
            return user_id

    def _extract_mentions(self, text: str) -> List[str]:
        """Extract mentioned users from text.

        Args:
            text: Message text

        Returns:
            List of mentioned user IDs or special mentions
        """
        import re
        mentions = re.findall(r'<@(U[A-Z0-9]+|channel|here|everyone)>', text)
        return mentions

    def _extract_channel_mentions(self, text: str) -> List[str]:
        """Extract mentioned channels from text.

        Args:
            text: Message text

        Returns:
            List of mentioned channel IDs
        """
        import re
        matches = re.findall(r'<#(C[A-Z0-9]+)\|([^>]+)>', text)
        return [channel_id for channel_id, _ in matches]

    def _assess_importance(self, text: str) -> str:
        """Assess message importance based on content.

        Args:
            text: Message text

        Returns:
            Importance level (urgent, high, normal)
        """
        text_lower = text.lower()

        urgent_keywords = ['critical', 'urgent', '🚨', 'p1', 'sev1', '@channel', '@here']
        high_keywords = ['incident', 'outage', 'down', 'error', 'failed', 'p2', 'sev2']

        if any(kw in text_lower for kw in urgent_keywords):
            return 'urgent'
        elif any(kw in text_lower for kw in high_keywords):
            return 'high'
        else:
            return 'normal'

    async def get_channel_members(self, channel: str) -> List[Dict[str, Any]]:
        """Get members of a Slack channel.

        Args:
            channel: Channel name or ID

        Returns:
            List of channel members
        """
        if self.use_mock:
            return [
                {'name': 'Sarah Chen', 'email': 'sarah.chen@company.com', 'role': 'admin'},
                {'name': 'Mike Rodriguez', 'email': 'mike.r@company.com', 'role': 'member'},
                {'name': 'Alex Thompson', 'email': 'alex.t@company.com', 'role': 'member'},
                {'name': 'Emily Watson', 'email': 'emily.w@company.com', 'role': 'member'}
            ]

        try:
            await asyncio.sleep(self.RATE_LIMIT_DELAY)
            channel_id = await self._resolve_channel_id(channel)
            if not channel_id:
                return []

            result = self.client.conversations_members(channel=channel_id)
            members = []

            for user_id in result.get('members', []):
                await asyncio.sleep(self.RATE_LIMIT_DELAY)
                user_name = await self._get_user_name(user_id)
                members.append({
                    'id': user_id,
                    'name': user_name
                })

            return members
        except Exception as e:
            print(f"Error fetching channel members: {e}")
            return []

    async def get_thread_context(self, message_id: str, channel: str) -> List[Dict[str, Any]]:
        """Get full thread context for a message.

        Args:
            message_id: Message timestamp (thread_ts)
            channel: Channel name or ID

        Returns:
            List of messages in thread
        """
        if self.use_mock:
            # Return mock thread data
            return [
                {
                    'user': 'Sarah Chen',
                    'message': 'Initial message in thread',
                    'timestamp': datetime.now().isoformat() + 'Z'
                },
                {
                    'user': 'Mike Rodriguez',
                    'message': 'Reply to thread',
                    'timestamp': (datetime.now() + timedelta(minutes=1)).isoformat() + 'Z'
                }
            ]

        try:
            await asyncio.sleep(self.RATE_LIMIT_DELAY)
            channel_id = await self._resolve_channel_id(channel)
            if not channel_id:
                return []

            replies = await self._fetch_thread_replies(channel_id, message_id)

            formatted_replies = []
            for reply in replies:
                user_id = reply.get('user')
                user_name = await self._get_user_name(user_id) if user_id else 'Unknown'
                timestamp = datetime.fromtimestamp(float(reply['ts'])).isoformat() + 'Z'

                formatted_replies.append({
                    'user': user_name,
                    'message': reply.get('text', ''),
                    'timestamp': timestamp
                })

            return formatted_replies

        except Exception as e:
            print(f"Error fetching thread context: {e}")
            return []

    async def _get_mock_slack_data(
        self,
        start_time: datetime,
        end_time: datetime,
        keywords: List[str]
    ) -> List[Dict[str, Any]]:
        """Generate realistic mock Slack messages.

        Args:
            start_time: Start timestamp
            end_time: End timestamp
            keywords: Optional keywords to filter

        Returns:
            List of mock message dictionaries
        """
        start_dt = start_time

        # Generate comprehensive incident timeline matching Teams quality
        messages = []

        # Initial incident report (T+0)
        messages.append({
            'user': 'Sarah Chen',
            'message': '🚨 INCIDENT: Database connection errors spiking. Seeing 500 errors on checkout service. cc @oncall-team',
            'timestamp': start_dt.isoformat() + 'Z',
            'channel': '#incidents',
            'importance': 'urgent',
            'mentions': ['oncall-team'],
            'reactions': [
                {'type': ':eyes:', 'count': 5},
                {'type': ':rotating_light:', 'count': 3}
            ],
            'replies': [
                {
                    'user': 'Mike Rodriguez',
                    'message': 'On it. Checking database connection pool metrics now.',
                    'timestamp': (start_dt + timedelta(minutes=1)).isoformat() + 'Z'
                },
                {
                    'user': 'Alex Thompson',
                    'message': 'Confirmed - connection pool at 98% capacity. DB CPU also spiking to 95%.',
                    'timestamp': (start_dt + timedelta(minutes=3)).isoformat() + 'Z'
                },
                {
                    'user': 'Sarah Chen',
                    'message': 'Created incident ticket INC-2025-001. Escalating to database team.',
                    'timestamp': (start_dt + timedelta(minutes=5)).isoformat() + 'Z'
                }
            ],
            'attachments': [],
            'platform': 'slack',
            'message_id': '1',
            'thread_ts': '1',
            'mentioned_users': ['@oncall-team'],
            'mentioned_channels': []
        })

        # Alert notification (T+2 min)
        messages.append({
            'user': 'AlertBot',
            'message': '⚠️ ALERT: High error rate detected on api-gateway\nError Rate: 15% (threshold: 5%)\nDuration: 2 minutes\nRunbook: https://runbook.example.com/high-errors',
            'timestamp': (start_dt + timedelta(minutes=2)).isoformat() + 'Z',
            'channel': '#alerts',
            'importance': 'urgent',
            'mentions': [],
            'reactions': [],
            'replies': [],
            'attachments': [],
            'platform': 'slack',
            'message_id': '2',
            'thread_ts': '2',
            'mentioned_users': [],
            'mentioned_channels': []
        })

        # Investigation updates (T+10 min)
        messages.append({
            'user': 'Mike Rodriguez',
            'message': 'Database team investigating. Looks like a slow query causing connection pool exhaustion. Query has been running for 15+ minutes.',
            'timestamp': (start_dt + timedelta(minutes=10)).isoformat() + 'Z',
            'channel': '#incidents',
            'importance': 'high',
            'mentions': [],
            'reactions': [
                {'type': ':+1:', 'count': 4}
            ],
            'replies': [
                {
                    'user': 'Database Team',
                    'message': 'Found it - analytics query missing index. Killing query now.',
                    'timestamp': (start_dt + timedelta(minutes=12)).isoformat() + 'Z'
                },
                {
                    'user': 'Database Team',
                    'message': 'Query killed. Connection pool recovering. Adding index to prevent recurrence.',
                    'timestamp': (start_dt + timedelta(minutes=14)).isoformat() + 'Z'
                }
            ],
            'attachments': [],
            'platform': 'slack',
            'message_id': '3',
            'thread_ts': '3',
            'mentioned_users': [],
            'mentioned_channels': ['#engineering']
        })

        # Customer impact discussion (T+15 min)
        messages.append({
            'user': 'Customer Support',
            'message': 'Getting multiple reports of checkout failures. How long until this is resolved?',
            'timestamp': (start_dt + timedelta(minutes=15)).isoformat() + 'Z',
            'channel': '#incidents',
            'importance': 'high',
            'mentions': [],
            'reactions': [],
            'replies': [
                {
                    'user': 'Sarah Chen',
                    'message': 'Database connection pool is recovering now. Should be fully resolved in 2-3 minutes.',
                    'timestamp': (start_dt + timedelta(minutes=16)).isoformat() + 'Z'
                }
            ],
            'attachments': [],
            'platform': 'slack',
            'message_id': '4',
            'thread_ts': '4',
            'mentioned_users': [],
            'mentioned_channels': []
        })

        # Some normal messages mixed in
        messages.append({
            'user': 'Jennifer Lee',
            'message': 'Quick reminder: Team standup in 10 minutes',
            'timestamp': (start_dt + timedelta(minutes=20)).isoformat() + 'Z',
            'channel': '#engineering',
            'importance': 'normal',
            'mentions': [],
            'reactions': [],
            'replies': [],
            'attachments': [],
            'platform': 'slack',
            'message_id': '5',
            'thread_ts': '5',
            'mentioned_users': [],
            'mentioned_channels': []
        })

        # Resolution (T+25 min)
        messages.append({
            'user': 'Mike Rodriguez',
            'message': '✅ RESOLVED: Database connection pool back to normal levels (20% utilization). Error rate dropped to 0%. Index added to prevent future occurrences. Post-mortem scheduled for tomorrow.',
            'timestamp': (start_dt + timedelta(minutes=25)).isoformat() + 'Z',
            'channel': '#incidents',
            'importance': 'high',
            'mentions': [],
            'reactions': [
                {'type': ':white_check_mark:', 'count': 8},
                {'type': ':tada:', 'count': 5},
                {'type': ':clap:', 'count': 4}
            ],
            'replies': [
                {
                    'user': 'Sarah Chen',
                    'message': 'Great work team! Marking incident as resolved.',
                    'timestamp': (start_dt + timedelta(minutes=26)).isoformat() + 'Z'
                },
                {
                    'user': 'Alex Thompson',
                    'message': 'Updated status page. Customers notified of resolution.',
                    'timestamp': (start_dt + timedelta(minutes=27)).isoformat() + 'Z'
                }
            ],
            'attachments': [],
            'platform': 'slack',
            'message_id': '6',
            'thread_ts': '6',
            'mentioned_users': [],
            'mentioned_channels': []
        })

        # Error discussion in engineering channel
        messages.append({
            'user': 'DevOps',
            'message': 'Seeing some weird timeout errors in the logs. Anyone else experiencing this?',
            'timestamp': (start_dt + timedelta(minutes=8)).isoformat() + 'Z',
            'channel': '#engineering',
            'importance': 'normal',
            'mentions': [],
            'reactions': [],
            'replies': [
                {
                    'user': 'Mike Rodriguez',
                    'message': "Yes, related to the database issue we're working on in #incidents",
                    'timestamp': (start_dt + timedelta(minutes=9)).isoformat() + 'Z'
                }
            ],
            'attachments': [],
            'platform': 'slack',
            'message_id': '7',
            'thread_ts': '7',
            'mentioned_users': [],
            'mentioned_channels': ['#incidents']
        })

        # Additional context message (T+5 min)
        messages.append({
            'user': 'Alex Thompson',
            'message': 'Metrics show database query latency increased 10x in the last 5 minutes. P99 latency now at 5000ms.',
            'timestamp': (start_dt + timedelta(minutes=5)).isoformat() + 'Z',
            'channel': '#incidents',
            'importance': 'high',
            'mentions': [],
            'reactions': [
                {'type': ':chart_with_upwards_trend:', 'count': 2}
            ],
            'replies': [],
            'attachments': [],
            'platform': 'slack',
            'message_id': '8',
            'thread_ts': '8',
            'mentioned_users': [],
            'mentioned_channels': []
        })

        # Filter by keywords if provided
        if keywords:
            search_keywords = keywords
        else:
            search_keywords = self.INCIDENT_KEYWORDS

        filtered_messages = []
        for msg in messages:
            # Check message content
            if any(kw.lower() in msg['message'].lower() for kw in search_keywords):
                filtered_messages.append(msg)
                continue

            # Check replies
            for reply in msg.get('replies', []):
                if any(kw.lower() in reply['message'].lower() for kw in search_keywords):
                    filtered_messages.append(msg)
                    break

        return filtered_messages

    def get_tool_name(self) -> str:
        """Return the name of this communication tool.

        Returns:
            'Slack'
        """
        return 'Slack'
