"""
Configuration management module.
"""

import yaml
import json
from typing import Dict, Any, Optional
import os
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class ConfigManager:
    """Configuration manager for loading and saving settings."""

    def __init__(self, config_path: str = "config/config.yaml",
                 default_config: Optional[Dict[str, Any]] = None):
        """
        Initialize configuration manager.

        Args:
            config_path: Path to configuration file
            default_config: Default configuration dictionary
        """
        self.config_path = Path(config_path)
        self.config: Dict[str, Any] = {}
        self.default_config = default_config or self._get_default_config()

        # Ensure config directory exists
        self.config_path.parent.mkdir(parents=True, exist_ok=True)

        # Load configuration
        self.load()

    def _get_default_config(self) -> Dict[str, Any]:
        """
        Get default configuration.

        Returns:
            Default configuration dictionary
        """
        return {
            "camera": {
                "device_id": 0,
                "width": 640,
                "height": 480,
                "fps": 30,
                "brightness": 0.5,
                "contrast": 0.5,
                "max_retries": 3,
                "retry_delay": 1.0,
            },
            "processing": {
                "binarization": {
                    "method": "global",
                    "threshold": 128,
                    "max_value": 255,
                    "block_size": 11,
                    "c": 2,
                },
                "timestamp": {
                    "position": [10, 30],
                    "font_scale": 0.7,
                    "color": [255, 255, 255],
                    "thickness": 2,
                    "font": 0,  # cv2.FONT_HERSHEY_SIMPLEX
                    "format_str": "%Y-%m-%d %H:%M:%S.%f",
                    "show_milliseconds": True,
                },
            },
            "ui": {
                "window_width": 1280,
                "window_height": 480,
                "refresh_rate": 30,
                "window_title": "Camera Image Processing",
            },
            "system": {
                "save_path": "data/output",
                "log_level": "INFO",
                "log_file": "data/logs/app.log",
                "max_log_files": 5,
                "max_log_size": 10485760,  # 10MB
            },
        }

    def load(self) -> bool:
        """
        Load configuration from file.

        Returns:
            True if loaded successfully, False otherwise
        """
        try:
            if self.config_path.exists():
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    loaded_config = yaml.safe_load(f) or {}

                # Merge with default config (deep merge)
                self.config = self._deep_merge(self.default_config, loaded_config)
                logger.info(f"Configuration loaded from {self.config_path}")
                return True
            else:
                # Use default config and save it
                self.config = self.default_config.copy()
                self.save()
                logger.info(f"Configuration file not found, created default at {self.config_path}")
                return True

        except Exception as e:
            logger.error(f"Error loading configuration: {e}")
            # Use default config on error
            self.config = self.default_config.copy()
            return False

    def save(self) -> bool:
        """
        Save configuration to file.

        Returns:
            True if saved successfully, False otherwise
        """
        try:
            # Ensure directory exists
            self.config_path.parent.mkdir(parents=True, exist_ok=True)

            with open(self.config_path, 'w', encoding='utf-8') as f:
                yaml.dump(self.config, f, default_flow_style=False, allow_unicode=True)

            logger.info(f"Configuration saved to {self.config_path}")
            return True

        except Exception as e:
            logger.error(f"Error saving configuration: {e}")
            return False

    def get(self, key: str, default: Any = None) -> Any:
        """
        Get configuration value by key.

        Args:
            key: Configuration key (dot notation supported, e.g., "camera.device_id")
            default: Default value if key not found

        Returns:
            Configuration value or default
        """
        try:
            if '.' in key:
                # Handle nested keys
                keys = key.split('.')
                value = self.config
                for k in keys:
                    value = value[k]
                return value
            else:
                return self.config.get(key, default)
        except (KeyError, TypeError):
            return default

    def set(self, key: str, value: Any) -> bool:
        """
        Set configuration value.

        Args:
            key: Configuration key (dot notation supported)
            value: Value to set

        Returns:
            True if successful, False otherwise
        """
        try:
            if '.' in key:
                # Handle nested keys
                keys = key.split('.')
                config_dict = self.config
                for k in keys[:-1]:
                    if k not in config_dict:
                        config_dict[k] = {}
                    config_dict = config_dict[k]
                config_dict[keys[-1]] = value
            else:
                self.config[key] = value

            logger.debug(f"Configuration updated: {key} = {value}")
            return True

        except Exception as e:
            logger.error(f"Error setting configuration: {e}")
            return False

    def update(self, updates: Dict[str, Any]) -> bool:
        """
        Update multiple configuration values.

        Args:
            updates: Dictionary of updates

        Returns:
            True if successful, False otherwise
        """
        try:
            for key, value in updates.items():
                self.set(key, value)
            return True
        except Exception as e:
            logger.error(f"Error updating configuration: {e}")
            return False

    def reset_to_default(self) -> bool:
        """
        Reset configuration to default values.

        Returns:
            True if successful, False otherwise
        """
        self.config = self.default_config.copy()
        return self.save()

    def get_all(self) -> Dict[str, Any]:
        """
        Get all configuration.

        Returns:
            Complete configuration dictionary
        """
        return self.config.copy()

    def validate(self) -> bool:
        """
        Validate configuration.

        Returns:
            True if configuration is valid, False otherwise
        """
        # Basic validation
        required_sections = ["camera", "processing", "ui", "system"]
        for section in required_sections:
            if section not in self.config:
                logger.error(f"Missing required configuration section: {section}")
                return False

        # Camera validation
        camera = self.config.get("camera", {})
        if not isinstance(camera.get("device_id", 0), int):
            logger.error("Camera device_id must be an integer")
            return False

        # Processing validation
        processing = self.config.get("processing", {})
        binarization = processing.get("binarization", {})
        if not 0 <= binarization.get("threshold", 128) <= 255:
            logger.error("Binarization threshold must be between 0 and 255")
            return False

        return True

    def _deep_merge(self, base: Dict, override: Dict) -> Dict:
        """
        Deep merge two dictionaries.

        Args:
            base: Base dictionary
            override: Override dictionary

        Returns:
            Merged dictionary
        """
        result = base.copy()

        for key, value in override.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._deep_merge(result[key], value)
            else:
                result[key] = value

        return result

    def __str__(self) -> str:
        """String representation of configuration."""
        return f"ConfigManager(config_path={self.config_path}, items={len(self.config)})"


# Convenience function
def load_config(config_path: str = "config/config.yaml") -> ConfigManager:
    """
    Load configuration from file.

    Args:
        config_path: Path to configuration file

    Returns:
        ConfigManager instance
    """
    return ConfigManager(config_path)