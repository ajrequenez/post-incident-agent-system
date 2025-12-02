"""Integration tests for the post-incident intelligence system."""

import asyncio
import json
import sys
import uuid
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.orchestrator import OrchestratorAgent
from agents.evidence_collector import EvidenceCollectorAgent
from agents.timeline_builder import TimelineBuilderAgent
from agents.root_cause_analyzer import RootCauseAnalyzerAgent
from agents.learning_agent import LearningAgent
from agents.documentation_generator import DocumentationGeneratorAgent
from tools.mock_data_source import MockDataSource
from utils.logger import setup_logger
from config import Config


async def test_basic_investigation():
    """Test basic investigation workflow."""
    print("Running integration test: Basic Investigation Workflow")

    # Setup
    correlation_id = str(uuid.uuid4())
    setup_logger('test', 20)  # INFO level
    config = Config(output_dir='.')

    # Create test incident data
    incident_data = {
        'incident_id': 'TEST-001',
        'title': 'Test Incident',
        'severity': 'high',
        'status': 'testing',
        'start_time': '2025-01-15T10:00:00Z',
        'end_time': '2025-01-15T11:00:00Z',
        'affected_services': ['test-service']
    }

    # Initialize components
    data_source = MockDataSource()

    # Create agents
    evidence_collector = EvidenceCollectorAgent(
        name='EvidenceCollector',
        correlation_id=correlation_id,
        data_source=data_source
    )

    timeline_builder = TimelineBuilderAgent(
        name='TimelineBuilder',
        correlation_id=correlation_id
    )

    root_cause_analyzer = RootCauseAnalyzerAgent(
        name='RootCauseAnalyzer',
        correlation_id=correlation_id
    )

    learning_agent = LearningAgent(
        name='LearningAgent',
        correlation_id=correlation_id
    )

    documentation_generator = DocumentationGeneratorAgent(
        name='DocumentationGenerator',
        correlation_id=correlation_id,
        output_dir='.'
    )

    orchestrator = OrchestratorAgent(
        name='Orchestrator',
        correlation_id=correlation_id,
        evidence_collector_inbox=evidence_collector.inbox,
        timeline_builder_inbox=timeline_builder.inbox,
        root_cause_analyzer_inbox=root_cause_analyzer.inbox,
        learning_agent_inbox=learning_agent.inbox,
        documentation_generator_inbox=documentation_generator.inbox
    )

    # Wire all agents to use orchestrator as message router
    for agent in [evidence_collector, timeline_builder, root_cause_analyzer,
                  learning_agent, documentation_generator, orchestrator]:
        agent.set_message_router(orchestrator.route_message)

    # Start agents
    tasks = [
        asyncio.create_task(evidence_collector.start()),
        asyncio.create_task(timeline_builder.start()),
        asyncio.create_task(root_cause_analyzer.start()),
        asyncio.create_task(learning_agent.start()),
        asyncio.create_task(documentation_generator.start()),
        asyncio.create_task(orchestrator.start())
    ]

    await asyncio.sleep(0.1)

    # Run investigation
    await orchestrator.start_investigation(incident_data)

    # Wait for completion
    timeout = 10
    start_time = asyncio.get_event_loop().time()
    while not orchestrator.is_complete():
        await asyncio.sleep(0.1)
        if asyncio.get_event_loop().time() - start_time > timeout:
            raise TimeoutError("Investigation did not complete in time")

    # Shutdown agents
    for agent in [evidence_collector, timeline_builder, root_cause_analyzer,
                  learning_agent, documentation_generator]:
        agent.running = False

    await asyncio.sleep(0.2)

    # Verify results
    assert orchestrator.evidence is not None, "Evidence not collected"
    assert orchestrator.timeline is not None, "Timeline not built"
    assert orchestrator.analysis is not None, "Analysis not performed"
    assert orchestrator.report is not None, "Report not generated"

    print("✓ Evidence collection completed")
    print("✓ Timeline building completed")
    print("✓ Root cause analysis completed")
    print("✓ Documentation generation completed")
    print("✓ All phases transitioned correctly")

    # Verify report structure
    assert 'report_metadata' in orchestrator.report
    assert 'incident_summary' in orchestrator.report
    assert 'evidence_summary' in orchestrator.report
    assert 'timeline' in orchestrator.report
    assert 'root_cause_analysis' in orchestrator.report
    assert 'learning_insights' in orchestrator.report
    assert 'recommendations' in orchestrator.report
    assert 'action_items' in orchestrator.report

    print("✓ Report structure validated")
    print("✓ Learning insights included")

    print("\n✅ Integration test passed!\n")

    return True


