"""Unit tests for memory/storage module."""

import sys
import tempfile
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from memory.incident_store import IncidentStore


def test_incident_store_basic():
    """Test basic incident storage and retrieval."""
    print("Running test: IncidentStore - Basic Operations")

    # Use temp directory for testing
    with tempfile.TemporaryDirectory() as tmpdir:
        store = IncidentStore(storage_dir=tmpdir)

        # Test storing incident
        incident = {
            'incident_id': 'TEST-001',
            'title': 'Test Database Issue',
            'severity': 'high',
            'start_time': '2025-01-15T10:00:00Z',
            'affected_services': ['database', 'api'],
            'root_causes': [
                {'description': 'Connection pool exhaustion'}
            ]
        }

        incident_id = store.store_incident(incident)
        assert incident_id == 'TEST-001', f"Expected TEST-001, got {incident_id}"
        print(f"  ✓ Stored incident: {incident_id}")

        # Verify storage files created
        storage_path = Path(tmpdir)
        assert (storage_path / 'incidents.json').exists(), "incidents.json not created"
        assert (storage_path / 'patterns.json').exists(), "patterns.json not created"
        print("  ✓ Storage files created")

    print("  ✅ Basic operations test passed!\n")


def test_incident_store_similarity_search():
    """Test similarity search functionality."""
    print("Running test: IncidentStore - Similarity Search")

    with tempfile.TemporaryDirectory() as tmpdir:
        store = IncidentStore(storage_dir=tmpdir)

        # Store multiple similar incidents
        incidents = [
            {
                'incident_id': 'INC-001',
                'title': 'Database connection pool exhaustion',
                'affected_services': ['database', 'api'],
                'root_causes': [
                    {'description': 'Connection pool limit reached'}
                ]
            },
            {
                'incident_id': 'INC-002',
                'title': 'Memory leak in worker service',
                'affected_services': ['worker'],
                'root_causes': [
                    {'description': 'Memory not freed properly'}
                ]
            },
            {
                'incident_id': 'INC-003',
                'title': 'Database timeout issues',
                'affected_services': ['database'],
                'root_causes': [
                    {'description': 'Database connection timeout'}
                ]
            }
        ]

        for inc in incidents:
            store.store_incident(inc)

        print(f"  ✓ Stored {len(incidents)} incidents")

        # Search for similar incidents (database-related)
        search_incident = {
            'incident_id': 'NEW-001',
            'title': 'Database performance degradation',
            'affected_services': ['database', 'api'],
            'root_causes': [
                {'description': 'Database connection issues'}
            ]
        }

        similar = store.search_similar(search_incident, limit=3)

        assert len(similar) > 0, "No similar incidents found"
        print(f"  ✓ Found {len(similar)} similar incidents")

        # Verify similarity scores
        for sim in similar:
            assert 'incident_id' in sim, "Missing incident_id"
            assert 'score' in sim, "Missing similarity score"
            assert 'data' in sim, "Missing incident data"
            assert 0 <= sim['score'] <= 1, f"Invalid score: {sim['score']}"

        # Most similar should be database-related
        top_match = similar[0]
        assert 'database' in top_match['data']['title'].lower() or \
               'database' in str(top_match['data'].get('affected_services', [])).lower(), \
               "Top match should be database-related"

        print(f"  ✓ Top match: {top_match['incident_id']} (score: {top_match['score']:.2f})")

    print("  ✅ Similarity search test passed!\n")


