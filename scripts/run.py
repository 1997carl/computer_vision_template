#!/usr/bin/env python3
"""
Run script for Camera Image Processing System.
"""

import sys
import os
import argparse
from pathlib import Path


def add_src_to_path():
    """Add src directory to Python path."""
    src_dir = Path(__file__).parent.parent / "src"
    if src_dir.exists():
        sys.path.insert(0, str(src_dir))
    else:
        print(f"Error: Source directory not found: {src_dir}")
        sys.exit(1)


def check_dependencies():
    """Check if required dependencies are installed."""
    required_packages = [
        ("cv2", "opencv-python"),
        ("pygame", "pygame"),
        ("numpy", "numpy"),
        ("yaml", "PyYAML"),
    ]

    missing_packages = []
    for import_name, package_name in required_packages:
        try:
            __import__(import_name)
        except ImportError:
            missing_packages.append(package_name)

    if missing_packages:
        print("Error: Missing required packages:")
        for package in missing_packages:
            print(f"  - {package}")
        print("\nInstall missing packages with:")
        print(f"  pip install {' '.join(missing_packages)}")
        return False

    return True


def check_camera():
    """Check if camera is available."""
    try:
        import cv2
        # Try to open default camera
        cap = cv2.VideoCapture(0)
        if cap.isOpened():
            cap.release()
            print("Camera check: OK")
            return True
        else:
            print("Warning: Could not open default camera.")
            print("Make sure a camera is connected and not in use by another application.")
            return False
    except Exception as e:
        print(f"Error checking camera: {e}")
        return False


def run_application(config_path, debug_mode, no_ui):
    """Run the main application."""
    try:
        from main import main as app_main

        # Prepare arguments
        args = []
        if config_path:
            args.append(config_path)

        # Set environment variables for debugging
        if debug_mode:
            os.environ["DEBUG_MODE"] = "1"
            os.environ["PYTHONASYNCIODEBUG"] = "1"

        if no_ui:
            os.environ["NO_UI"] = "1"
            print("Running in no-UI mode (console only)")

        # Save original argv and run
        original_argv = sys.argv
        sys.argv = ["main.py"] + args

        try:
            exit_code = app_main()
            return exit_code
        finally:
            sys.argv = original_argv

    except ImportError as e:
        print(f"Error importing application: {e}")
        print("Make sure you have installed the project dependencies.")
        return 1
    except Exception as e:
        print(f"Error running application: {e}")
        return 1


def list_cameras():
    """List available cameras."""
    try:
        import cv2
        print("Checking available cameras...")

        # Try to detect cameras
        available_cameras = []
        for i in range(10):  # Check first 10 indices
            cap = cv2.VideoCapture(i)
            if cap.isOpened():
                width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                fps = cap.get(cv2.CAP_PROP_FPS)
                available_cameras.append((i, width, height, fps))
                cap.release()
            else:
                cap.release()

        if available_cameras:
            print(f"Found {len(available_cameras)} camera(s):")
            for cam_id, width, height, fps in available_cameras:
                print(f"  Camera {cam_id}: {width}x{height} @ {fps:.1f}fps")
        else:
            print("No cameras found.")

        return len(available_cameras) > 0

    except Exception as e:
        print(f"Error listing cameras: {e}")
        return False


def check_config(config_path):
    """Check configuration file."""
    config_file = Path(config_path)
    if not config_file.exists():
        print(f"Error: Config file not found: {config_path}")
        print("Creating default config...")
        try:
            from utils.config_loader import ConfigManager
            config = ConfigManager(str(config_file))
            config.save()
            print(f"Default config created at: {config_path}")
            return True
        except Exception as e:
            print(f"Error creating default config: {e}")
            return False
    return True


def print_help():
    """Print extended help information."""
    print("\nCamera Image Processing System - Help")
    print("="*60)
    print("\nAvailable commands:")
    print("  python scripts/run.py               # Run with default config")
    print("  python scripts/run.py --config path # Run with custom config")
    print("  python scripts/run.py --list-cams   # List available cameras")
    print("  python scripts/run.py --debug       # Run in debug mode")
    print("  python scripts/run.py --no-ui       # Run without UI (console)")
    print("  python scripts/run.py --help        # Show this help")
    print("\nConfiguration:")
    print("  Default config: config/config.yaml")
    print("  You can copy and modify the default config for custom settings.")
    print("\nCamera settings in config:")
    print("  camera.device_id: Camera index (0 for default)")
    print("  camera.width: Frame width")
    print("  camera.height: Frame height")
    print("  camera.fps: Target frames per second")
    print("\nTroubleshooting:")
    print("  1. If camera doesn't work, try --list-cams to see available cameras")
    print("  2. Update camera.device_id in config if needed")
    print("  3. Run with --debug for more detailed error messages")
    print("  4. Check that no other application is using the camera")
    print("="*60)


def main():
    """Main function for run script."""
    parser = argparse.ArgumentParser(
        description="Run Camera Image Processing System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s                    # Run with default settings
  %(prog)s --config myconfig.yaml  # Run with custom config
  %(prog)s --list-cams        # List available cameras
  %(prog)s --debug            # Run in debug mode
        """
    )

    parser.add_argument(
        "--config",
        help="Path to configuration file (default: config/config.yaml)",
        default="config/config.yaml"
    )
    parser.add_argument(
        "--list-cams",
        action="store_true",
        help="List available cameras and exit"
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable debug mode with verbose output"
    )
    parser.add_argument(
        "--no-ui",
        action="store_true",
        help="Run without user interface (console only)"
    )
    parser.add_argument(
        "--help-extended",
        action="store_true",
        help="Show extended help information"
    )

    args = parser.parse_args()

    # Show extended help if requested
    if args.help_extended:
        print_help()
        return 0

    # List cameras if requested
    if args.list_cams:
        add_src_to_path()
        list_cameras()
        return 0

    # Normal execution
    print("="*60)
    print("Camera Image Processing System")
    print("="*60)

    # Add src to path
    add_src_to_path()

    # Check dependencies
    print("Checking dependencies...")
    if not check_dependencies():
        return 1

    # Check config
    print(f"Checking config: {args.config}")
    if not check_config(args.config):
        return 1

    # Check camera
    print("Checking camera...")
    if not check_camera():
        print("\nWarning: Camera check failed.")
        response = input("Continue anyway? (y/n): ")
        if response.lower() != 'y':
            print("Exiting.")
            return 1

    # Run application
    print("\nStarting application...")
    print("Press 'q' or ESC to quit, 's' to save frame.")
    print("-"*60)

    exit_code = run_application(args.config, args.debug, args.no_ui)

    print("-"*60)
    if exit_code == 0:
        print("Application exited successfully.")
    else:
        print(f"Application exited with error code: {exit_code}")

    return exit_code


if __name__ == "__main__":
    try:
        exit_code = main()
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n\nApplication interrupted by user.")
        sys.exit(0)
    except Exception as e:
        print(f"\nUnexpected error: {e}")
        sys.exit(1)