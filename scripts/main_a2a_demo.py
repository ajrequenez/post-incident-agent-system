"""Enhanced A2A Protocol Demonstration with Message Flow Visualization."""

import asyncio
import json
import sys
import os
import uuid
from datetime import datetime
from typing import Dict, Any

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents.orchestrator import OrchestratorAgent
from agents.evidence_collector import EvidenceCollectorAgent
from agents.timeline_builder import TimelineBuilderAgent
from agents.root_cause_analyzer import RootCauseAnalyzerAgent
from agents.documentation_generator import DocumentationGeneratorAgent
from tools.mock_data_source import MockDataSource
from utils.logger import setup_logger
from config import Config
from protocols.a2a_protocol import MessageCategory


class MessageFlowVisualizer:
    """Visualizes message flow between agents."""

    def __init__(self):
        self.messages_displayed = 0
        self.category_symbols = {
            MessageCategory.REQUEST: "→",
            MessageCategory.RESPONSE: "←",
            MessageCategory.ERROR: "✗",
            MessageCategory.STATUS: "♥"
        }
        self.category_colors = {
            MessageCategory.REQUEST: "\033[94m",  # Blue
            MessageCategory.RESPONSE: "\033[92m",  # Green
            MessageCategory.ERROR: "\033[91m",  # Red
            MessageCategory.STATUS: "\033[93m"  # Yellow
        }
        self.reset_color = "\033[0m"

    def format_message(self, msg_info: Dict[str, Any]) -> str:
        """Format a message for display.

        Args:
            msg_info: Message information dictionary

        Returns:
            Formatted message string
        """
        category = MessageCategory(msg_info['category'])
        symbol = self.category_symbols.get(category, "•")
        color = self.category_colors.get(category, "")

        timestamp = msg_info['timestamp'][:19] if len(msg_info['timestamp']) > 19 else msg_info['timestamp']

        return (
            f"{color}[{timestamp}] {symbol} "
            f"{msg_info['sender']:20s} → {msg_info['receiver']:20s} "
            f"| {msg_info['msg_type']:30s}{self.reset_color}"
        )

    def print_message_flow(self, orchestrator: OrchestratorAgent):
        """Print new messages from the orchestrator's history.

        Args:
            orchestrator: Orchestrator agent with message history
        """
        messages = orchestrator.get_message_flow_summary()
        new_messages = messages[self.messages_displayed:]

        for msg in new_messages:
            print(self.format_message(msg))
            self.messages_displayed += 1

    def print_agent_status(self, orchestrator: OrchestratorAgent):
        """Print status of all agents.

        Args:
            orchestrator: Orchestrator agent
        """
        status = orchestrator.get_agent_status()

        print(f"\n{self.category_colors[MessageCategory.STATUS]}╔═══════════════════════════════════════════════════════════════╗")
        print("║                        AGENT STATUS                           ║")
        print("╚═══════════════════════════════════════════════════════════════╝{self.reset_color}\n")

        print(f"Current Phase: {status['current_phase'].upper()}")
        print(f"Messages Routed: {status['message_history_count']}")
        print(f"Dead Letters: {status['dead_letter_count']}\n")

        if status['agents']:
            print("Agent Heartbeats:")
            print("-" * 80)
            for agent_name, heartbeat in status['agents'].items():
                print(f"  {agent_name:25s} | Status: {heartbeat['status']:10s} | "
                      f"Tasks: {heartbeat['tasks_processed']:3d} | "
                      f"Sent: {heartbeat['messages_sent']:3d} | "
                      f"Recv: {heartbeat['messages_received']:3d}")
            print()


