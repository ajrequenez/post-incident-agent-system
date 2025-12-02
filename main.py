"""Main entry point for the post-incident intelligence system."""

import asyncio
import argparse
import json
import os
import sys
import uuid
from pathlib import Path

from agents.orchestrator import OrchestratorAgent
from agents.evidence_collector import EvidenceCollectorAgent
from agents.timeline_builder import TimelineBuilderAgent
from agents.root_cause_analyzer import RootCauseAnalyzerAgent
from agents.learning_agent import LearningAgent
from agents.documentation_generator import DocumentationGeneratorAgent
from tools.mock_data_source import MockDataSource
from tools.slack_tool import SlackTool
from tools.metrics_simulator import MetricsSimulator, IncidentPattern, get_pattern_description
from reasoning.llm_analyzer import LLMAnalyzer
from reasoning.llm_factory import LLMFactory
from reasoning.providers.base_provider import LLMConfig, LLMProviderType
from memory.incident_store import IncidentStore
from utils.logger import setup_logger
from config import Config, DEFAULT_CONFIG
from observability import SystemTracer, Dashboard


def load_historical_incidents(incident_store: IncidentStore) -> int:
    """Load historical incidents from JSON files into the incident store.

    Args:
        incident_store: Incident store to load data into

    Returns:
        Number of incidents loaded
    """
    historical_dir = Path("memory/historical_incidents")

    if not historical_dir.exists():
        return 0

    count = 0
    for incident_file in sorted(historical_dir.glob("*.json")):
        try:
            with open(incident_file, 'r') as f:
                incident_data = json.load(f)
            incident_store.store_incident(incident_data)
            count += 1
        except Exception as e:
            print(f"Warning: Failed to load {incident_file.name}: {e}")

    return count