async def test_message_protocol():
    """Test agent-to-agent message protocol."""
    print("Running integration test: A2A Message Protocol")

    from protocols.a2a_protocol import Message, MessageType, MessageCategory, A2AProtocol

    # Test message creation
    msg = A2AProtocol.create_task_assignment(
        sender='agent1',
        receiver='agent2',
        task_data={'task': 'test'},
        correlation_id='test-123'
    )

    assert msg.msg_type == MessageType.TASK_ASSIGNED
    assert msg.sender == 'agent1'
    assert msg.receiver == 'agent2'
    assert msg.correlation_id == 'test-123'
    assert msg.msg_id is not None
    assert msg.timestamp is not None

    # Test message category
    assert msg.msg_type.get_category() == MessageCategory.REQUEST

    # Test message serialization
    msg_dict = msg.to_dict()
    assert 'msg_id' in msg_dict
    assert 'msg_type' in msg_dict
    assert msg_dict['msg_type'] == 'task_assigned'

    # Test message deserialization
    msg2 = Message.from_dict(msg_dict)
    assert msg2.msg_type == msg.msg_type
    assert msg2.sender == msg.sender

    print("✓ Message creation validated")
    print("✓ Message categorization validated")
    print("✓ Message serialization validated")
    print("✓ Message deserialization validated")

    # Test heartbeat message
    heartbeat = A2AProtocol.create_heartbeat(
        sender='test_agent',
        status='healthy',
        metadata={'tasks_processed': 5}
    )
    assert heartbeat.msg_type == MessageType.HEARTBEAT
    assert heartbeat.payload['status'] == 'healthy'
    assert heartbeat.msg_type.get_category() == MessageCategory.STATUS

    print("✓ Heartbeat message validated")

    # Test error message
    error_msg = A2AProtocol.create_error(
        sender='agent1',
        receiver='agent2',
        error_message='Test error',
        correlation_id='test-456'
    )
    assert error_msg.msg_type == MessageType.ERROR
    assert error_msg.msg_type.get_category() == MessageCategory.ERROR

    print("✓ Error message validated")

    # Test status request/response
    status_req = A2AProtocol.create_status_request(
        sender='orchestrator',
        receiver='agent1'
    )
    assert status_req.msg_type == MessageType.STATUS_REQUEST

    status_resp = A2AProtocol.create_status_response(
        sender='agent1',
        receiver='orchestrator',
        status={'health': 'good'},
        reply_to=status_req.msg_id
    )
    assert status_resp.msg_type == MessageType.STATUS_RESPONSE
    assert status_resp.reply_to == status_req.msg_id

    print("✓ Status request/response validated")

    print("\n✅ A2A Message protocol test passed!\n")

    return True