async def run_a2a_demonstration(incident_file: str):
    """Run A2A protocol demonstration.

    Args:
        incident_file: Path to incident JSON file
    """
    # Generate correlation ID
    correlation_id = str(uuid.uuid4())

    # Setup logging
    setup_logger('post-incident-intelligence', 30)  # WARNING level to reduce noise

    # Load incident data
    try:
        with open(incident_file, 'r') as f:
            incident_data = json.load(f)
    except FileNotFoundError:
        print(f"Error: Incident file not found: {incident_file}")
        sys.exit(1)

    visualizer = MessageFlowVisualizer()

    print(f"\n{'='*80}")
    print(f"{visualizer.category_colors[MessageCategory.STATUS]}Post-Incident Intelligence System - A2A Protocol Demonstration{visualizer.reset_color}")
    print(f"{'='*80}")
    print(f"Correlation ID: {correlation_id}")
    print(f"Incident ID: {incident_data.get('incident_id', 'unknown')}")
    print(f"Title: {incident_data.get('title', 'N/A')}")
    print(f"{'='*80}\n")

    # Initialize data source
    data_source = MockDataSource()

    # Create all agents
    evidence_collector = EvidenceCollectorAgent(
        name="EvidenceCollector",
        correlation_id=correlation_id,
        data_source=data_source
    )

    timeline_builder = TimelineBuilderAgent(
        name="TimelineBuilder",
        correlation_id=correlation_id
    )

    root_cause_analyzer = RootCauseAnalyzerAgent(
        name="RootCauseAnalyzer",
        correlation_id=correlation_id
    )

    documentation_generator = DocumentationGeneratorAgent(
        name="DocumentationGenerator",
        correlation_id=correlation_id,
        output_dir="."
    )

    orchestrator = OrchestratorAgent(
        name="Orchestrator",
        correlation_id=correlation_id,
        evidence_collector_inbox=evidence_collector.inbox,
        timeline_builder_inbox=timeline_builder.inbox,
        root_cause_analyzer_inbox=root_cause_analyzer.inbox,
        documentation_generator_inbox=documentation_generator.inbox
    )

    # Wire all agents to use orchestrator as message router
    for agent in [evidence_collector, timeline_builder, root_cause_analyzer, documentation_generator, orchestrator]:
        agent.set_message_router(orchestrator.route_message)

    print(f"{visualizer.category_colors[MessageCategory.STATUS]}🚀 Starting all agents...{visualizer.reset_color}\n")

    # Start all agents
    agent_tasks = [
        asyncio.create_task(evidence_collector.start()),
        asyncio.create_task(timeline_builder.start()),
        asyncio.create_task(root_cause_analyzer.start()),
        asyncio.create_task(documentation_generator.start()),
        asyncio.create_task(orchestrator.start())
    ]

    # Give agents time to initialize
    await asyncio.sleep(0.2)

    print(f"{visualizer.category_colors[MessageCategory.STATUS]}📨 MESSAGE FLOW{visualizer.reset_color}")
    print("=" * 80)
    print(f"{'Timestamp':<19} │ {'Sender':<20} │ {'Receiver':<20} │ {'Message Type':<30}")
    print("=" * 80 + "\n")

    # Start the investigation
    await orchestrator.start_investigation(incident_data)

    # Monitor progress and display message flow
    last_phase = None
    while not orchestrator.is_complete():
        await asyncio.sleep(0.3)

        # Display new messages
        visualizer.print_message_flow(orchestrator)

        # Show phase transitions
        if orchestrator.current_phase != last_phase:
            last_phase = orchestrator.current_phase
            print(f"\n{visualizer.category_colors[MessageCategory.STATUS]}*** PHASE TRANSITION: {last_phase.value.upper()} ***{visualizer.reset_color}\n")

    # Final message flow display
    visualizer.print_message_flow(orchestrator)

    print(f"\n{visualizer.category_colors[MessageCategory.RESPONSE]}✓ Investigation Complete!{visualizer.reset_color}\n")

    # Display agent status
    visualizer.print_agent_status(orchestrator)

    # Display summary
    print(f"{visualizer.category_colors[MessageCategory.STATUS]}╔═══════════════════════════════════════════════════════════════╗")
    print("║                    INVESTIGATION SUMMARY                       ║")
    print(f"╚═══════════════════════════════════════════════════════════════╝{visualizer.reset_color}\n")

    if orchestrator.report:
        evidence_summary = orchestrator.report.get('evidence_summary', {})
        timeline_summary = orchestrator.report.get('timeline', {})
        rca = orchestrator.report.get('root_cause_analysis', {})

        print(f"Evidence Collected:")
        print(f"  • Logs: {evidence_summary.get('logs_collected', 0)}")
        print(f"  • Metrics: {evidence_summary.get('metrics_collected', 0)}")
        print(f"  • Alerts: {evidence_summary.get('alerts_collected', 0)}")
        print(f"  • Traces: {evidence_summary.get('traces_collected', 0)}\n")

        print(f"Timeline Events: {timeline_summary.get('total_events', 0)}\n")

        print(f"Root Causes Identified: {len(rca.get('root_causes', []))}")
        print(f"Failure Pattern: {rca.get('failure_pattern', 'unknown')}\n")

        recommendations = orchestrator.report.get('recommendations', [])
        print(f"Recommendations ({len(recommendations)}):")
        for i, rec in enumerate(recommendations[:3], 1):
            print(f"  {i}. {rec}")

        report_path = f"incident_report_{incident_data.get('incident_id')}.json"
        print(f"\n{visualizer.category_colors[MessageCategory.RESPONSE]}📄 Full report saved to: {report_path}{visualizer.reset_color}")

    # Shutdown all agents
    print(f"\n{visualizer.category_colors[MessageCategory.STATUS]}🛑 Shutting down agents...{visualizer.reset_color}")
    evidence_collector.running = False
    timeline_builder.running = False
    root_cause_analyzer.running = False
    documentation_generator.running = False
    orchestrator.running = False

    # Wait for all agents to finish
    try:
        await asyncio.wait_for(
            asyncio.gather(*agent_tasks, return_exceptions=True),
            timeout=3.0
        )
    except asyncio.TimeoutError:
        pass

    print(f"\n{'='*80}")
    print(f"{visualizer.category_colors[MessageCategory.RESPONSE]}A2A Protocol Demonstration Complete!{visualizer.reset_color}")
    print(f"{'='*80}\n")


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description='A2A Protocol Demonstration - Post-Incident Intelligence System'
    )
    parser.add_argument(
        '--incident-file',
        type=str,
        default='examples/sample_incident_database.json',
        help='Path to incident JSON file (default: examples/sample_incident_database.json)'
    )

    args = parser.parse_args()

    try:
        asyncio.run(run_a2a_demonstration(args.incident_file))
    except KeyboardInterrupt:
        print("\n\nDemonstration interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\nError: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
