"""Unit tests for communication tools (Slack and Teams)."""

import asyncio
import sys
from pathlib import Path
from datetime import datetime, timedelta

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from tools.slack_tool import SlackTool
from tools.teams_tool import TeamsTool
from tools.base_tool import BaseCommunicationTool


async def test_slack_tool_mock_data():
    """Test SlackTool with mock data."""
    print("Running test: SlackTool - Mock Data")

    slack = SlackTool()

    # Verify it's using mock data
    assert slack.use_mock, "SlackTool should use mock data when no token is provided"

    # Test fetch_messages
    start_time = datetime.now() - timedelta(hours=1)
    end_time = datetime.now()

    messages = await slack.fetch_messages(
        channel='#incidents',
        start_time=start_time,
        end_time=end_time,
        keywords=['incident', 'error']
    )

    assert len(messages) > 0, "No messages returned"
    assert all('timestamp' in msg for msg in messages), "Messages missing timestamps"
    assert all('user' in msg for msg in messages), "Messages missing user"
    assert all('message' in msg for msg in messages), "Messages missing message content"
    assert all('channel' in msg for msg in messages), "Messages missing channel"
    assert all('platform' in msg for msg in messages), "Messages missing platform"
    assert all(msg['platform'] == 'slack' for msg in messages), "Platform should be 'slack'"

    print(f"  ✓ Generated {len(messages)} Slack messages")

    # Verify incident timeline structure
    has_initial_report = any('🚨' in msg['message'] for msg in messages)
    has_resolution = any('✅' in msg['message'] or 'RESOLVED' in msg['message'] for msg in messages)

    assert has_initial_report, "Missing initial incident report"
    assert has_resolution, "Missing resolution message"

    print("  ✓ Timeline has incident report and resolution")

    # Test message structure
    msg = messages[0]
    assert 'importance' in msg, "Message missing importance"
    assert 'mentions' in msg, "Message missing mentions"
    assert 'reactions' in msg, "Message missing reactions"
    assert 'replies' in msg, "Message missing replies"

    print("  ✓ Message structure validated")

    # Test thread replies
    threaded_msg = next((m for m in messages if len(m.get('replies', [])) > 0), None)
    if threaded_msg:
        assert isinstance(threaded_msg['replies'], list), "Replies should be a list"
        reply = threaded_msg['replies'][0]
        assert 'user' in reply, "Reply missing user"
        assert 'message' in reply, "Reply missing message"
        assert 'timestamp' in reply, "Reply missing timestamp"
        print(f"  ✓ Thread replies validated ({len(threaded_msg['replies'])} replies)")

    print("  ✅ SlackTool mock data test passed!\n")


async def test_teams_tool_mock_data():
    """Test TeamsTool with mock data."""
    print("Running test: TeamsTool - Mock Data")

    teams = TeamsTool()

    # Verify it's using mock data
    assert teams.use_mock, "TeamsTool should use mock data when no credentials provided"

    # Test fetch_messages
    start_time = datetime.now() - timedelta(hours=1)
    end_time = datetime.now()

    messages = await teams.fetch_messages(
        channel='Incidents',
        start_time=start_time,
        end_time=end_time,
        keywords=['incident', 'error']
    )

    assert len(messages) > 0, "No messages returned"
    assert all('timestamp' in msg for msg in messages), "Messages missing timestamps"
    assert all('user' in msg for msg in messages), "Messages missing user"
    assert all('message' in msg for msg in messages), "Messages missing message content"
    assert all('channel' in msg for msg in messages), "Messages missing channel"
    assert all('platform' in msg for msg in messages), "Messages missing platform"
    assert all(msg['platform'] == 'teams' for msg in messages), "Platform should be 'teams'"

    print(f"  ✓ Generated {len(messages)} Teams messages")

    # Verify incident timeline structure
    has_initial_report = any('🚨' in msg['message'] for msg in messages)
    has_resolution = any('✅' in msg['message'] or 'RESOLVED' in msg['message'] for msg in messages)

    assert has_initial_report, "Missing initial incident report"
    assert has_resolution, "Missing resolution message"

    print("  ✓ Timeline has incident report and resolution")

    # Test message structure
    msg = messages[0]
    assert 'importance' in msg, "Message missing importance"
    assert 'mentions' in msg, "Message missing mentions"
    assert 'reactions' in msg, "Message missing reactions"
    assert 'replies' in msg, "Message missing replies"
    assert 'attachments' in msg, "Message missing attachments"
    assert 'adaptive_cards' in msg, "Message missing adaptive_cards"

    print("  ✓ Message structure validated")

    # Test adaptive cards
    card_msg = next((m for m in messages if len(m.get('adaptive_cards', [])) > 0), None)
    if card_msg:
        assert isinstance(card_msg['adaptive_cards'], list), "Adaptive cards should be a list"
        card = card_msg['adaptive_cards'][0]
        assert 'type' in card, "Card missing type"
        assert 'data' in card, "Card missing data"
        print(f"  ✓ Adaptive cards validated ({len(card_msg['adaptive_cards'])} cards)")

    # Test attachments
    attach_msg = next((m for m in messages if len(m.get('attachments', [])) > 0), None)
    if attach_msg:
        assert isinstance(attach_msg['attachments'], list), "Attachments should be a list"
        attachment = attach_msg['attachments'][0]
        assert 'name' in attachment, "Attachment missing name"
        assert 'contentType' in attachment, "Attachment missing contentType"
        print(f"  ✓ Attachments validated ({len(attach_msg['attachments'])} attachments)")

    print("  ✅ TeamsTool mock data test passed!\n")


