#!/usr/bin/env python3
"""
Installation script for Camera Image Processing System.
"""

import sys
import os
import subprocess
import platform
from pathlib import Path


def check_python_version():
    """Check Python version."""
    required_version = (3, 8)
    current_version = sys.version_info[:2]

    if current_version < required_version:
        print(f"Error: Python {required_version[0]}.{required_version[1]} or higher is required.")
        print(f"Current version: {sys.version}")
        return False
    return True


def install_dependencies():
    """Install project dependencies."""
    print("Installing dependencies from requirements.txt...")

    try:
        # Check if requirements.txt exists
        req_file = Path("requirements.txt")
        if not req_file.exists():
            print("Error: requirements.txt not found.")
            return False

        # Install dependencies
        cmd = [sys.executable, "-m", "pip", "install", "-r", "requirements.txt"]
        result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode == 0:
            print("Dependencies installed successfully.")
            return True
        else:
            print("Error installing dependencies:")
            print(result.stderr)
            return False

    except Exception as e:
        print(f"Error during dependency installation: {e}")
        return False


def setup_environment():
    """Set up project environment."""
    print("Setting up project environment...")

    try:
        # Create necessary directories
        directories = [
            "data/input",
            "data/output",
            "data/logs",
            "config",
            "scripts"
        ]

        for directory in directories:
            dir_path = Path(directory)
            dir_path.mkdir(parents=True, exist_ok=True)
            print(f"  Created directory: {directory}")

        # Create default config if it doesn't exist
        config_path = Path("config/config.yaml")
        if not config_path.exists():
            from src.utils.config_loader import ConfigManager
            config = ConfigManager(str(config_path))
            config.save()
            print(f"  Created default config: {config_path}")

        # Create .gitkeep files in empty directories
        gitkeep_dirs = ["data/input", "data/output", "data/logs"]
        for dir_path in gitkeep_dirs:
            gitkeep_file = Path(dir_path) / ".gitkeep"
            if not gitkeep_file.exists():
                gitkeep_file.touch()
                print(f"  Created .gitkeep in: {dir_path}")

        print("Environment setup completed.")
        return True

    except Exception as e:
        print(f"Error setting up environment: {e}")
        return False


def install_as_package():
    """Install the project as a package."""
    print("Installing project as package...")

    try:
        # Check if setup.py exists
        setup_file = Path("setup.py")
        if not setup_file.exists():
            print("Error: setup.py not found.")
            return False

        # Install in development mode
        cmd = [sys.executable, "-m", "pip", "install", "-e", "."]
        result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode == 0:
            print("Project installed as package successfully.")
            print("You can now run: camera-processor")
            return True
        else:
            print("Error installing package:")
            print(result.stderr)
            return False

    except Exception as e:
        print(f"Error during package installation: {e}")
        return False


def check_opencv():
    """Check if OpenCV is properly installed."""
    print("Checking OpenCV installation...")

    try:
        import cv2
        version = cv2.__version__
        print(f"  OpenCV version: {version}")

        # Try basic OpenCV functionality
        test_image = cv2.imread("nonexistent.jpg")  # Should return None
        print("  OpenCV basic test passed.")
        return True

    except ImportError:
        print("  Error: OpenCV not installed.")
        print("  Please install it manually: pip install opencv-python")
        return False
    except Exception as e:
        print(f"  Error checking OpenCV: {e}")
        return False


def check_pygame():
    """Check if Pygame is properly installed."""
    print("Checking Pygame installation...")

    try:
        import pygame
        version = pygame.version.ver
        print(f"  Pygame version: {version}")
        print("  Pygame test passed.")
        return True

    except ImportError:
        print("  Error: Pygame not installed.")
        print("  Please install it manually: pip install pygame")
        return False
    except Exception as e:
        print(f"  Error checking Pygame: {e}")
        return False


def run_tests():
    """Run basic tests to verify installation."""
    print("Running basic tests...")

    try:
        cmd = [sys.executable, "-m", "pytest", "tests/", "-v", "-k", "not slow"]
        result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode == 0:
            print("  Basic tests passed.")
            return True
        else:
            print("  Some tests failed:")
            print(result.stdout)
            return False

    except Exception as e:
        print(f"  Error running tests: {e}")
        return False


def print_usage_instructions():
    """Print usage instructions."""
    print("\n" + "="*60)
    print("Installation completed!")
    print("="*60)
    print("\nYou can now use the Camera Image Processing System in several ways:")
    print("\n1. Run directly:")
    print("   python src/main.py")
    print("\n2. If installed as package:")
    print("   camera-processor")
    print("\n3. With custom config:")
    print("   python src/main.py config/custom_config.yaml")
    print("\n4. Run tests:")
    print("   python tests/test_all.py")
    print("\n5. Development commands:")
    print("   python scripts/run.py        # Run with default settings")
    print("   python scripts/build.py      # Build distribution package")
    print("\nKeyboard shortcuts in the application:")
    print("   S: Save current frame")
    print("   P: Toggle image processing")
    print("   +: Increase binarization threshold")
    print("   -: Decrease binarization threshold")
    print("   M: Change binarization method")
    print("   T: Toggle timestamp milliseconds")
    print("   Q or ESC: Quit")
    print("\nFor more information, see the README.md file.")
    print("="*60)


def main():
    """Main installation function."""
    print("="*60)
    print("Camera Image Processing System - Installation")
    print("="*60)

    # Check Python version
    if not check_python_version():
        return 1

    # Parse command line arguments
    install_package = "--package" in sys.argv
    skip_tests = "--skip-tests" in sys.argv

    # Step 1: Install dependencies
    if not install_dependencies():
        return 1

    # Step 2: Set up environment
    if not setup_environment():
        return 1

    # Step 3: Check critical dependencies
    if not check_opencv():
        print("Warning: OpenCV check failed. Some features may not work.")
    if not check_pygame():
        print("Warning: Pygame check failed. UI may not work.")

    # Step 4: Install as package (optional)
    if install_package:
        if not install_as_package():
            print("Warning: Package installation failed, but you can still run directly.")

    # Step 5: Run tests (optional)
    if not skip_tests:
        if not run_tests():
            print("Warning: Some tests failed. Installation may have issues.")

    # Print usage instructions
    print_usage_instructions()

    return 0


if __name__ == "__main__":
    try:
        exit_code = main()
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n\nInstallation interrupted by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\nUnexpected error during installation: {e}")
        sys.exit(1)