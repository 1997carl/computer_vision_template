"""
Tests for utility modules.
"""

import pytest
import numpy as np
import yaml
import json
import tempfile
from pathlib import Path
import shutil

from utils.config_loader import ConfigManager, load_config
from utils.file_io import FileManager
from utils.logger import setup_logging, LogManager, get_logger


class TestConfigManager:
    """Tests for ConfigManager class."""

    def test_initialization_default(self):
        """Test default initialization."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "config.yaml"
            manager = ConfigManager(str(config_path))

            assert manager.config_path == config_path
            assert manager.default_config is not None
            assert isinstance(manager.config, dict)

            # Config file should be created
            assert config_path.exists()

    def test_initialization_existing_file(self):
        """Test initialization with existing config file."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "config.yaml"

            # Create existing config file
            existing_config = {
                "camera": {
                    "device_id": 1,
                    "width": 800,
                    "height": 600
                }
            }
            with open(config_path, 'w') as f:
                yaml.dump(existing_config, f)

            manager = ConfigManager(str(config_path))
            assert manager.get("camera.device_id") == 1
            assert manager.get("camera.width") == 800
            assert manager.get("camera.height") == 600

    def test_get_default_config(self):
        """Test getting default configuration."""
        manager = ConfigManager("dummy_path.yaml")
        default_config = manager._get_default_config()

        assert isinstance(default_config, dict)
        assert "camera" in default_config
        assert "processing" in default_config
        assert "ui" in default_config
        assert "system" in default_config

    def test_load_success(self):
        """Test successful configuration loading."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "config.yaml"

            # Create config file
            test_config = {
                "camera": {"device_id": 1},
                "test_key": "test_value"
            }
            with open(config_path, 'w') as f:
                yaml.dump(test_config, f)

            manager = ConfigManager(str(config_path))
            success = manager.load()

            assert success is True
            assert manager.get("camera.device_id") == 1
            assert manager.get("test_key") == "test_value"

    def test_load_file_not_found(self):
        """Test loading non-existent config file (should create default)."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "non_existent.yaml"
            manager = ConfigManager(str(config_path))
            success = manager.load()

            assert success is True
            assert config_path.exists()  # Default config should be created
            assert isinstance(manager.config, dict)

    def test_load_invalid_yaml(self):
        """Test loading invalid YAML file."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "invalid.yaml"

            # Create invalid YAML
            with open(config_path, 'w') as f:
                f.write("invalid: yaml: : :")

            manager = ConfigManager(str(config_path))
            success = manager.load()

            # Should fall back to default config
            assert success is False
            assert isinstance(manager.config, dict)

    def test_save(self):
        """Test saving configuration."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "config.yaml"
            manager = ConfigManager(str(config_path))

            # Modify config
            manager.set("test_key", "test_value")
            success = manager.save()

            assert success is True

            # Verify file was saved
            with open(config_path, 'r') as f:
                saved_config = yaml.safe_load(f)

            assert saved_config["test_key"] == "test_value"

    def test_get_simple_key(self):
        """Test getting simple configuration key."""
        manager = ConfigManager("dummy_path.yaml")
        manager.config = {"test_key": "test_value"}

        value = manager.get("test_key")
        assert value == "test_value"

    def test_get_nested_key(self):
        """Test getting nested configuration key."""
        manager = ConfigManager("dummy_path.yaml")
        manager.config = {
            "camera": {
                "settings": {
                    "device_id": 1
                }
            }
        }

        value = manager.get("camera.settings.device_id")
        assert value == 1

    def test_get_key_not_found(self):
        """Test getting non-existent key."""
        manager = ConfigManager("dummy_path.yaml")
        manager.config = {}

        value = manager.get("non_existent_key", "default_value")
        assert value == "default_value"

    def test_get_key_not_found_no_default(self):
        """Test getting non-existent key without default."""
        manager = ConfigManager("dummy_path.yaml")
        manager.config = {}

        value = manager.get("non_existent_key")
        assert value is None

    def test_set_simple_key(self):
        """Test setting simple configuration key."""
        manager = ConfigManager("dummy_path.yaml")
        manager.config = {}

        success = manager.set("test_key", "test_value")
        assert success is True
        assert manager.config["test_key"] == "test_value"

    def test_set_nested_key(self):
        """Test setting nested configuration key."""
        manager = ConfigManager("dummy_path.yaml")
        manager.config = {}

        success = manager.set("camera.settings.device_id", 1)
        assert success is True
        assert manager.config["camera"]["settings"]["device_id"] == 1

    def test_set_nested_key_existing(self):
        """Test setting nested key in existing structure."""
        manager = ConfigManager("dummy_path.yaml")
        manager.config = {
            "camera": {
                "existing_key": "existing_value"
            }
        }

        success = manager.set("camera.new_key", "new_value")
        assert success is True
        assert manager.config["camera"]["existing_key"] == "existing_value"
        assert manager.config["camera"]["new_key"] == "new_value"

    def test_update_multiple_keys(self):
        """Test updating multiple configuration keys."""
        manager = ConfigManager("dummy_path.yaml")
        manager.config = {}

        updates = {
            "key1": "value1",
            "key2": "value2",
            "nested.key3": "value3"
        }
        success = manager.update(updates)

        assert success is True
        assert manager.get("key1") == "value1"
        assert manager.get("key2") == "value2"
        assert manager.get("nested.key3") == "value3"

    def test_reset_to_default(self):
        """Test resetting configuration to default."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "config.yaml"
            manager = ConfigManager(str(config_path))

            # Modify config
            manager.set("custom_key", "custom_value")
            manager.save()

            # Reset to default
            success = manager.reset_to_default()
            assert success is True

            # Custom key should be gone
            assert manager.get("custom_key") is None
            # Default keys should be present
            assert manager.get("camera.device_id") is not None

    def test_get_all(self):
        """Test getting all configuration."""
        manager = ConfigManager("dummy_path.yaml")
        manager.config = {"key1": "value1", "key2": "value2"}

        all_config = manager.get_all()
        assert all_config == {"key1": "value1", "key2": "value2"}
        assert all_config is not manager.config  # Should be a copy

    def test_validate_valid_config(self):
        """Test validating valid configuration."""
        manager = ConfigManager("dummy_path.yaml")
        manager.config = {
            "camera": {"device_id": 0},
            "processing": {
                "binarization": {"threshold": 128}
            },
            "ui": {},
            "system": {}
        }

        valid = manager.validate()
        assert valid is True

    def test_validate_missing_section(self):
        """Test validating configuration with missing section."""
        manager = ConfigManager("dummy_path.yaml")
        manager.config = {
            "camera": {},
            "processing": {},
            # Missing "ui" section
            "system": {}
        }

        valid = manager.validate()
        assert valid is False

    def test_validate_invalid_threshold(self):
        """Test validating configuration with invalid threshold."""
        manager = ConfigManager("dummy_path.yaml")
        manager.config = {
            "camera": {"device_id": 0},
            "processing": {
                "binarization": {"threshold": 300}  # Invalid
            },
            "ui": {},
            "system": {}
        }

        valid = manager.validate()
        assert valid is False

    def test_deep_merge(self):
        """Test deep merge of dictionaries."""
        manager = ConfigManager("dummy_path.yaml")

        base = {
            "key1": "value1",
            "nested": {
                "key2": "value2",
                "key3": "value3"
            }
        }

        override = {
            "key1": "new_value1",  # Override top-level
            "nested": {
                "key3": "new_value3",  # Override nested
                "key4": "value4"  # Add new nested
            },
            "key5": "value5"  # Add new top-level
        }

        result = manager._deep_merge(base, override)

        expected = {
            "key1": "new_value1",
            "nested": {
                "key2": "value2",
                "key3": "new_value3",
                "key4": "value4"
            },
            "key5": "value5"
        }

        assert result == expected


def test_load_config_function():
    """Test load_config convenience function."""
    with tempfile.TemporaryDirectory() as tmpdir:
        config_path = Path(tmpdir) / "config.yaml"

        # Create config file
        test_config = {"test_key": "test_value"}
        with open(config_path, 'w') as f:
            yaml.dump(test_config, f)

        manager = load_config(str(config_path))
        assert isinstance(manager, ConfigManager)
        assert manager.get("test_key") == "test_value"


class TestFileManager:
    """Tests for FileManager class."""

    def test_initialization(self):
        """Test FileManager initialization."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = FileManager(base_path=tmpdir)

            # Check that directories are created
            expected_dirs = ["input", "output", "logs", "config", "temp"]
            for dir_name in expected_dirs:
                dir_path = Path(tmpdir) / dir_name
                assert dir_path.exists()
                assert dir_path.is_dir()

            # Check .gitkeep files
            for dir_name in expected_dirs:
                gitkeep_path = Path(tmpdir) / dir_name / ".gitkeep"
                assert gitkeep_path.exists()

    def test_save_image(self, sample_image):
        """Test saving image."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = FileManager(base_path=tmpdir)

            # Save with default filename
            saved_path = manager.save_image(sample_image)

            assert saved_path is not None
            assert Path(saved_path).exists()
            assert Path(saved_path).suffix == ".jpg"

            # Verify image can be loaded
            loaded_image = manager.load_image(saved_path)
            assert loaded_image is not None
            assert loaded_image.shape == sample_image.shape

    def test_save_image_custom_filename(self, sample_image):
        """Test saving image with custom filename."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = FileManager(base_path=tmpdir)

            saved_path = manager.save_image(
                sample_image,
                filename="custom_image",
                subdirectory="output",
                timestamp=False
            )

            assert saved_path is not None
            assert "custom_image.jpg" in saved_path

    def test_save_image_with_metadata(self, sample_image):
        """Test saving image with metadata."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = FileManager(base_path=tmpdir)

            metadata = {
                "camera_settings": {"exposure": 0.5},
                "processing_params": {"threshold": 128}
            }

            saved_path = manager.save_image(
                sample_image,
                filename="test_image",
                metadata=metadata
            )

            assert saved_path is not None

            # Check metadata file was created
            metadata_path = Path(saved_path).with_suffix(".json")
            assert metadata_path.exists()

            # Load and verify metadata
            loaded_metadata = manager.load_metadata(str(metadata_path))
            assert loaded_metadata is not None
            assert loaded_metadata["camera_settings"]["exposure"] == 0.5
            assert "save_timestamp" in loaded_metadata

    def test_save_empty_image(self):
        """Test saving empty image."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = FileManager(base_path=tmpdir)
            empty_image = np.array([], dtype=np.uint8).reshape(0, 0, 3)

            saved_path = manager.save_image(empty_image)
            assert saved_path is None

    def test_load_image_color(self, sample_image):
        """Test loading color image."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = FileManager(base_path=tmpdir)

            # Save an image first
            saved_path = manager.save_image(sample_image, filename="test_image")

            # Load it back
            loaded_image = manager.load_image(saved_path, mode="color")

            assert loaded_image is not None
            assert loaded_image.shape == sample_image.shape

    def test_load_image_grayscale(self, sample_grayscale_image):
        """Test loading grayscale image."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = FileManager(base_path=tmpdir)

            # Save grayscale image
            saved_path = str(Path(tmpdir) / "output" / "test_gray.jpg")
            cv2.imwrite(saved_path, sample_grayscale_image)

            # Load as grayscale
            loaded_image = manager.load_image(saved_path, mode="grayscale")

            assert loaded_image is not None
            assert len(loaded_image.shape) == 2
            assert loaded_image.shape == sample_grayscale_image.shape

    def test_load_nonexistent_image(self):
        """Test loading non-existent image."""
        manager = FileManager()
        loaded_image = manager.load_image("non_existent.jpg")

        assert loaded_image is None

    def test_list_images(self, sample_image):
        """Test listing image files."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = FileManager(base_path=tmpdir)

            # Save some test images
            manager.save_image(sample_image, filename="image1")
            manager.save_image(sample_image, filename="image2")
            manager.save_image(sample_image, filename="image3")

            # List images
            image_files = manager.list_images(subdirectory="output")

            assert len(image_files) == 3
            assert all(f.endswith(".jpg") for f in image_files)
            assert all(Path(f).exists() for f in image_files)

    def test_list_images_empty_dir(self):
        """Test listing images from empty directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = FileManager(base_path=tmpdir)

            image_files = manager.list_images(subdirectory="input")
            assert image_files == []

    def test_list_images_nonexistent_dir(self):
        """Test listing images from non-existent directory."""
        manager = FileManager()
        image_files = manager.list_images(subdirectory="non_existent")

        assert image_files == []

    def test_get_file_info(self, sample_image):
        """Test getting file information."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = FileManager(base_path=tmpdir)

            # Save an image
            saved_path = manager.save_image(sample_image, filename="test_image")

            # Get file info
            info = manager.get_file_info(saved_path)

            assert info is not None
            assert info["path"] == saved_path
            assert info["name"] == "test_image.jpg"
            assert info["size"] > 0
            assert info["is_file"] is True
            assert info["is_dir"] is False
            assert "created" in info
            assert "modified" in info

    def test_get_file_info_nonexistent(self):
        """Test getting info for non-existent file."""
        manager = FileManager()
        info = manager.get_file_info("non_existent.jpg")

        assert info is None

    def test_cleanup_old_files(self, sample_image):
        """Test cleaning up old files."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = FileManager(base_path=tmpdir)

            # Save some test images
            for i in range(10):
                manager.save_image(sample_image, filename=f"image_{i}")

            # Clean up, keeping only 5 files
            deleted_count = manager.cleanup_old_files(
                subdirectory="output",
                max_files=5,
                max_age_days=0  # All files are "old"
            )

            # Should delete 5 files (keep newest 5)
            assert deleted_count == 5

            # Check remaining files
            remaining_files = manager.list_images(subdirectory="output")
            assert len(remaining_files) == 5

    def test_get_storage_info(self, sample_image):
        """Test getting storage information."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = FileManager(base_path=tmpdir)

            # Save some test images
            for i in range(3):
                manager.save_image(sample_image, filename=f"image_{i}")

            # Get storage info
            info = manager.get_storage_info()

            assert info["total_size"] > 0
            assert info["file_count"] >= 3
            assert "total_size_human" in info
            assert "directories" in info
            assert "output" in info["directories"]

    def test_format_size(self):
        """Test size formatting."""
        manager = FileManager()

        # Test various sizes
        assert manager._format_size(500) == "500.00 B"
        assert manager._format_size(1500) == "1.46 KB"
        assert manager._format_size(1500000) == "1.43 MB"
        assert manager._format_size(1500000000) == "1.40 GB"


class TestLogger:
    """Tests for logging module."""

    def test_setup_logging(self):
        """Test logging setup."""
        with tempfile.TemporaryDirectory() as tmpdir:
            log_file = Path(tmpdir) / "test.log"
            config = {
                "level": "DEBUG",
                "file": str(log_file),
                "max_size": 1024,
                "max_files": 2
            }

            setup_logging(config)

            # Verify log file was created
            assert log_file.exists()

            # Test logging
            logger = get_logger("test_logger")
            logger.debug("Test debug message")
            logger.info("Test info message")
            logger.warning("Test warning message")
            logger.error("Test error message")

            # Verify log file has content
            assert log_file.stat().st_size > 0

    def test_log_manager(self):
        """Test LogManager class."""
        with tempfile.TemporaryDirectory() as tmpdir:
            log_file = Path(tmpdir) / "test.log"
            config = {
                "level": "INFO",
                "file": str(log_file)
            }

            manager = LogManager(config)
            manager.setup()

            # Get log file info
            info = manager.get_log_file_info()
            assert info["exists"] is True
            assert info["current_file"] == str(log_file)

            # Test log level change
            success = manager.change_log_level("DEBUG", ["test_logger"])
            assert success is True

            # Test cleanup (no files to clean up yet)
            deleted = manager.cleanup_old_logs(keep_count=1)
            assert deleted == 0

            # Get log stats
            stats = manager.get_log_stats(lines=10)
            assert "total_lines_analyzed" in stats

    def test_get_logger(self):
        """Test getting logger with different levels."""
        logger1 = get_logger("logger1")
        logger2 = get_logger("logger2", level="DEBUG")

        assert logger1.name == "logger1"
        assert logger2.name == "logger2"
        # Note: We can't easily test the actual level without inspecting handlers