async def test_slack_tool_methods():
    """Test SlackTool additional methods."""
    print("Running test: SlackTool - Additional Methods")

    slack = SlackTool()

    # Test get_tool_name
    assert slack.get_tool_name() == 'Slack', "Tool name should be 'Slack'"
    print("  ✓ get_tool_name() returns 'Slack'")

    # Test get_channel_members
    members = await slack.get_channel_members('#incidents')
    assert len(members) > 0, "No channel members returned"
    assert all('name' in m for m in members), "Members missing name"
    print(f"  ✓ get_channel_members() returned {len(members)} members")

    # Test get_thread_context
    thread = await slack.get_thread_context('1234567890.123456', '#incidents')
    assert isinstance(thread, list), "Thread context should be a list"
    print(f"  ✓ get_thread_context() returned {len(thread)} messages")

    print("  ✅ SlackTool methods test passed!\n")


async def test_teams_tool_methods():
    """Test TeamsTool additional methods."""
    print("Running test: TeamsTool - Additional Methods")

    teams = TeamsTool()

    # Test get_tool_name
    assert teams.get_tool_name() == 'Microsoft Teams', "Tool name should be 'Microsoft Teams'"
    print("  ✓ get_tool_name() returns 'Microsoft Teams'")

    # Test get_channel_members
    members = await teams.get_channel_members('Incidents')
    assert len(members) > 0, "No channel members returned"
    assert all('displayName' in m or 'name' in m for m in members), "Members missing displayName/name"
    print(f"  ✓ get_channel_members() returned {len(members)} members")

    # Test get_thread_context
    thread = await teams.get_thread_context('msg_001', 'Incidents')
    assert isinstance(thread, list), "Thread context should be a list"
    print(f"  ✓ get_thread_context() returned {len(thread)} messages")

    # Test get_user_presence
    presence = await teams.get_user_presence('user123')
    assert 'availability' in presence, "Presence missing availability"
    print(f"  ✓ get_user_presence() returned: {presence['availability']}")

    # Test get_meeting_transcripts
    transcript = await teams.get_meeting_transcripts('meet_inc_001')
    assert transcript is not None, "No transcript returned"
    assert 'transcript' in transcript, "Transcript missing transcript data"
    print(f"  ✓ get_meeting_transcripts() returned transcript")

    print("  ✅ TeamsTool methods test passed!\n")


async def test_base_tool_interface():
    """Test BaseCommunicationTool interface consistency."""
    print("Running test: BaseCommunicationTool Interface")

    slack = SlackTool()
    teams = TeamsTool()

    # Verify both inherit from BaseCommunicationTool
    assert isinstance(slack, BaseCommunicationTool), "SlackTool should inherit from BaseCommunicationTool"
    assert isinstance(teams, BaseCommunicationTool), "TeamsTool should inherit from BaseCommunicationTool"
    print("  ✓ Both tools inherit from BaseCommunicationTool")

    # Verify both implement required methods
    start_time = datetime.now() - timedelta(hours=1)
    end_time = datetime.now()

    slack_messages = await slack.fetch_messages('#test', start_time, end_time)
    teams_messages = await teams.fetch_messages('Test', start_time, end_time)

    # Both should return lists
    assert isinstance(slack_messages, list), "fetch_messages should return list"
    assert isinstance(teams_messages, list), "fetch_messages should return list"
    print("  ✓ Both tools implement fetch_messages()")

    # Verify get_tool_name returns different values
    assert slack.get_tool_name() != teams.get_tool_name(), "Tools should have different names"
    print("  ✓ Both tools implement get_tool_name()")

    # Test format_messages_for_evidence (inherited method)
    slack_evidence = slack.format_messages_for_evidence(slack_messages)
    teams_evidence = teams.format_messages_for_evidence(teams_messages)

    assert 'source' in slack_evidence, "Evidence missing source"
    assert 'message_count' in slack_evidence, "Evidence missing message_count"
    assert 'messages' in slack_evidence, "Evidence missing messages"
    assert 'timeline_events' in slack_evidence, "Evidence missing timeline_events"

    assert slack_evidence['source'] == 'Slack', "Slack evidence source incorrect"
    assert teams_evidence['source'] == 'Microsoft Teams', "Teams evidence source incorrect"

    print("  ✓ format_messages_for_evidence() works for both tools")

    print("  ✅ BaseCommunicationTool interface test passed!\n")