async def test_orchestrator_a2a_features():
    """Test orchestrator A2A protocol features."""
    print("Running integration test: Orchestrator A2A Features")

    from protocols.a2a_protocol import Message, MessageType

    # Setup
    correlation_id = str(uuid.uuid4())
    setup_logger('test', 30)  # WARNING level

    # Create simple test agents with just inboxes
    from asyncio import Queue
    test_inbox1 = Queue()
    test_inbox2 = Queue()
    test_inbox3 = Queue()

    # Create orchestrator
    orchestrator = OrchestratorAgent(
        name='TestOrchestrator',
        correlation_id=correlation_id,
        evidence_collector_inbox=test_inbox1,
        timeline_builder_inbox=test_inbox2,
        root_cause_analyzer_inbox=test_inbox1,
        learning_agent_inbox=test_inbox3,
        documentation_generator_inbox=test_inbox2
    )

    # Test 1: Message routing
    test_msg = Message(
        msg_type=MessageType.TASK_ASSIGNED,
        sender='TestOrchestrator',
        receiver='EvidenceCollector',
        payload={'test': 'data'},
        correlation_id=correlation_id
    )

    await orchestrator.route_message(test_msg)

    # Verify message was routed
    assert len(orchestrator.get_message_flow_summary()) == 1
    history = orchestrator.get_message_flow_summary()[0]
    assert history['sender'] == 'TestOrchestrator'
    assert history['receiver'] == 'EvidenceCollector'
    assert history['msg_type'] == 'task_assigned'

    print("✓ Message routing validated")

    # Test 2: Dead letter queue
    dead_msg = Message(
        msg_type=MessageType.TASK_ASSIGNED,
        sender='TestOrchestrator',
        receiver='UnknownAgent',  # This agent doesn't exist
        payload={'test': 'data'},
        correlation_id=correlation_id
    )

    await orchestrator.route_message(dead_msg)

    # Verify message went to dead letter queue
    assert len(orchestrator.dead_letter_queue) == 1
    dead_letter = orchestrator.dead_letter_queue[0]
    assert 'Unknown receiver' in dead_letter['reason']

    print("✓ Dead letter queue validated")

    # Test 3: Message history tracking
    assert len(orchestrator.get_message_flow_summary()) == 2  # Both messages tracked

    print("✓ Message history validated")

    # Test 4: Agent status (initially empty until heartbeats arrive)
    status = orchestrator.get_agent_status()
    assert 'agents' in status
    assert 'message_history_count' in status
    assert 'dead_letter_count' in status
    assert status['message_history_count'] == 2
    assert status['dead_letter_count'] == 1

    print("✓ Agent status tracking validated")

    print("\n✅ Orchestrator A2A features test passed!\n")

    return True