async def run_investigation(incident_file: str, config: Config, collect_slack: bool = False,
                           start_time: str = None, end_time: str = None,
                           simulate_incident: str = None, duration: int = None,
                           use_llm: bool = False, use_ollama: bool = False,
                           prefer_offline: bool = False, model: str = None,
                           report_format: str = "json",
                           verbose: bool = False, dashboard: bool = False):
    """Run the incident investigation system.

    Args:
        incident_file: Path to incident JSON file
        config: System configuration
        collect_slack: Whether to collect Slack communications
        start_time: Optional start time for Slack collection (ISO format)
        end_time: Optional end time for Slack collection (ISO format)
        simulate_incident: Incident pattern to simulate (memory_leak, traffic_spike, database_issue, deploy_failure)
        duration: Duration override for simulated incident in seconds
        use_llm: Whether to use LLM for intelligent analysis
        use_ollama: Whether to use Ollama for offline analysis
        prefer_offline: Prefer offline backends (Ollama) over API calls
        model: Specific Ollama model to use
        report_format: Output format (json, markdown, html, all)
        verbose: Enable verbose trace logging
        dashboard: Show real-time dashboard
    """
    # Generate correlation ID for this investigation
    correlation_id = str(uuid.uuid4())

    # Setup logging
    setup_logger('post-incident-intelligence', config.log_level)

    # Initialize observability tracer
    tracer = SystemTracer(correlation_id, verbose=verbose)

    # Load incident data
    try:
        with open(incident_file, 'r') as f:
            incident_data = json.load(f)
    except FileNotFoundError:
        print(f"Error: Incident file not found: {incident_file}")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON in incident file: {e}")
        sys.exit(1)

    print(f"\n{'='*80}")
    print(f"Post-Incident Intelligence System")
    print(f"{'='*80}")
    print(f"Correlation ID: {correlation_id}")
    print(f"Incident ID: {incident_data.get('incident_id', 'unknown')}")
    print(f"Title: {incident_data.get('title', 'N/A')}")
    print(f"{'='*80}\n")

    # Initialize mock data source
    data_source = MockDataSource()

    # Initialize Slack tool if requested
    slack_tool = None
    if collect_slack:
        print("Initializing Slack integration...")
        slack_tool = SlackTool()
        if slack_tool.use_mock:
            print("  → Using mock Slack data (SLACK_TOKEN not configured)")
        else:
            print("  → Connected to Slack API")

    # Initialize metrics simulator if requested
    metrics_simulator = None
    if simulate_incident:
        try:
            pattern = IncidentPattern(simulate_incident)
            pattern_info = get_pattern_description(pattern)
            print(f"\nInitializing metrics simulator...")
            print(f"  → Pattern: {pattern_info['name']}")
            print(f"  → Description: {pattern_info['description']}")
            print(f"  → Symptoms: {pattern_info['symptoms']}")
            metrics_simulator = MetricsSimulator(pattern=pattern)

            # Override incident duration if specified
            if duration:
                print(f"  → Duration override: {duration} seconds")
                # Adjust incident end time based on duration
                from datetime import datetime, timedelta
                incident_start = datetime.fromisoformat(incident_data['start_time'].replace('Z', '+00:00'))
                new_end = incident_start + timedelta(seconds=duration)
                incident_data['end_time'] = new_end.strftime('%Y-%m-%dT%H:%M:%S') + 'Z'
        except ValueError:
            print(f"Error: Unknown incident pattern '{simulate_incident}'")
            print(f"Valid patterns: memory_leak, traffic_spike, database_issue, deploy_failure, normal")
            sys.exit(1)

    # Initialize LLM analyzer if requested
    llm_analyzer = None
    if use_llm or use_ollama:
        # Determine which backend to use
        if use_ollama or (use_llm and prefer_offline):
            # Use hybrid analyzer with Ollama support
            print("\nInitializing hybrid LLM analyzer...")
            try:
                from reasoning import HybridAnalyzer

                llm_analyzer = HybridAnalyzer(
                    prefer_offline=prefer_offline or use_ollama,
                    enable_claude=use_llm,
                    enable_ollama=use_ollama or prefer_offline
                )

                stats = llm_analyzer.get_stats()
                backends = list(llm_analyzer.backends.keys())

                print(f"  → Initialized with backends: {', '.join(b.value for b in backends)}")
                print(f"  → Fallback chain: {' → '.join(stats['fallback_chain'])}")

                if 'ollama' in stats.get('backends', {}):
                    ollama_stats = stats['backends']['ollama']
                    available = ollama_stats.get('available_models', [])
                    if available:
                        print(f"  → Ollama models available: {', '.join(available)}")
                        if model and model not in available:
                            print(f"  ⚠ Warning: Model '{model}' not found. Available: {', '.join(available)}")
                    else:
                        print("  ⚠ Warning: No Ollama models installed. Run: ollama pull mistral")

            except ImportError as e:
                print(f"  ⚠ Warning: Could not import HybridAnalyzer: {e}")
                print("  → Falling back to standard LLM analyzer")
                llm_analyzer = LLMAnalyzer()
        else:
            # Use standard LLM analyzer with new provider system
            # Check for global LLM provider setting
            llm_provider_type = os.getenv("LLM_PROVIDER", "google").lower()
            llm_model = os.getenv(f"{llm_provider_type.upper()}_MODEL")

            print(f"\nInitializing LLM analyzer ({llm_provider_type})...")

            # Create analyzer with provider type
            llm_analyzer = LLMAnalyzer(
                provider_type=llm_provider_type,
                model=llm_model
            )

            if llm_analyzer.use_mock:
                print(f"  → Using mock LLM responses (no API key configured for {llm_provider_type})")
            else:
                stats = llm_analyzer.get_stats()
                print(f"  → Provider: {stats.get('provider', 'unknown')}")
                print(f"  → Model: {stats.get('model', 'default')}")

    # Initialize incident store and load historical incidents
    print("\nInitializing learning system...")
    incident_store = IncidentStore()
    historical_count = load_historical_incidents(incident_store)
    print(f"  → Loaded {historical_count} historical incidents")
    pattern_stats = incident_store.get_pattern_stats()
    print(f"  → Pattern database initialized with {pattern_stats['total_incidents']} incidents")

    # Create evidence collector LLM provider if configured
    evidence_collector_llm_provider = None
    if use_llm:
        # Check for evidence-collector-specific config from environment
        evidence_llm_config = Config.from_env().evidence_collector_llm
        if evidence_llm_config and evidence_llm_config.enabled:
            print(f"\nInitializing evidence collector LLM ({evidence_llm_config.provider})...")
            evidence_collector_llm_provider = LLMFactory.create_for_agent(
                "evidence_collector",
                Config.from_env()
            )
            if evidence_collector_llm_provider:
                print(f"  → Provider: {evidence_collector_llm_provider.provider_name}")
                print(f"  → Model: {evidence_collector_llm_provider.model}")
        else:
            # Use global LLM provider if no specific config but LLM is enabled
            llm_provider_type = os.getenv("LLM_PROVIDER", "google").lower()
            print(f"\nInitializing evidence collector LLM ({llm_provider_type}, using global config)...")
            evidence_collector_llm_provider = LLMFactory.from_env("evidence_collector")
            if evidence_collector_llm_provider:
                print(f"  → Provider: {evidence_collector_llm_provider.provider_name}")
                print(f"  → Model: {evidence_collector_llm_provider.model}")
            else:
                print(f"  → Using mock LLM (no API key configured)")
                evidence_collector_llm_provider = LLMFactory.create(
                    LLMConfig(provider=LLMProviderType.MOCK)
                )

    # Create all agents (with tracer for observability)
    evidence_collector = EvidenceCollectorAgent(
        name=config.evidence_collector_name,
        correlation_id=correlation_id,
        data_source=data_source,
        slack_tool=slack_tool,
        metrics_simulator=metrics_simulator,
        tracer=tracer,
        llm_provider=evidence_collector_llm_provider
    )

    # Create timeline builder LLM provider if configured
    timeline_builder_llm_provider = None
    if use_llm:
        # Check for timeline-builder-specific config from environment
        timeline_llm_config = Config.from_env().timeline_builder_llm
        if timeline_llm_config and timeline_llm_config.enabled:
            print(f"\nInitializing timeline builder LLM ({timeline_llm_config.provider})...")
            timeline_builder_llm_provider = LLMFactory.create_for_agent(
                "timeline_builder",
                Config.from_env()
            )
            if timeline_builder_llm_provider:
                print(f"  → Provider: {timeline_builder_llm_provider.provider_name}")
                print(f"  → Model: {timeline_builder_llm_provider.model}")
        else:
            # Use global LLM provider if no specific config but LLM is enabled
            llm_provider_type = os.getenv("LLM_PROVIDER", "google").lower()
            print(f"\nInitializing timeline builder LLM ({llm_provider_type}, using global config)...")
            timeline_builder_llm_provider = LLMFactory.from_env("timeline_builder")
            if timeline_builder_llm_provider:
                print(f"  → Provider: {timeline_builder_llm_provider.provider_name}")
                print(f"  → Model: {timeline_builder_llm_provider.model}")
            else:
                print(f"  → Using mock LLM (no API key configured)")
                timeline_builder_llm_provider = LLMFactory.create(
                    LLMConfig(provider=LLMProviderType.MOCK)
                )

    timeline_builder = TimelineBuilderAgent(
        name=config.timeline_builder_name,
        correlation_id=correlation_id,
        tracer=tracer,
        llm_provider=timeline_builder_llm_provider
    )

    root_cause_analyzer = RootCauseAnalyzerAgent(
        name=config.root_cause_analyzer_name,
        correlation_id=correlation_id,
        llm_analyzer=llm_analyzer,
        tracer=tracer
    )

    # Create learning agent LLM provider if configured
    learning_agent_llm_provider = None
    if use_llm:
        # Check for learning-agent-specific config from environment
        learning_llm_config = Config.from_env().learning_agent_llm
        if learning_llm_config and learning_llm_config.enabled:
            print(f"\nInitializing learning agent LLM ({learning_llm_config.provider})...")
            learning_agent_llm_provider = LLMFactory.create_for_agent(
                "learning_agent",
                Config.from_env()
            )
            if learning_agent_llm_provider:
                print(f"  → Provider: {learning_agent_llm_provider.provider_name}")
                print(f"  → Model: {learning_agent_llm_provider.model}")
        else:
            # Use global LLM provider if no specific config but LLM is enabled
            llm_provider_type = os.getenv("LLM_PROVIDER", "google").lower()
            print(f"\nInitializing learning agent LLM ({llm_provider_type}, using global config)...")
            learning_agent_llm_provider = LLMFactory.from_env("learning_agent")
            if learning_agent_llm_provider:
                print(f"  → Provider: {learning_agent_llm_provider.provider_name}")
                print(f"  → Model: {learning_agent_llm_provider.model}")
            else:
                print(f"  → Using mock LLM (no API key configured)")
                learning_agent_llm_provider = LLMFactory.create(
                    LLMConfig(provider=LLMProviderType.MOCK)
                )

    learning_agent = LearningAgent(
        name="LearningAgent",
        correlation_id=correlation_id,
        incident_store=incident_store,
        tracer=tracer,
        llm_provider=learning_agent_llm_provider
    )

    # Create documentation generator LLM provider if configured
    documentation_generator_llm_provider = None
    if use_llm:
        # Check for documentation-generator-specific config from environment
        doc_gen_llm_config = Config.from_env().documentation_generator_llm
        if doc_gen_llm_config and doc_gen_llm_config.enabled:
            print(f"\nInitializing documentation generator LLM ({doc_gen_llm_config.provider})...")
            documentation_generator_llm_provider = LLMFactory.create_for_agent(
                "documentation_generator",
                Config.from_env()
            )
            if documentation_generator_llm_provider:
                print(f"  → Provider: {documentation_generator_llm_provider.provider_name}")
                print(f"  → Model: {documentation_generator_llm_provider.model}")
        else:
            # Use global LLM provider if no specific config but LLM is enabled
            llm_provider_type = os.getenv("LLM_PROVIDER", "google").lower()
            print(f"\nInitializing documentation generator LLM ({llm_provider_type}, using global config)...")
            documentation_generator_llm_provider = LLMFactory.from_env("documentation_generator")
            if documentation_generator_llm_provider:
                print(f"  → Provider: {documentation_generator_llm_provider.provider_name}")
                print(f"  → Model: {documentation_generator_llm_provider.model}")
            else:
                print(f"  → Using mock LLM (no API key configured)")
                documentation_generator_llm_provider = LLMFactory.create(
                    LLMConfig(provider=LLMProviderType.MOCK)
                )

    documentation_generator = DocumentationGeneratorAgent(
        name=config.documentation_generator_name,
        correlation_id=correlation_id,
        output_dir=config.output_dir,
        report_format=report_format,
        tracer=tracer,
        llm_provider=documentation_generator_llm_provider
    )

    orchestrator = OrchestratorAgent(
        name=config.orchestrator_name,
        correlation_id=correlation_id,
        evidence_collector_inbox=evidence_collector.inbox,
        timeline_builder_inbox=timeline_builder.inbox,
        root_cause_analyzer_inbox=root_cause_analyzer.inbox,
        learning_agent_inbox=learning_agent.inbox,
        documentation_generator_inbox=documentation_generator.inbox,
        tracer=tracer
    )

    # Set message router for all agents (A2A protocol)
    for agent in [evidence_collector, timeline_builder, root_cause_analyzer,
                  learning_agent, documentation_generator, orchestrator]:
        agent.set_message_router(orchestrator.route_message)

    # Start all agents
    agent_tasks = [
        asyncio.create_task(evidence_collector.start()),
        asyncio.create_task(timeline_builder.start()),
        asyncio.create_task(root_cause_analyzer.start()),
        asyncio.create_task(learning_agent.start()),
        asyncio.create_task(documentation_generator.start()),
        asyncio.create_task(orchestrator.start())
    ]

    # Give agents time to initialize
    await asyncio.sleep(0.1)

    # Start the investigation
    await orchestrator.start_investigation(incident_data)

    # Wait for investigation to complete (with optional dashboard)
    if dashboard:
        # Real-time dashboard mode
        while not orchestrator.is_complete():
            Dashboard.render(tracer, clear_screen=True)
            await asyncio.sleep(1.0)

        # Final dashboard
        Dashboard.render(tracer, clear_screen=True)
        print("\n" + "="*70)
        print("Investigation complete!")
        print("="*70)
    else:
        # Standard mode
        print("Investigation in progress...\n")
        while not orchestrator.is_complete():
            await asyncio.sleep(0.5)
        print("\nInvestigation complete!")

    # Shutdown all agents
    print("Shutting down agents...")
    evidence_collector.running = False
    timeline_builder.running = False
    root_cause_analyzer.running = False
    learning_agent.running = False
    documentation_generator.running = False

    # Wait for all agents to finish
    try:
        await asyncio.wait_for(
            asyncio.gather(*agent_tasks, return_exceptions=True),
            timeout=config.agent_shutdown_timeout
        )
    except asyncio.TimeoutError:
        print("Warning: Agent shutdown timeout")

    # Print summary
    if orchestrator.report:
        print(f"\n{'='*80}")
        print("Investigation Summary")
        print(f"{'='*80}")
        print(f"Report ID: {orchestrator.report.get('report_metadata', {}).get('report_id')}")
        print(f"Incident: {incident_data.get('incident_id')}")
        print(f"Severity: {incident_data.get('severity')}")

        evidence_summary = orchestrator.report.get('evidence_summary', {})
        print(f"\nEvidence Collected:")
        print(f"  - Logs: {evidence_summary.get('logs_collected', 0)}")
        print(f"  - Metrics: {evidence_summary.get('metrics_collected', 0)}")
        print(f"  - Alerts: {evidence_summary.get('alerts_collected', 0)}")
        print(f"  - Traces: {evidence_summary.get('traces_collected', 0)}")
        if evidence_summary.get('slack_messages_collected', 0) > 0:
            print(f"  - Slack Messages: {evidence_summary.get('slack_messages_collected', 0)}")
        if evidence_summary.get('simulated_metrics_collected', 0) > 0:
            print(f"  - Simulated Metrics: {evidence_summary.get('simulated_metrics_collected', 0)}")
        if evidence_summary.get('anomalies_detected', 0) > 0:
            print(f"  - Anomalies Detected: {evidence_summary.get('anomalies_detected', 0)}")

        timeline_summary = orchestrator.report.get('timeline', {})
        print(f"\nTimeline Events: {timeline_summary.get('total_events', 0)}")

        rca = orchestrator.report.get('root_cause_analysis', {})
        print(f"\nRoot Causes Identified: {len(rca.get('root_causes', []))}")
        print(f"Failure Pattern: {rca.get('failure_pattern', 'unknown')}")

        learning = orchestrator.report.get('learning_insights', {})
        if learning:
            similar_count = len(learning.get('similar_incidents', []))
            patterns_count = len(learning.get('detected_patterns', []))
            measures_count = len(learning.get('preventive_measures', []))

            print(f"\nLearning Insights:")
            print(f"  - Similar Historical Incidents: {similar_count}")
            print(f"  - Patterns Detected: {patterns_count}")
            print(f"  - Preventive Measures: {measures_count}")

            if patterns_count > 0:
                print(f"\n  Detected Patterns:")
                for pattern in learning.get('detected_patterns', [])[:3]:
                    print(f"    • [{pattern.get('severity', 'unknown').upper()}] {pattern.get('message', 'N/A')}")

        recommendations = orchestrator.report.get('recommendations', [])
        print(f"\nRecommendations: {len(recommendations)}")
        for i, rec in enumerate(recommendations[:3], 1):
            print(f"  {i}. {rec}")

        action_items = orchestrator.report.get('action_items', [])
        print(f"\nAction Items: {len(action_items)}")

        print(f"\n{'='*80}")
        print(f"Full report saved to: incident_report_{incident_data.get('incident_id')}.json")
        print(f"{'='*80}\n")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='Post-Incident Intelligence System - Multi-Agent Investigation',
        epilog='''
Examples:
  # Basic investigation
  python3 main.py --incident-file examples/sample_incident_database.json

  # With Ollama (offline)
  python3 main.py --incident-file sample.json --use-ollama

  # With specific Ollama model
  python3 main.py --incident-file sample.json --use-ollama --model mixtral

  # Hybrid mode (prefer offline, fallback to Gemini)
  python3 main.py --incident-file sample.json --use-llm --use-ollama --prefer-offline

  # With metrics simulation and LLM analysis
  python3 main.py --incident-file sample.json --simulate-incident memory_leak --use-ollama

  # Full featured with dashboard
  python3 main.py --incident-file sample.json --use-ollama --verbose --dashboard
        ''',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        '--incident-file',
        type=str,
        required=True,
        help='Path to incident JSON file'
    )
    parser.add_argument(
        '--output-dir',
        type=str,
        default='.',
        help='Output directory for reports (default: current directory)'
    )
    parser.add_argument(
        '--log-level',
        type=str,
        default='INFO',
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
        help='Logging level (default: INFO)'
    )
    parser.add_argument(
        '--collect-slack',
        action='store_true',
        help='Collect Slack communications related to the incident'
    )
    parser.add_argument(
        '--start',
        type=str,
        default=None,
        help='Start time for Slack collection (ISO format: 2024-01-01T10:00:00). Defaults to incident start_time'
    )
    parser.add_argument(
        '--end',
        type=str,
        default=None,
        help='End time for Slack collection (ISO format: 2024-01-01T12:00:00). Defaults to incident end_time'
    )
    parser.add_argument(
        '--simulate-incident',
        type=str,
        default=None,
        choices=['memory_leak', 'traffic_spike', 'database_issue', 'deploy_failure', 'normal'],
        help='Simulate incident with realistic metrics (memory_leak, traffic_spike, database_issue, deploy_failure, normal)'
    )
    parser.add_argument(
        '--duration',
        type=int,
        default=None,
        help='Override incident duration in seconds (only used with --simulate-incident)'
    )
    parser.add_argument(
        '--use-llm',
        action='store_true',
        help='Use LLM API for intelligent root cause analysis (requires LLM API key)'
    )
    parser.add_argument(
        '--use-ollama',
        action='store_true',
        help='Use Ollama for offline LLM analysis (requires Ollama installation)'
    )
    parser.add_argument(
        '--prefer-offline',
        action='store_true',
        help='Prefer offline backends (Ollama) over API calls (use with --use-llm for hybrid mode)'
    )
    parser.add_argument(
        '--model',
        type=str,
        default=None,
        help='Specific Ollama model to use (e.g., mistral, llama2, mixtral)'
    )
    parser.add_argument(
        '--format',
        type=str,
        default='json',
        choices=['json', 'markdown', 'html', 'all'],
        help='Output report format (json, markdown, html, all) (default: json)'
    )
    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Enable verbose trace logging (shows message flow between agents)'
    )
    parser.add_argument(
        '--dashboard',
        action='store_true',
        help='Show real-time dashboard during investigation'
    )

    args = parser.parse_args()

    # Create config
    config = Config(
        log_level=getattr(__import__('logging'), args.log_level),
        output_dir=args.output_dir
    )

    # Run investigation
    try:
        asyncio.run(run_investigation(
            args.incident_file,
            config,
            collect_slack=args.collect_slack,
            start_time=args.start,
            end_time=args.end,
            simulate_incident=args.simulate_incident,
            duration=args.duration,
            use_llm=args.use_llm,
            use_ollama=args.use_ollama,
            prefer_offline=args.prefer_offline,
            model=args.model,
            report_format=args.format,
            verbose=args.verbose,
            dashboard=args.dashboard
        ))
    except KeyboardInterrupt:
        print("\n\nInvestigation interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\nError: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