async def test_message_format_consistency():
    """Test that Slack and Teams produce consistent message formats."""
    print("Running test: Message Format Consistency")

    slack = SlackTool()
    teams = TeamsTool()

    start_time = datetime.now() - timedelta(hours=1)
    end_time = datetime.now()

    slack_messages = await slack.fetch_messages('#test', start_time, end_time)
    teams_messages = await teams.fetch_messages('Test', start_time, end_time)

    # Both should have messages
    assert len(slack_messages) > 0, "Slack returned no messages"
    assert len(teams_messages) > 0, "Teams returned no messages"

    # Check common fields exist in both
    common_fields = ['timestamp', 'user', 'message', 'channel', 'importance',
                     'mentions', 'reactions', 'replies', 'platform']

    slack_msg = slack_messages[0]
    teams_msg = teams_messages[0]

    for field in common_fields:
        assert field in slack_msg, f"Slack message missing field: {field}"
        assert field in teams_msg, f"Teams message missing field: {field}"

    print(f"  ✓ Both tools have {len(common_fields)} common fields")

    # Verify platform-specific values
    assert slack_msg['platform'] == 'slack', "Slack platform incorrect"
    assert teams_msg['platform'] == 'teams', "Teams platform incorrect"

    print("  ✓ Platform identifiers are correct")

    # Verify importance levels are consistent
    importance_values = ['urgent', 'high', 'normal']
    for msg in slack_messages + teams_messages:
        assert msg['importance'] in importance_values, \
            f"Invalid importance level: {msg['importance']}"

    print("  ✓ Importance levels are consistent")

    print("  ✅ Message format consistency test passed!\n")


async def test_keyword_filtering():
    """Test keyword filtering works correctly."""
    print("Running test: Keyword Filtering")

    slack = SlackTool()
    teams = TeamsTool()

    start_time = datetime.now() - timedelta(hours=1)
    end_time = datetime.now()

    # Test with specific keywords
    keywords = ['database', 'connection']

    slack_messages = await slack.fetch_messages(
        '#incidents',
        start_time,
        end_time,
        keywords=keywords
    )

    teams_messages = await teams.fetch_messages(
        'Incidents',
        start_time,
        end_time,
        keywords=keywords
    )

    # Verify messages contain at least one keyword
    for msg in slack_messages:
        message_text = msg['message'].lower()
        replies_text = ' '.join(r['message'].lower() for r in msg.get('replies', []))
        combined_text = message_text + ' ' + replies_text

        has_keyword = any(kw.lower() in combined_text for kw in keywords)
        assert has_keyword, f"Slack message doesn't contain keywords: {msg['message'][:50]}"

    print(f"  ✓ Slack filtered to {len(slack_messages)} messages with keywords")

    for msg in teams_messages:
        message_text = msg['message'].lower()
        replies_text = ' '.join(r['message'].lower() for r in msg.get('replies', []))
        combined_text = message_text + ' ' + replies_text

        has_keyword = any(kw.lower() in combined_text for kw in keywords)
        assert has_keyword, f"Teams message doesn't contain keywords: {msg['message'][:50]}"

    print(f"  ✓ Teams filtered to {len(teams_messages)} messages with keywords")

    print("  ✅ Keyword filtering test passed!\n")


def main():
    """Run all communication tool tests."""
    print("="*80)
    print("Communication Tools - Unit Tests")
    print("="*80)
    print()

    try:
        # Run async tests
        asyncio.run(test_slack_tool_mock_data())
        asyncio.run(test_teams_tool_mock_data())
        asyncio.run(test_slack_tool_methods())
        asyncio.run(test_teams_tool_methods())
        asyncio.run(test_base_tool_interface())
        asyncio.run(test_message_format_consistency())
        asyncio.run(test_keyword_filtering())

        print("="*80)
        print("All communication tool tests passed! ✅")
        print("="*80)

    except AssertionError as e:
        print(f"\n❌ Test failed: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Test error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
