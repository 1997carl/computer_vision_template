#!/usr/bin/env python3
"""
Build script for Camera Image Processing System.
"""

import sys
import os
import shutil
import subprocess
import argparse
from pathlib import Path


def clean_build_dirs():
    """Clean up build directories."""
    print("Cleaning build directories...")

    dirs_to_clean = [
        "build",
        "dist",
        "*.egg-info",
        "__pycache__",
        "**/__pycache__",
        "*.pyc",
        "*.pyo",
    ]

    for pattern in dirs_to_clean:
        for path in Path(".").glob(pattern):
            if path.is_dir():
                print(f"  Removing directory: {path}")
                shutil.rmtree(path, ignore_errors=True)
            else:
                print(f"  Removing file: {path}")
                try:
                    path.unlink()
                except:
                    pass

    print("Cleanup completed.")


def run_tests():
    """Run tests before building."""
    print("Running tests before build...")

    try:
        cmd = [sys.executable, "-m", "pytest", "tests/", "-v", "--tb=short"]
        result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode == 0:
            print("All tests passed.")
            return True
        else:
            print("Tests failed. Build aborted.")
            print("Test output:")
            print(result.stdout)
            print(result.stderr)
            return False

    except Exception as e:
        print(f"Error running tests: {e}")
        return False


def build_package():
    """Build the package using setuptools."""
    print("Building package...")

    try:
        # Check if setup.py exists
        setup_file = Path("setup.py")
        if not setup_file.exists():
            print("Error: setup.py not found.")
            return False

        # Build source distribution
        print("  Building source distribution...")
        cmd = [sys.executable, "setup.py", "sdist", "bdist_wheel"]
        result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode != 0:
            print("Error building package:")
            print(result.stderr)
            return False

        # List created packages
        dist_dir = Path("dist")
        if dist_dir.exists():
            packages = list(dist_dir.glob("*"))
            print(f"\nCreated {len(packages)} package(s):")
            for pkg in packages:
                size = pkg.stat().st_size / 1024  # KB
                print(f"  {pkg.name} ({size:.1f} KB)")

        print("Package build completed.")
        return True

    except Exception as e:
        print(f"Error building package: {e}")
        return False


def create_standalone_executable():
    """Create standalone executable using PyInstaller."""
    print("Creating standalone executable...")

    try:
        # Check if PyInstaller is installed
        import importlib
        spec = importlib.util.find_spec("PyInstaller")
        if spec is None:
            print("PyInstaller not installed. Installing...")
            cmd = [sys.executable, "-m", "pip", "install", "pyinstaller"]
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode != 0:
                print("Error installing PyInstaller:")
                print(result.stderr)
                return False

        # Create PyInstaller spec
        print("  Generating PyInstaller spec...")
        spec_content = """
# -*- mode: python ; coding: utf-8 -*-

import sys
import os
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

block_cipher = None

a = Analysis(
    ['src/main.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('config/config.yaml', 'config'),
        ('data', 'data'),
    ],
    hiddenimports=[
        'cv2',
        'pygame',
        'yaml',
        'numpy',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='camera_processor',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,  # Change to False for windowed application
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='assets/icon.ico' if os.path.exists('assets/icon.ico') else None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='camera_processor',
)
"""

        # Write spec file
        spec_file = Path("camera_processor.spec")
        with open(spec_file, "w") as f:
            f.write(spec_content)

        # Run PyInstaller
        print("  Running PyInstaller...")
        cmd = [sys.executable, "-m", "PyInstaller", "--clean", "camera_processor.spec"]
        result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode != 0:
            print("Error creating executable:")
            print(result.stderr)
            return False

        # Check output
        exe_dir = Path("dist/camera_processor")
        if exe_dir.exists():
            exe_files = list(exe_dir.rglob("*"))
            print(f"\nCreated executable in: {exe_dir}")
            print(f"Total files: {len(exe_files)}")

            # Find main executable
            exe_ext = ".exe" if sys.platform == "win32" else ""
            exe_path = exe_dir / f"camera_processor{exe_ext}"
            if exe_path.exists():
                size = exe_path.stat().st_size / (1024 * 1024)  # MB
                print(f"Main executable: {exe_path} ({size:.1f} MB)")

        print("Standalone executable created.")
        return True

    except Exception as e:
        print(f"Error creating executable: {e}")
        return False


