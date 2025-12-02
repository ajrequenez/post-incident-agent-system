"""Run all tests in the test suite."""

import sys
import subprocess
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))


def run_test_file(test_file):
    """Run a single test file.

    Args:
        test_file: Path to test file

    Returns:
        True if tests passed, False otherwise
    """
    print(f"\n{'='*80}")
    print(f"Running {test_file.name}")
    print(f"{'='*80}\n")

    try:
        result = subprocess.run(
            [sys.executable, str(test_file)],
            cwd=Path(__file__).parent.parent,
            capture_output=False,
            text=True
        )
        return result.returncode == 0
    except Exception as e:
        print(f"Error running {test_file}: {e}")
        return False


def main():
    """Run all test files."""
    test_dir = Path(__file__).parent
    test_files = sorted(test_dir.glob("test_*.py"))

    print("="*80)
    print("Running All Tests")
    print("="*80)

    passed = []
    failed = []

    for test_file in test_files:
        if run_test_file(test_file):
            passed.append(test_file.name)
        else:
            failed.append(test_file.name)

    # Summary
    print("\n" + "="*80)
    print("Test Summary")
    print("="*80)
    print(f"Total tests: {len(test_files)}")
    print(f"Passed: {len(passed)}")
    print(f"Failed: {len(failed)}")

    if passed:
        print("\n✅ Passed tests:")
        for name in passed:
            print(f"  - {name}")

    if failed:
        print("\n❌ Failed tests:")
        for name in failed:
            print(f"  - {name}")
        sys.exit(1)

    print("\n✅ All tests passed!")
    print("="*80)


if __name__ == '__main__':
    main()

