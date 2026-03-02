"""
Test runner for all tests.
"""

import sys
import pytest
import argparse


def run_tests(test_paths=None, verbose=False, coverage=False):
    """
    Run all tests or specific test paths.

    Args:
        test_paths: List of test paths to run (None for all)
        verbose: Enable verbose output
        coverage: Enable coverage reporting
    """
    # Default arguments
    args = []

    if verbose:
        args.append("-v")

    if coverage:
        args.extend(["--cov=src", "--cov-report=term", "--cov-report=html"])

    # Add test paths if specified
    if test_paths:
        args.extend(test_paths)
    else:
        args.append("tests/")

    # Run pytest
    print(f"Running tests with arguments: {args}")
    result = pytest.main(args)

    if result == 0:
        print("All tests passed!")
    else:
        print(f"Tests failed with exit code: {result}")

    return result


def main():
    """Main entry point for test runner."""
    parser = argparse.ArgumentParser(description="Run tests for Camera Image Processing System")
    parser.add_argument("test_paths", nargs="*", help="Specific test files or directories to run")
    parser.add_argument("-v", "--verbose", action="store_true", help="Enable verbose output")
    parser.add_argument("-c", "--coverage", action="store_true", help="Enable coverage reporting")
    parser.add_argument("-u", "--unit", action="store_true", help="Run only unit tests")
    parser.add_argument("-i", "--integration", action="store_true", help="Run only integration tests")
    parser.add_argument("-m", "--module", help="Run tests for specific module (camera, processing, ui, utils)")

    args = parser.parse_args()

    # Determine test paths
    test_paths = args.test_paths

    if not test_paths:
        if args.module:
            # Run tests for specific module
            module_map = {
                "camera": "tests/test_camera.py",
                "processing": "tests/test_image_processing.py",
                "utils": "tests/test_utils.py",
                "main": "tests/test_main.py",
                "ui": "tests/test_ui.py"
            }
            if args.module in module_map:
                test_paths = [module_map[args.module]]
            else:
                print(f"Unknown module: {args.module}")
                print(f"Available modules: {', '.join(module_map.keys())}")
                return 1
        elif args.unit:
            # Run all unit tests
            test_paths = [
                "tests/test_camera.py",
                "tests/test_image_processing.py",
                "tests/test_utils.py"
            ]
        elif args.integration:
            # Run integration tests
            test_paths = [
                "tests/test_main.py",
                "tests/test_ui.py"
            ]

    # Run tests
    return run_tests(test_paths, args.verbose, args.coverage)


if __name__ == "__main__":
    sys.exit(main())