def create_deployment_package():
    """Create deployment package with all necessary files."""
    print("Creating deployment package...")

    try:
        # Create deployment directory
        deploy_dir = Path("deployment")
        if deploy_dir.exists():
            shutil.rmtree(deploy_dir)
        deploy_dir.mkdir()

        # Files and directories to include
        include_items = [
            ("dist", "dist"),  # Built packages
            ("config/config.yaml", "config/config.yaml"),
            ("requirements.txt", "requirements.txt"),
            ("README.md", "README.md"),
            ("scripts/install.py", "scripts/install.py"),
            ("scripts/run.py", "scripts/run.py"),
        ]

        # Copy items
        for src, dst in include_items:
            src_path = Path(src)
            dst_path = deploy_dir / dst

            if src_path.exists():
                if src_path.is_dir():
                    shutil.copytree(src_path, dst_path, dirs_exist_ok=True)
                else:
                    dst_path.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src_path, dst_path)
                print(f"  Copied: {src} -> {dst}")

        # Create README for deployment
        readme_content = """# Camera Image Processing System - Deployment Package

This package contains everything needed to install and run the Camera Image Processing System.

## Contents

- `dist/` - Built Python packages (wheel and source distribution)
- `config/config.yaml` - Default configuration file
- `requirements.txt` - Python dependencies
- `scripts/install.py` - Installation script
- `scripts/run.py` - Run script
- `README.md` - This file

## Installation

1. Install Python 3.8 or higher
2. Run the installation script:
   ```
   python scripts/install.py
   ```
3. Or install from package:
   ```
   pip install dist/camera_image_processing-*.whl
   ```

## Usage

Run the application:
```
python scripts/run.py
```

Or if installed as package:
```
camera-processor
```

## Configuration

Edit `config/config.yaml` to customize camera settings, processing parameters, and UI options.

## Support

For issues or questions, please refer to the main project documentation.
"""

        with open(deploy_dir / "DEPLOYMENT_README.md", "w") as f:
            f.write(readme_content)

        # Create deployment size
        total_size = sum(f.stat().st_size for f in deploy_dir.rglob("*") if f.is_file())
        total_size_mb = total_size / (1024 * 1024)

        print(f"\nDeployment package created in: {deploy_dir}")
        print(f"Total size: {total_size_mb:.1f} MB")

        return True

    except Exception as e:
        print(f"Error creating deployment package: {e}")
        return False


def main():
    """Main build function."""
    parser = argparse.ArgumentParser(description="Build Camera Image Processing System")
    parser.add_argument(
        "--clean",
        action="store_true",
        help="Clean build directories before building"
    )
    parser.add_argument(
        "--test",
        action="store_true",
        help="Run tests before building"
    )
    parser.add_argument(
        "--package",
        action="store_true",
        help="Build Python package"
    )
    parser.add_argument(
        "--exe",
        action="store_true",
        help="Create standalone executable"
    )
    parser.add_argument(
        "--deploy",
        action="store_true",
        help="Create deployment package"
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Run all build steps (clean, test, package, exe, deploy)"
    )

    args = parser.parse_args()

    # If no specific target, default to package
    if not any([args.clean, args.test, args.package, args.exe, args.deploy, args.all]):
        args.package = True

    print("="*60)
    print("Camera Image Processing System - Build Tool")
    print("="*60)

    success = True

    # Clean step
    if args.clean or args.all:
        clean_build_dirs()

    # Test step
    if args.test or args.all:
        if not run_tests():
            success = False
            print("Build aborted due to test failures.")
            return 1

    # Package step
    if args.package or args.all:
        if success and not build_package():
            success = False

    # Executable step
    if args.exe or args.all:
        if success and not create_standalone_executable():
            success = False

    # Deployment step
    if args.deploy or args.all:
        if success and not create_deployment_package():
            success = False

    # Summary
    print("\n" + "="*60)
    if success:
        print("Build completed successfully!")
        print("\nNext steps:")
        print("  1. Install the package: pip install dist/*.whl")
        print("  2. Run the application: camera-processor")
        print("  3. Or use the run script: python scripts/run.py")
    else:
        print("Build completed with errors.")
        return 1

    return 0


if __name__ == "__main__":
    try:
        exit_code = main()
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n\nBuild interrupted by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\nUnexpected error during build: {e}")
        sys.exit(1)