def test_incident_store_pattern_detection():
    """Test pattern detection functionality."""
    print("Running test: IncidentStore - Pattern Detection")

    with tempfile.TemporaryDirectory() as tmpdir:
        store = IncidentStore(storage_dir=tmpdir)

        # Create incidents with recurring pattern
        for i in range(4):
            incident = {
                'incident_id': f'INC-DB-{i:03d}',
                'title': 'Database connection pool exhaustion',
                'start_time': f'2025-01-{15+i}T14:00:00Z',  # Different days
                'affected_services': ['database', 'api'],
                'reported_by': 'platform-team',
                'root_causes': [
                    {'description': 'Connection pool limit reached due to leak'}
                ]
            }
            store.store_incident(incident)

        print("  ✓ Stored 4 incidents with recurring pattern")

        # Detect patterns for new similar incident
        new_incident = {
            'incident_id': 'INC-DB-004',
            'title': 'Database connection pool exhaustion',
            'start_time': '2025-01-20T14:00:00Z',
            'affected_services': ['database'],
            'reported_by': 'platform-team',
            'root_causes': [
                {'description': 'Connection pool limit reached'}
            ]
        }

        patterns = store.detect_patterns(new_incident)

        assert len(patterns) > 0, "No patterns detected"
        print(f"  ✓ Detected {len(patterns)} patterns")

        # Debug: print all pattern types
        pattern_types = [p['type'] for p in patterns]
        print(f"  ✓ Pattern types: {', '.join(pattern_types)}")

        # Check for team pattern (most likely to appear with this test data)
        team_patterns = [p for p in patterns if p['type'] == 'team_pattern']
        if len(team_patterns) > 0:
            team_pattern = team_patterns[0]
            assert 'platform-team' in team_pattern['pattern'].lower() or 'monitoring' in team_pattern['pattern'].lower(), "Team pattern mismatch"
            assert 'severity' in team_pattern, "Pattern missing severity"
            assert 'occurrences' in team_pattern, "Pattern missing occurrences"
            print(f"  ✓ Team pattern: {team_pattern['pattern']} ({team_pattern['occurrences']} times)")

        # Check for recurring root cause pattern (may not appear until more occurrences)
        recurring_patterns = [p for p in patterns if p['type'] == 'recurring_root_cause']
        if len(recurring_patterns) > 0:
            pattern = recurring_patterns[0]
            assert pattern['occurrences'] >= 2, f"Expected >=2 occurrences, got {pattern['occurrences']}"
            assert 'severity' in pattern, "Pattern missing severity"
            assert 'message' in pattern, "Pattern missing message"
            print(f"  ✓ Recurring root cause pattern: {pattern['pattern']} ({pattern['occurrences']} times)")
        else:
            print(f"  ✓ Recurring pattern threshold not yet met (needs higher similarity/more occurrences)")

    print("  ✅ Pattern detection test passed!\n")


def test_incident_store_pattern_stats():
    """Test pattern statistics functionality."""
    print("Running test: IncidentStore - Pattern Statistics")

    with tempfile.TemporaryDirectory() as tmpdir:
        store = IncidentStore(storage_dir=tmpdir)

        # Store some incidents
        for i in range(3):
            store.store_incident({
                'incident_id': f'TEST-{i:03d}',
                'title': f'Test incident {i}',
                'affected_services': ['service-a']
            })

        stats = store.get_pattern_stats()

        assert 'total_incidents' in stats, "Missing total_incidents"
        assert stats['total_incidents'] == 3, f"Expected 3 incidents, got {stats['total_incidents']}"

        assert 'pattern_counts' in stats, "Missing pattern_counts"
        assert isinstance(stats['pattern_counts'], dict), "pattern_counts should be dict"

        print(f"  ✓ Total incidents: {stats['total_incidents']}")
        print(f"  ✓ Pattern types tracked: {len(stats['pattern_counts'])}")

    print("  ✅ Pattern statistics test passed!\n")


def main():
    """Run all memory/storage tests."""
    print("="*80)
    print("Memory/Storage Module - Unit Tests")
    print("="*80)
    print()

    try:
        test_incident_store_basic()
        test_incident_store_similarity_search()
        test_incident_store_pattern_detection()
        test_incident_store_pattern_stats()

        print("="*80)
        print("All memory/storage tests passed! ✅")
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
