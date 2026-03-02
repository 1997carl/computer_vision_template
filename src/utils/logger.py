"""
Logging configuration module.
"""

import logging
import sys
from pathlib import Path
from typing import Optional, Dict, Any
from logging.handlers import RotatingFileHandler
import os


def setup_logging(config: Optional[Dict[str, Any]] = None) -> None:
    """
    Set up logging configuration.

    Args:
        config: Logging configuration dictionary
    """
    if config is None:
        config = {
            "level": "INFO",
            "file": "data/logs/app.log",
            "max_size": 10485760,  # 10MB
            "max_files": 5,
            "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            "date_format": "%Y-%m-%d %H:%M:%S",
        }

    # Parse log level
    level_name = config.get("level", "INFO")
    level = getattr(logging, level_name.upper(), logging.INFO)

    # Create log directory if it doesn't exist
    log_file = config.get("file", "data/logs/app.log")
    log_path = Path(log_file)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    # Clear existing handlers
    logging.root.handlers = []

    # Create formatter
    formatter = logging.Formatter(
        config.get("format", "%(asctime)s - %(name)s - %(levelname)s - %(message)s"),
        datefmt=config.get("date_format", "%Y-%m-%d %H:%M:%S")
    )

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    console_handler.setLevel(level)

    # File handler with rotation
    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=config.get("max_size", 10485760),
        backupCount=config.get("max_files", 5)
    )
    file_handler.setFormatter(formatter)
    file_handler.setLevel(level)

    # Set up root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)

    # Set up specific loggers
    logging.getLogger("pygame").setLevel(logging.WARNING)
    logging.getLogger("OpenCV").setLevel(logging.WARNING)

    # Log initialization
    logging.info(f"Logging initialized. Level: {level_name}, File: {log_file}")


def get_logger(name: str, level: Optional[str] = None) -> logging.Logger:
    """
    Get a logger with the specified name.

    Args:
        name: Logger name
        level: Optional log level

    Returns:
        Logger instance
    """
    logger = logging.getLogger(name)

    if level is not None:
        level_value = getattr(logging, level.upper(), None)
        if level_value is not None:
            logger.setLevel(level_value)

    return logger


class LogManager:
    """Log manager for advanced logging operations."""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize log manager.

        Args:
            config: Logging configuration
        """
        self.config = config or {}
        self._setup_complete = False

    def setup(self) -> None:
        """Set up logging."""
        if not self._setup_complete:
            setup_logging(self.config)
            self._setup_complete = True

    def get_log_file_info(self) -> Dict[str, Any]:
        """
        Get information about log files.

        Returns:
            Dictionary with log file information
        """
        log_file = self.config.get("file", "data/logs/app.log")
        log_path = Path(log_file)

        if not log_path.exists():
            return {"exists": False, "size": 0, "files": []}

        # Get all log files (including rotated ones)
        log_files = []
        base_name = log_path.stem
        base_ext = log_path.suffix

        # Current log file
        log_files.append({
            "path": str(log_path),
            "size": log_path.stat().st_size if log_path.exists() else 0,
            "is_current": True
        })

        # Rotated log files
        parent_dir = log_path.parent
        pattern = f"{base_name}*{base_ext}"
        for file_path in parent_dir.glob(pattern):
            if file_path != log_path:
                log_files.append({
                    "path": str(file_path),
                    "size": file_path.stat().st_size,
                    "is_current": False
                })

        # Sort by modification time
        log_files.sort(key=lambda x: Path(x["path"]).stat().st_mtime)

        return {
            "exists": True,
            "current_file": str(log_path),
            "total_files": len(log_files),
            "total_size": sum(f["size"] for f in log_files),
            "files": log_files
        }

    def cleanup_old_logs(self, keep_count: int = 5) -> int:
        """
        Clean up old log files.

        Args:
            keep_count: Number of log files to keep (including current)

        Returns:
            Number of files deleted
        """
        log_file = self.config.get("file", "data/logs/app.log")
        log_path = Path(log_file)

        if not log_path.parent.exists():
            return 0

        # Get all log files
        base_name = log_path.stem
        base_ext = log_path.suffix
        pattern = f"{base_name}*{base_ext}"

        log_files = list(log_path.parent.glob(pattern))
        if not log_files:
            return 0

        # Sort by modification time (oldest first)
        log_files.sort(key=lambda x: x.stat().st_mtime)

        # Determine which files to delete
        files_to_delete = log_files[:-keep_count] if len(log_files) > keep_count else []

        # Delete old files
        deleted_count = 0
        for file_path in files_to_delete:
            try:
                file_path.unlink()
                deleted_count += 1
                logging.debug(f"Deleted old log file: {file_path.name}")
            except Exception as e:
                logging.error(f"Error deleting log file {file_path}: {e}")

        logging.info(f"Cleaned up {deleted_count} old log files")
        return deleted_count

    def change_log_level(self, level: str, logger_names: Optional[list] = None) -> bool:
        """
        Change log level for specific loggers.

        Args:
            level: New log level
            logger_names: List of logger names to update (None for all)

        Returns:
            True if successful, False otherwise
        """
        try:
            level_value = getattr(logging, level.upper())
            if logger_names is None:
                # Update root logger and all handlers
                logging.getLogger().setLevel(level_value)
                for handler in logging.getLogger().handlers:
                    handler.setLevel(level_value)
            else:
                # Update specific loggers
                for name in logger_names:
                    logger = logging.getLogger(name)
                    logger.setLevel(level_value)

            logging.info(f"Changed log level to {level}")
            return True

        except AttributeError:
            logging.error(f"Invalid log level: {level}")
            return False

    def get_log_stats(self, lines: int = 100) -> Dict[str, Any]:
        """
        Get statistics from recent log entries.

        Args:
            lines: Number of recent lines to analyze

        Returns:
            Dictionary with log statistics
        """
        log_file = self.config.get("file", "data/logs/app.log")
        log_path = Path(log_file)

        if not log_path.exists():
            return {"error": "Log file not found"}

        try:
            with open(log_file, 'r', encoding='utf-8') as f:
                # Read last N lines
                all_lines = f.readlines()
                recent_lines = all_lines[-lines:] if len(all_lines) > lines else all_lines

            # Count log levels
            level_counts = {"ERROR": 0, "WARNING": 0, "INFO": 0, "DEBUG": 0}
            for line in recent_lines:
                for level in level_counts.keys():
                    if f" - {level} - " in line:
                        level_counts[level] += 1
                        break

            # Find most recent error
            recent_error = None
            for line in reversed(recent_lines):
                if " - ERROR - " in line:
                    recent_error = line.strip()
                    break

            return {
                "total_lines_analyzed": len(recent_lines),
                "level_counts": level_counts,
                "recent_error": recent_error,
                "time_period": f"Last {len(recent_lines)} lines"
            }

        except Exception as e:
            logging.error(f"Error analyzing log file: {e}")
            return {"error": str(e)}


# Convenience functions
def setup_default_logging() -> None:
    """Set up default logging configuration."""
    config = {
        "level": "INFO",
        "file": "data/logs/app.log",
        "max_size": 10485760,
        "max_files": 5,
        "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        "date_format": "%Y-%m-%d %H:%M:%S",
    }
    setup_logging(config)


def test_logging() -> None:
    """Test logging configuration by writing test messages."""
    logger = get_logger(__name__)
    logger.debug("This is a debug message")
    logger.info("This is an info message")
    logger.warning("This is a warning message")
    logger.error("This is an error message")

    # Log exception
    try:
        raise ValueError("Test exception for logging")
    except ValueError as e:
        logger.exception("Caught exception: %s", e)