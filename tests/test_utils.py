"""Unit tests for utility modules."""

import sys
import json
import logging
from io import StringIO
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.logger import setup_logger, get_logger, StructuredFormatter
from config import Config


def test_structured_formatter():
    """Test JSON log formatting."""
    print("Running test: StructuredFormatter")

    # Create logger with structured formatter
    logger = logging.getLogger('test_formatter')
    logger.setLevel(logging.INFO)

    # Capture log output
    stream = StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(StructuredFormatter())
    logger.addHandler(handler)

    # Log a message
    logger.info("Test message")

    # Parse JSON output
    log_output = stream.getvalue().strip()
    log_data = json.loads(log_output)

    assert 'timestamp' in log_data, "Missing timestamp"
    assert 'level' in log_data, "Missing level"
    assert log_data['level'] == 'INFO', f"Expected INFO, got {log_data['level']}"
    assert 'message' in log_data, "Missing message"
    assert log_data['message'] == 'Test message', "Message mismatch"

    print(f"  ✓ JSON log format: {len(log_data)} fields")
    print("  ✅ StructuredFormatter test passed!\n")


def test_correlated_logger():
    """Test correlation ID logging."""
    print("Running test: CorrelatedLogger")

    correlation_id = 'test-correlation-123'
    agent_name = 'TestAgent'

    # Create correlated logger
    logger = get_logger('test_correlated', correlation_id, agent_name)

    # Capture log output
    stream = StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(StructuredFormatter())
    logger.logger.addHandler(handler)
    logger.logger.setLevel(logging.INFO)

    # Log with extra fields
    logger.info("Test message", extra={
        'extra_fields': {
            'key1': 'value1',
            'key2': 123
        }
    })

    # Parse JSON output
    log_output = stream.getvalue().strip()
    log_data = json.loads(log_output)

    assert log_data['correlation_id'] == correlation_id, "Correlation ID mismatch"
    assert log_data['agent_name'] == agent_name, "Agent name mismatch"

    # Extra fields may be nested or at root level depending on formatter
    if 'extra_fields' in log_data:
        assert log_data['extra_fields']['key1'] == 'value1', "Extra field mismatch"
        assert log_data['extra_fields']['key2'] == 123, "Extra field type mismatch"
        print(f"  ✓ Extra fields: {len(log_data['extra_fields'])}")
    elif 'key1' in log_data:
        assert log_data['key1'] == 'value1', "Extra field mismatch"
        assert log_data['key2'] == 123, "Extra field type mismatch"
        print(f"  ✓ Extra fields: at root level")

    print(f"  ✓ Correlation ID: {log_data['correlation_id']}")
    print(f"  ✓ Agent name: {log_data['agent_name']}")
    print("  ✅ CorrelatedLogger test passed!\n")


def test_config_defaults():
    """Test Config default values."""
    print("Running test: Config - Defaults")

    config = Config()

    assert config.log_level == logging.INFO, "Default log level mismatch"
    assert config.orchestrator_name == "Orchestrator", "Orchestrator name mismatch"
    assert config.evidence_collector_name == "EvidenceCollector", "Evidence collector name mismatch"
    assert config.timeline_builder_name == "TimelineBuilder", "Timeline builder name mismatch"
    assert config.root_cause_analyzer_name == "RootCauseAnalyzer", "Root cause analyzer name mismatch"
    assert config.documentation_generator_name == "DocumentationGenerator", "Documentation generator name mismatch"
    assert config.output_dir == ".", "Output dir mismatch"
    assert config.agent_shutdown_timeout == 5.0, "Shutdown timeout mismatch"

    print("  ✓ All default values correct")
    print("  ✅ Config defaults test passed!\n")


def test_config_custom_values():
    """Test Config with custom values."""
    print("Running test: Config - Custom Values")

    config = Config(
        log_level=logging.DEBUG,
        output_dir='/tmp/test',
        agent_shutdown_timeout=10.0
    )

    assert config.log_level == logging.DEBUG, "Custom log level not set"
    assert config.output_dir == '/tmp/test', "Custom output dir not set"
    assert config.agent_shutdown_timeout == 10.0, "Custom timeout not set"

    # Verify other defaults remain
    assert config.orchestrator_name == "Orchestrator", "Default name changed"

    print("  ✓ Custom values applied")
    print("  ✓ Defaults preserved")
    print("  ✅ Config custom values test passed!\n")


def test_config_serialization():
    """Test Config serialization/deserialization."""
    print("Running test: Config - Serialization")

    # Create config with custom values
    config = Config(
        log_level=logging.WARNING,
        output_dir='/custom/path',
        orchestrator_name='CustomOrchestrator'
    )

    # Serialize to dict
    config_dict = config.to_dict()

    assert isinstance(config_dict, dict), "to_dict() should return dict"
    assert 'log_level' in config_dict, "Missing log_level in dict"
    assert 'output_dir' in config_dict, "Missing output_dir in dict"
    assert config_dict['output_dir'] == '/custom/path', "Serialization mismatch"

    print("  ✓ Serialization successful")

    # Deserialize from dict
    config2 = Config.from_dict(config_dict)

    assert config2.log_level == config.log_level, "Deserialized log_level mismatch"
    assert config2.output_dir == config.output_dir, "Deserialized output_dir mismatch"
    assert config2.orchestrator_name == config.orchestrator_name, "Deserialized name mismatch"

    print("  ✓ Deserialization successful")
    print("  ✅ Config serialization test passed!\n")


def main():
    """Run all utility tests."""
    print("="*80)
    print("Utility Modules - Unit Tests")
    print("="*80)
    print()

    try:
        test_structured_formatter()
        test_correlated_logger()
        test_config_defaults()
        test_config_custom_values()
        test_config_serialization()

        print("="*80)
        print("All utility tests passed! ✅")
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