async def test_observability_features():
    """Test observability and tracing features."""
    print("Running integration test: Observability Features")

    from observability import SystemTracer

    # Setup
    correlation_id = str(uuid.uuid4())
    setup_logger('test', 30)  # WARNING level
    config = Config(output_dir='.')

    # Create tracer
    tracer = SystemTracer(correlation_id, verbose=False)

    # Create test incident data
    incident_data = {
        'incident_id': 'TEST-OBS-001',
        'title': 'Observability Test Incident',
        'severity': 'high',
        'status': 'testing',
        'start_time': '2025-01-15T10:00:00Z',
        'end_time': '2025-01-15T11:00:00Z',
        'affected_services': ['test-service']
    }

    # Initialize components with tracer
    data_source = MockDataSource()

    # Create agents with tracer
    evidence_collector = EvidenceCollectorAgent(
        name='EvidenceCollector',
        correlation_id=correlation_id,
        data_source=data_source,
        tracer=tracer
    )

    timeline_builder = TimelineBuilderAgent(
        name='TimelineBuilder',
        correlation_id=correlation_id,
        tracer=tracer
    )

    root_cause_analyzer = RootCauseAnalyzerAgent(
        name='RootCauseAnalyzer',
        correlation_id=correlation_id,
        tracer=tracer
    )

    learning_agent = LearningAgent(
        name='LearningAgent',
        correlation_id=correlation_id,
        tracer=tracer
    )

    documentation_generator = DocumentationGeneratorAgent(
        name='DocumentationGenerator',
        correlation_id=correlation_id,
        output_dir='.',
        tracer=tracer
    )

    orchestrator = OrchestratorAgent(
        name='Orchestrator',
        correlation_id=correlation_id,
        evidence_collector_inbox=evidence_collector.inbox,
        timeline_builder_inbox=timeline_builder.inbox,
        root_cause_analyzer_inbox=root_cause_analyzer.inbox,
        learning_agent_inbox=learning_agent.inbox,
        documentation_generator_inbox=documentation_generator.inbox,
        tracer=tracer
    )

    # Wire all agents to use orchestrator as message router
    for agent in [evidence_collector, timeline_builder, root_cause_analyzer,
                  learning_agent, documentation_generator, orchestrator]:
        agent.set_message_router(orchestrator.route_message)

    # Start agents
    tasks = [
        asyncio.create_task(evidence_collector.start()),
        asyncio.create_task(timeline_builder.start()),
        asyncio.create_task(root_cause_analyzer.start()),
        asyncio.create_task(learning_agent.start()),
        asyncio.create_task(documentation_generator.start()),
        asyncio.create_task(orchestrator.start())
    ]

    await asyncio.sleep(0.1)

    # Run investigation
    await orchestrator.start_investigation(incident_data)

    # Wait for completion
    timeout = 10
    start_time = asyncio.get_event_loop().time()
    while not orchestrator.is_complete():
        await asyncio.sleep(0.1)
        if asyncio.get_event_loop().time() - start_time > timeout:
            raise TimeoutError("Investigation did not complete in time")

    # Shutdown agents
    for agent in [evidence_collector, timeline_builder, root_cause_analyzer,
                  learning_agent, documentation_generator]:
        agent.running = False

    await asyncio.sleep(0.2)

    # Verify tracer captured metrics
    snapshot = tracer.get_snapshot()

    # Test 1: Verify all agents were registered
    assert 'agents' in snapshot
    assert len(snapshot['agents']) == 6  # All 6 agents
    assert 'EvidenceCollector' in snapshot['agents']
    assert 'TimelineBuilder' in snapshot['agents']
    assert 'RootCauseAnalyzer' in snapshot['agents']
    assert 'LearningAgent' in snapshot['agents']
    assert 'DocumentationGenerator' in snapshot['agents']
    assert 'Orchestrator' in snapshot['agents']

    print("✓ All agents registered with tracer")

    # Test 2: Verify agent health tracking
    for agent_name, metrics in snapshot['agents'].items():
        assert metrics['health'] in ['running', 'stopped']
        assert 'processed' in metrics
        assert 'queue' in metrics

    print("✓ Agent health tracking validated")

    # Test 3: Verify task processing metrics
    # Each worker agent should have processed exactly 1 task
    assert snapshot['agents']['EvidenceCollector']['processed'] == 1
    assert snapshot['agents']['TimelineBuilder']['processed'] == 1
    assert snapshot['agents']['RootCauseAnalyzer']['processed'] == 1
    assert snapshot['agents']['LearningAgent']['processed'] == 1
    assert snapshot['agents']['DocumentationGenerator']['processed'] == 1

    print("✓ Task processing metrics validated")

    # Test 4: Verify phase tracking
    assert 'phase' in snapshot
    assert snapshot['phase']['current'] == 'COMPLETE'
    assert len(snapshot['phase']['completed']) > 0
    assert 'COLLECTING' in snapshot['phase']['completed']
    assert 'ANALYZING' in snapshot['phase']['completed']

    print("✓ Phase tracking validated")

    # Test 5: Verify message tracking
    assert 'system' in snapshot
    assert snapshot['system']['total_messages'] > 0
    assert snapshot['system']['dead_letters'] == 0  # No dead letters in successful run

    print("✓ Message tracking validated")

    # Test 6: Verify incident tracking
    assert snapshot['incident_id'] == 'TEST-OBS-001'
    assert snapshot['correlation_id'] == correlation_id

    print("✓ Incident tracking validated")

    # Test 7: Verify system metrics
    # Note: memory_mb may be 0 if psutil is not installed
    assert 'memory_mb' in snapshot['system']
    assert 'peak_memory_mb' in snapshot['system']
    assert snapshot['system']['peak_memory_mb'] >= snapshot['system']['memory_mb']

    print("✓ System metrics validated")

    # Test 8: Verify message traces were captured
    assert len(tracer.message_traces) > 0

    print("✓ Message tracing validated")

    print("\n✅ Observability features test passed!\n")

    return True


def main():
    """Run all integration tests."""
    print("="*80)
    print("Post-Incident Intelligence System - Integration Tests")
    print("="*80)
    print()

    try:
        # Run tests
        asyncio.run(test_message_protocol())
        asyncio.run(test_orchestrator_a2a_features())
        asyncio.run(test_basic_investigation())
        asyncio.run(test_observability_features())

        print("="*80)
        print("All tests passed! ✅")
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
