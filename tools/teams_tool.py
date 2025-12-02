"""Microsoft Teams integration tool for collecting incident-related communications."""

import os
import asyncio
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import json
import re

from tools.base_tool import BaseCommunicationTool


class TeamsTool(BaseCommunicationTool):
    """Microsoft Teams integration for incident investigation using Graph API."""

    # Incident-related keywords to search for
    INCIDENT_KEYWORDS = [
        'error', 'down', 'failed', 'failure', 'issue', 'problem',
        'incident', 'outage', 'alert', 'critical', 'degraded',
        'timeout', 'unavailable', 'broken', 'crash', 'bug',
        'sev1', 'sev2', 'p1', 'p2'
    ]

    # Rate limiting: Microsoft Graph allows 130 requests per second per app
    # We'll be conservative with 10 requests per second
    RATE_LIMIT_DELAY = 0.1  # 100ms between requests

    def __init__(
        self,
        tenant_id: Optional[str] = None,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
        team_id: Optional[str] = None,
        channels: Optional[List[str]] = None
    ):
        """Initialize Teams tool.

        Args:
            tenant_id: Azure AD tenant ID
            client_id: Azure AD application (client) ID
            client_secret: Azure AD application secret
            team_id: Microsoft Teams team ID
            channels: List of channel names or IDs to monitor
        """
        self.tenant_id = tenant_id or os.getenv('TEAMS_TENANT_ID')
        self.client_id = client_id or os.getenv('TEAMS_CLIENT_ID')
        self.client_secret = client_secret or os.getenv('TEAMS_CLIENT_SECRET')
        self.team_id = team_id or os.getenv('TEAMS_TEAM_ID')
        self.channels = channels or self._parse_channels_from_env()

        self.base_url = "https://graph.microsoft.com/v1.0"
        self.access_token = None
        self.use_mock = not (self.tenant_id and self.client_id and self.client_secret)

        if not self.use_mock:
            self._init_graph_client()

    def _parse_channels_from_env(self) -> List[str]:
        """Parse channels from environment variable."""
        channels_str = os.getenv('TEAMS_CHANNELS', 'Incidents,Alerts,Engineering')
        return [ch.strip() for ch in channels_str.split(',')]

    def _init_graph_client(self):
        """Initialize Microsoft Graph API client with authentication."""
        try:
            import httpx
            self.httpx = httpx
            # Test authentication by getting token
            asyncio.run(self._get_access_token())
            self.use_mock = False
        except ImportError:
            print("Warning: httpx not installed. Using mock data. Install with: pip install httpx")
            self.use_mock = True
        except Exception as e:
            print(f"Warning: Teams authentication failed: {e}. Using mock data.")
            self.use_mock = True

    async def _get_access_token(self) -> str:
        """Get access token using client credentials flow.

        Returns:
            Access token for Microsoft Graph API
        """
        if self.access_token:
            return self.access_token

        url = f"https://login.microsoftonline.com/{self.tenant_id}/oauth2/v2.0/token"
        data = {
            'client_id': self.client_id,
            'client_secret': self.client_secret,
            'scope': 'https://graph.microsoft.com/.default',
            'grant_type': 'client_credentials'
        }

        async with self.httpx.AsyncClient() as client:
            response = await client.post(url, data=data)
            response.raise_for_status()
            result = response.json()
            self.access_token = result['access_token']
            return self.access_token

    async def fetch_messages(
        self,
        channel: str,
        start_time: datetime,
        end_time: datetime,
        keywords: List[str] = None
    ) -> List[Dict[str, Any]]:
        """Fetch messages from Teams channel.

        Args:
            channel: Channel name or ID
            start_time: Start of time range
            end_time: End of time range
            keywords: Optional keywords to filter messages

        Returns:
            List of formatted message dictionaries
        """
        if self.use_mock:
            return await self._get_mock_teams_data(start_time, end_time, keywords)
        else:
            return await self._fetch_real_messages(channel, start_time, end_time, keywords)

    async def _fetch_real_messages(
        self,
        channel: str,
        start_time: datetime,
        end_time: datetime,
        keywords: List[str] = None
    ) -> List[Dict[str, Any]]:
        """Fetch messages from real Teams API.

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

        try:
            # Get access token
            token = await self._get_access_token()
            headers = {
                'Authorization': f'Bearer {token}',
                'Content-Type': 'application/json'
            }

            # Resolve channel ID
            await asyncio.sleep(self.RATE_LIMIT_DELAY)
            channel_id = await self._resolve_channel_id(channel, headers)
            if not channel_id:
                print(f"Warning: Could not resolve channel: {channel}")
                return []

            # Fetch messages from channel
            url = f"{self.base_url}/teams/{self.team_id}/channels/{channel_id}/messages"

            # Graph API doesn't support date filtering directly, so we fetch and filter
            async with self.httpx.AsyncClient() as client:
                await asyncio.sleep(self.RATE_LIMIT_DELAY)
                response = await client.get(url, headers=headers)
                response.raise_for_status()
                data = response.json()

                for msg in data.get('value', []):
                    msg_time = datetime.fromisoformat(msg['createdDateTime'].replace('Z', '+00:00'))

                    # Filter by time range
                    if not (start_time <= msg_time <= end_time):
                        continue

                    # Filter by keywords
                    content = msg.get('body', {}).get('content', '')
                    if not any(kw.lower() in content.lower() for kw in search_keywords):
                        continue

                    # Fetch thread replies if exists
                    replies = []
                    if msg.get('replyToId') is None:  # This is a parent message
                        await asyncio.sleep(self.RATE_LIMIT_DELAY)
                        replies = await self._fetch_thread_replies(
                            channel_id, msg['id'], headers
                        )

                    # Fetch reactions
                    await asyncio.sleep(self.RATE_LIMIT_DELAY)
                    reactions = await self._fetch_reactions(
                        channel_id, msg['id'], headers
                    )

                    # Parse message
                    formatted_msg = await self._format_message(
                        msg, channel, replies, reactions, headers
                    )
                    messages.append(formatted_msg)

        except Exception as e:
            print(f"Error fetching Teams messages from channel {channel}: {e}")
            return []

        return messages

    async def _resolve_channel_id(self, channel: str, headers: Dict[str, str]) -> Optional[str]:
        """Resolve channel name to ID.

        Args:
            channel: Channel name or ID
            headers: HTTP headers with authorization

        Returns:
            Channel ID or None
        """
        # If already an ID, return it
        if channel.startswith('19:'):
            return channel

        try:
            url = f"{self.base_url}/teams/{self.team_id}/channels"
            async with self.httpx.AsyncClient() as client:
                response = await client.get(url, headers=headers)
                response.raise_for_status()
                channels = response.json().get('value', [])

                for ch in channels:
                    if ch.get('displayName', '').lower() == channel.lower():
                        return ch.get('id')
        except Exception as e:
            print(f"Error resolving channel {channel}: {e}")

        return None

    async def _fetch_thread_replies(
        self,
        channel_id: str,
        message_id: str,
        headers: Dict[str, str]
    ) -> List[Dict[str, Any]]:
        """Fetch replies to a message.

        Args:
            channel_id: Channel ID
            message_id: Parent message ID
            headers: HTTP headers

        Returns:
            List of reply messages
        """
        try:
            url = f"{self.base_url}/teams/{self.team_id}/channels/{channel_id}/messages/{message_id}/replies"
            async with self.httpx.AsyncClient() as client:
                response = await client.get(url, headers=headers)
                response.raise_for_status()
                return response.json().get('value', [])
        except Exception as e:
            print(f"Error fetching thread replies: {e}")
            return []

    async def _fetch_reactions(
        self,
        channel_id: str,
        message_id: str,
        headers: Dict[str, str]
    ) -> List[Dict[str, Any]]:
        """Fetch reactions to a message.

        Args:
            channel_id: Channel ID
            message_id: Message ID
            headers: HTTP headers

        Returns:
            List of reactions
        """
        try:
            # Note: Graph API doesn't directly expose reactions on messages
            # This would require parsing them from the message body
            # For now, return empty list
            return []
        except Exception as e:
            print(f"Error fetching reactions: {e}")
            return []

    async def _format_message(
        self,
        msg: Dict[str, Any],
        channel: str,
        replies: List[Dict[str, Any]],
        reactions: List[Dict[str, Any]],
        headers: Dict[str, str]
    ) -> Dict[str, Any]:
        """Format Teams message to standard format.

        Args:
            msg: Raw message from Graph API
            channel: Channel name
            replies: List of reply messages
            reactions: List of reactions
            headers: HTTP headers

        Returns:
            Formatted message dictionary
        """
        # Extract user info
        user_name = msg.get('from', {}).get('user', {}).get('displayName', 'Unknown')
        if not user_name or user_name == 'Unknown':
            user_name = await self._get_user_name(
                msg.get('from', {}).get('user', {}).get('id'),
                headers
            )

        # Parse content (remove HTML tags for plain text)
        content = msg.get('body', {}).get('content', '')
        plain_content = self._strip_html(content)

        # Extract mentions
        mentions = self._extract_mentions(msg)

        # Parse importance
        importance = msg.get('importance', 'normal')

        # Check for adaptive cards or attachments
        attachments = self._parse_attachments(msg)
        adaptive_cards = self._parse_adaptive_cards(msg)

        # Format replies
        formatted_replies = []
        for reply in replies:
            reply_user = reply.get('from', {}).get('user', {}).get('displayName', 'Unknown')
            reply_content = self._strip_html(reply.get('body', {}).get('content', ''))
            formatted_replies.append({
                'user': reply_user,
                'message': reply_content,
                'timestamp': reply.get('createdDateTime', '')
            })

        return {
            'timestamp': msg.get('createdDateTime', ''),
            'user': user_name,
            'message': plain_content,
            'channel': channel,
            'importance': importance,
            'mentions': mentions,
            'reactions': reactions,
            'replies': formatted_replies,
            'attachments': attachments,
            'adaptive_cards': adaptive_cards,
            'platform': 'teams',
            'message_id': msg.get('id'),
            'web_url': msg.get('webUrl')
        }

    async def _get_user_name(self, user_id: Optional[str], headers: Dict[str, str]) -> str:
        """Get user name from ID.

        Args:
            user_id: Teams/Azure AD user ID
            headers: HTTP headers

        Returns:
            User display name
        """
        if not user_id:
            return 'Unknown'

        try:
            url = f"{self.base_url}/users/{user_id}"
            async with self.httpx.AsyncClient() as client:
                await asyncio.sleep(self.RATE_LIMIT_DELAY)
                response = await client.get(url, headers=headers)
                response.raise_for_status()
                user = response.json()
                return user.get('displayName', 'Unknown')
        except Exception:
            return user_id

    async def get_user_presence(self, user_id: str) -> Dict[str, Any]:
        """Get user presence status.

        Args:
            user_id: User ID

        Returns:
            Presence information (availability, activity)
        """
        if self.use_mock:
            return {
                'availability': 'Available',
                'activity': 'Available',
                'user_id': user_id
            }

        try:
            token = await self._get_access_token()
            headers = {'Authorization': f'Bearer {token}'}
            url = f"{self.base_url}/users/{user_id}/presence"

            async with self.httpx.AsyncClient() as client:
                await asyncio.sleep(self.RATE_LIMIT_DELAY)
                response = await client.get(url, headers=headers)
                response.raise_for_status()
                return response.json()
        except Exception as e:
            print(f"Error fetching presence for {user_id}: {e}")
            return {}

    async def get_channel_members(self, channel: str) -> List[Dict[str, Any]]:
        """Get members of a Teams channel.

        Args:
            channel: Channel name or ID

        Returns:
            List of channel members
        """
        if self.use_mock:
            return [
                {'displayName': 'Sarah Chen', 'email': 'sarah.chen@company.com', 'role': 'owner'},
                {'displayName': 'Mike Rodriguez', 'email': 'mike.r@company.com', 'role': 'member'},
                {'displayName': 'Alex Thompson', 'email': 'alex.t@company.com', 'role': 'member'},
                {'displayName': 'Emily Watson', 'email': 'emily.w@company.com', 'role': 'member'}
            ]

        try:
            token = await self._get_access_token()
            headers = {'Authorization': f'Bearer {token}'}

            await asyncio.sleep(self.RATE_LIMIT_DELAY)
            channel_id = await self._resolve_channel_id(channel, headers)
            if not channel_id:
                return []

            url = f"{self.base_url}/teams/{self.team_id}/channels/{channel_id}/members"
            async with self.httpx.AsyncClient() as client:
                await asyncio.sleep(self.RATE_LIMIT_DELAY)
                response = await client.get(url, headers=headers)
                response.raise_for_status()
                return response.json().get('value', [])
        except Exception as e:
            print(f"Error fetching channel members: {e}")
            return []

    async def get_meeting_transcripts(
        self,
        meeting_id: str
    ) -> Optional[Dict[str, Any]]:
        """Get meeting transcript if available.

        Args:
            meeting_id: Teams meeting ID

        Returns:
            Transcript data or None
        """
        if self.use_mock:
            return {
                'meeting_id': meeting_id,
                'transcript': [
                    {
                        'timestamp': '00:02:15',
                        'speaker': 'Sarah Chen',
                        'text': 'We need to investigate the database connection pool issue immediately.'
                    },
                    {
                        'timestamp': '00:03:30',
                        'speaker': 'Mike Rodriguez',
                        'text': 'I\'ll check the connection pool metrics and slow query logs.'
                    },
                    {
                        'timestamp': '00:05:45',
                        'speaker': 'Alex Thompson',
                        'text': 'Found it - there\'s a query running for over 15 minutes without an index.'
                    }
                ],
                'duration': '00:12:30',
                'participants': ['Sarah Chen', 'Mike Rodriguez', 'Alex Thompson']
            }

        try:
            token = await self._get_access_token()
            headers = {'Authorization': f'Bearer {token}'}

            # Note: Transcripts API requires special permissions and may not be available
            url = f"{self.base_url}/users/me/onlineMeetings/{meeting_id}/transcripts"
            async with self.httpx.AsyncClient() as client:
                await asyncio.sleep(self.RATE_LIMIT_DELAY)
                response = await client.get(url, headers=headers)
                response.raise_for_status()
                return response.json()
        except Exception as e:
            print(f"Error fetching meeting transcript: {e}")
            return None

    def _strip_html(self, html: str) -> str:
        """Strip HTML tags from content.

        Args:
            html: HTML content

        Returns:
            Plain text
        """
        # Remove HTML tags
        text = re.sub(r'<[^>]+>', '', html)
        # Decode HTML entities
        text = text.replace('&nbsp;', ' ')
        text = text.replace('&lt;', '<')
        text = text.replace('&gt;', '>')
        text = text.replace('&amp;', '&')
        return text.strip()

    def _extract_mentions(self, msg: Dict[str, Any]) -> List[str]:
        """Extract user mentions from message.

        Args:
            msg: Message dictionary

        Returns:
            List of mentioned user names
        """
        mentions = []
        for mention in msg.get('mentions', []):
            user = mention.get('mentioned', {}).get('user', {})
            name = user.get('displayName', user.get('id', 'Unknown'))
            mentions.append(name)
        return mentions

    def _parse_attachments(self, msg: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Parse file attachments from message.

        Args:
            msg: Message dictionary

        Returns:
            List of attachment metadata
        """
        attachments = []
        for attachment in msg.get('attachments', []):
            attachments.append({
                'name': attachment.get('name'),
                'contentType': attachment.get('contentType'),
                'contentUrl': attachment.get('contentUrl'),
                'id': attachment.get('id')
            })
        return attachments

    def _parse_adaptive_cards(self, msg: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Parse adaptive cards from message.

        Args:
            msg: Message dictionary

        Returns:
            List of adaptive card data
        """
        cards = []
        for attachment in msg.get('attachments', []):
            if attachment.get('contentType') == 'application/vnd.microsoft.card.adaptive':
                content = attachment.get('content', {})
                cards.append({
                    'type': 'adaptive_card',
                    'title': content.get('body', [{}])[0].get('text', ''),
                    'data': content
                })
        return cards

    async def _get_mock_teams_data(
        self,
        start_time: datetime,
        end_time: datetime,
        keywords: List[str]
    ) -> List[Dict[str, Any]]:
        """Generate realistic mock Teams data for demos.

        Args:
            start_time: Start timestamp
            end_time: End timestamp
            keywords: Optional keywords to filter

        Returns:
            List of mock message dictionaries
        """
        start_dt = start_time

        # Generate comprehensive incident timeline matching Slack quality
        messages = []

        # Initial incident report (T+0) with @channel mention
        messages.append({
            'timestamp': start_dt.isoformat() + 'Z',
            'user': 'Sarah Chen',
            'message': '🚨 INCIDENT ALERT: Elevated response times detected on API Gateway. Customer reports of 502 errors increasing. @channel',
            'channel': 'Incidents',
            'importance': 'urgent',
            'mentions': ['channel'],
            'reactions': [
                {'type': '👀', 'count': 5},
                {'type': '🚨', 'count': 3}
            ],
            'replies': [
                {
                    'user': 'Mike Rodriguez',
                    'message': 'Acknowledged. Checking infrastructure metrics and database health now.',
                    'timestamp': (start_dt + timedelta(minutes=1)).isoformat() + 'Z'
                },
                {
                    'user': 'Alex Thompson',
                    'message': 'Database CPU at 95%. Connection pool showing 98% utilization. Investigating slow queries.',
                    'timestamp': (start_dt + timedelta(minutes=3)).isoformat() + 'Z'
                },
                {
                    'user': 'Sarah Chen',
                    'message': 'Created incident ticket INC-2025-001. Severity: P1. Escalating to database engineering team.',
                    'timestamp': (start_dt + timedelta(minutes=5)).isoformat() + 'Z'
                }
            ],
            'attachments': [],
            'adaptive_cards': [],
            'platform': 'teams',
            'message_id': 'msg_001',
            'web_url': 'https://teams.microsoft.com/l/message/...'
        })

        # Alert notification (T+2 min) with adaptive card
        messages.append({
            'timestamp': (start_dt + timedelta(minutes=2)).isoformat() + 'Z',
            'user': 'MonitoringBot',
            'message': 'CRITICAL ALERT: High Error Rate Detected',
            'channel': 'Alerts',
            'importance': 'urgent',
            'mentions': [],
            'reactions': [],
            'replies': [],
            'attachments': [],
            'adaptive_cards': [
                {
                    'type': 'adaptive_card',
                    'title': 'API Gateway Error Rate Alert',
                    'data': {
                        'service': 'api-gateway',
                        'error_rate': '15%',
                        'threshold': '5%',
                        'duration': '2 minutes',
                        'runbook': 'https://runbook.company.com/high-errors'
                    }
                }
            ],
            'platform': 'teams',
            'message_id': 'msg_002',
            'web_url': 'https://teams.microsoft.com/l/message/...'
        })

        # Investigation progress (T+10 min)
        messages.append({
            'timestamp': (start_dt + timedelta(minutes=10)).isoformat() + 'Z',
            'user': 'Mike Rodriguez',
            'message': 'UPDATE: Database team identified slow query causing connection pool exhaustion. Query running 15+ minutes without proper indexing.',
            'channel': 'Incidents',
            'importance': 'high',
            'mentions': [],
            'reactions': [
                {'type': '👍', 'count': 4}
            ],
            'replies': [
                {
                    'user': 'Database Team',
                    'message': 'Analytics query on orders table missing composite index. Killing query and adding index now.',
                    'timestamp': (start_dt + timedelta(minutes=12)).isoformat() + 'Z'
                },
                {
                    'user': 'Database Team',
                    'message': 'Query terminated. Connection pool recovering. Index creation in progress - ETA 2 minutes.',
                    'timestamp': (start_dt + timedelta(minutes=14)).isoformat() + 'Z'
                }
            ],
            'attachments': [
                {
                    'name': 'slow_query_analysis.png',
                    'contentType': 'image/png',
                    'contentUrl': 'https://graph.microsoft.com/v1.0/...',
                    'id': 'att_001'
                }
            ],
            'adaptive_cards': [],
            'platform': 'teams',
            'message_id': 'msg_003',
            'web_url': 'https://teams.microsoft.com/l/message/...'
        })

        # Customer impact discussion (T+15 min)
        messages.append({
            'timestamp': (start_dt + timedelta(minutes=15)).isoformat() + 'Z',
            'user': 'Customer Support',
            'message': 'Customer reports: 47 tickets about checkout failures in last 10 minutes. ETA on resolution?',
            'channel': 'Incidents',
            'importance': 'high',
            'mentions': ['Sarah Chen', 'Mike Rodriguez'],
            'reactions': [],
            'replies': [
                {
                    'user': 'Sarah Chen',
                    'message': 'Database connection pool recovering now. Full resolution expected within 3-5 minutes. Will update status page.',
                    'timestamp': (start_dt + timedelta(minutes=16)).isoformat() + 'Z'
                },
                {
                    'user': 'Customer Support',
                    'message': 'Thanks! Preparing customer communication now.',
                    'timestamp': (start_dt + timedelta(minutes=17)).isoformat() + 'Z'
                }
            ],
            'attachments': [],
            'adaptive_cards': [],
            'platform': 'teams',
            'message_id': 'msg_004',
            'web_url': 'https://teams.microsoft.com/l/message/...'
        })

        # Meeting scheduled (T+18 min)
        messages.append({
            'timestamp': (start_dt + timedelta(minutes=18)).isoformat() + 'Z',
            'user': 'Sarah Chen',
            'message': 'Emergency bridge call started for incident coordination.',
            'channel': 'Incidents',
            'importance': 'normal',
            'mentions': [],
            'reactions': [],
            'replies': [],
            'attachments': [],
            'adaptive_cards': [
                {
                    'type': 'adaptive_card',
                    'title': 'Incident Response Bridge',
                    'data': {
                        'meeting_link': 'https://teams.microsoft.com/l/meetup-join/...',
                        'meeting_id': 'meet_inc_001',
                        'participants': 6,
                        'started': (start_dt + timedelta(minutes=18)).isoformat() + 'Z'
                    }
                }
            ],
            'platform': 'teams',
            'message_id': 'msg_005',
            'web_url': 'https://teams.microsoft.com/l/message/...'
        })

        # Some normal messages in engineering channel
        messages.append({
            'timestamp': (start_dt + timedelta(minutes=20)).isoformat() + 'Z',
            'user': 'Jennifer Lee',
            'message': 'Reminder: Sprint planning tomorrow at 10 AM',
            'channel': 'Engineering',
            'importance': 'normal',
            'mentions': [],
            'reactions': [],
            'replies': [],
            'attachments': [],
            'adaptive_cards': [],
            'platform': 'teams',
            'message_id': 'msg_006',
            'web_url': 'https://teams.microsoft.com/l/message/...'
        })

        # Resolution message (T+25 min)
        messages.append({
            'timestamp': (start_dt + timedelta(minutes=25)).isoformat() + 'Z',
            'user': 'Mike Rodriguez',
            'message': '✅ RESOLVED: Database connection pool back to normal (18% utilization). Error rate: 0%. Index successfully created. Monitoring for 15 minutes before closing incident.',
            'channel': 'Incidents',
            'importance': 'high',
            'mentions': [],
            'reactions': [
                {'type': '✅', 'count': 8},
                {'type': '🎉', 'count': 5},
                {'type': '👏', 'count': 4}
            ],
            'replies': [
                {
                    'user': 'Sarah Chen',
                    'message': 'Excellent work team! Post-mortem scheduled for tomorrow 2 PM. I\'ll send calendar invite.',
                    'timestamp': (start_dt + timedelta(minutes=26)).isoformat() + 'Z'
                },
                {
                    'user': 'Alex Thompson',
                    'message': 'Status page updated. Customer communication sent. All systems green.',
                    'timestamp': (start_dt + timedelta(minutes=27)).isoformat() + 'Z'
                },
                {
                    'user': 'Database Team',
                    'message': 'Adding monitoring for similar slow queries to prevent recurrence.',
                    'timestamp': (start_dt + timedelta(minutes=28)).isoformat() + 'Z'
                }
            ],
            'attachments': [],
            'adaptive_cards': [],
            'platform': 'teams',
            'message_id': 'msg_007',
            'web_url': 'https://teams.microsoft.com/l/message/...'
        })

        # Engineering channel discussion (T+8 min)
        messages.append({
            'timestamp': (start_dt + timedelta(minutes=8)).isoformat() + 'Z',
            'user': 'DevOps Engineer',
            'message': 'Seeing timeout errors in application logs. Is this related to current incident?',
            'channel': 'Engineering',
            'importance': 'normal',
            'mentions': [],
            'reactions': [],
            'replies': [
                {
                    'user': 'Mike Rodriguez',
                    'message': 'Yes - database connection pool issue being investigated in #Incidents channel.',
                    'timestamp': (start_dt + timedelta(minutes=9)).isoformat() + 'Z'
                },
                {
                    'user': 'DevOps Engineer',
                    'message': 'Thanks! Monitoring the thread.',
                    'timestamp': (start_dt + timedelta(minutes=9, seconds=30)).isoformat() + 'Z'
                }
            ],
            'attachments': [],
            'adaptive_cards': [],
            'platform': 'teams',
            'message_id': 'msg_008',
            'web_url': 'https://teams.microsoft.com/l/message/...'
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
            'Microsoft Teams'
        """
        return 'Microsoft Teams'

    async def get_thread_context(self, message_id: str, channel: str) -> List[Dict[str, Any]]:
        """Get full thread context for a message.

        Args:
            message_id: Message ID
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
            token = await self._get_access_token()
            headers = {'Authorization': f'Bearer {token}'}

            await asyncio.sleep(self.RATE_LIMIT_DELAY)
            channel_id = await self._resolve_channel_id(channel, headers)
            if not channel_id:
                return []

            replies = await self._fetch_thread_replies(channel_id, message_id, headers)

            formatted_replies = []
            for reply in replies:
                formatted_replies.append({
                    'user': reply.get('from', {}).get('user', {}).get('displayName', 'Unknown'),
                    'message': self._strip_html(reply.get('body', {}).get('content', '')),
                    'timestamp': reply.get('createdDateTime', '')
                })

            return formatted_replies

        except Exception as e:
            print(f"Error fetching thread context: {e}")
            return []
