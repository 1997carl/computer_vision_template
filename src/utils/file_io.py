"""
File I/O operations module.
"""

import os
import cv2
import numpy as np
from typing import Optional, Tuple, List, Dict, Any
from datetime import datetime
from pathlib import Path
import logging
import json

logger = logging.getLogger(__name__)


class FileManager:
    """File manager for handling image and data files."""

    def __init__(self, base_path: str = "data"):
        """
        Initialize file manager.

        Args:
            base_path: Base path for all file operations
        """
        self.base_path = Path(base_path)
        self._ensure_directories()

    def _ensure_directories(self) -> None:
        """Ensure all required directories exist."""
        directories = [
            self.base_path / "input",
            self.base_path / "output",
            self.base_path / "logs",
            self.base_path / "config",
            self.base_path / "temp",
        ]

        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)
            # Create .gitkeep files to preserve empty directories in git
            gitkeep = directory / ".gitkeep"
            if not gitkeep.exists():
                gitkeep.touch()

        logger.info(f"Ensured directory structure at {self.base_path}")

    def save_image(self, image: np.ndarray, filename: Optional[str] = None,
                   subdirectory: str = "output", timestamp: bool = True,
                   metadata: Optional[Dict[str, Any]] = None) -> Optional[str]:
        """
        Save image to file.

        Args:
            image: Image to save
            filename: Custom filename (without extension)
            subdirectory: Subdirectory within base path
            timestamp: Whether to add timestamp to filename
            metadata: Optional metadata to save alongside image

        Returns:
            Path to saved file, or None if failed
        """
        if image is None or image.size == 0:
            logger.warning("Cannot save empty image")
            return None

        try:
            # Determine filename
            if filename is None:
                timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
                filename = f"image_{timestamp_str}"
            else:
                # Remove extension if present
                filename = Path(filename).stem

            # Add timestamp if requested
            if timestamp:
                timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"{timestamp_str}_{filename}"

            # Create output directory
            output_dir = self.base_path / subdirectory
            output_dir.mkdir(parents=True, exist_ok=True)

            # Save image
            image_path = output_dir / f"{filename}.jpg"
            cv2.imwrite(str(image_path), image)

            # Save metadata if provided
            if metadata:
                metadata_path = output_dir / f"{filename}.json"
                self._save_metadata(metadata_path, metadata)

            logger.info(f"Image saved to {image_path}")
            return str(image_path)

        except Exception as e:
            logger.error(f"Error saving image: {e}")
            return None

    def load_image(self, filepath: str, mode: str = "color") -> Optional[np.ndarray]:
        """
        Load image from file.

        Args:
            filepath: Path to image file
            mode: Load mode ("color", "grayscale", "unchanged")

        Returns:
            Loaded image, or None if failed
        """
        try:
            path = Path(filepath)
            if not path.exists():
                logger.error(f"Image file not found: {filepath}")
                return None

            # Determine OpenCV flag
            if mode == "color":
                flag = cv2.IMREAD_COLOR
            elif mode == "grayscale":
                flag = cv2.IMREAD_GRAYSCALE
            elif mode == "unchanged":
                flag = cv2.IMREAD_UNCHANGED
            else:
                logger.warning(f"Unknown image mode: {mode}, using color")
                flag = cv2.IMREAD_COLOR

            image = cv2.imread(str(path), flag)
            if image is None:
                logger.error(f"Failed to load image: {filepath}")
                return None

            logger.debug(f"Image loaded from {filepath}, shape: {image.shape}")
            return image

        except Exception as e:
            logger.error(f"Error loading image: {e}")
            return None

    def load_metadata(self, filepath: str) -> Optional[Dict[str, Any]]:
        """
        Load metadata from JSON file.

        Args:
            filepath: Path to metadata file

        Returns:
            Metadata dictionary, or None if failed
        """
        try:
            path = Path(filepath)
            if not path.exists():
                logger.warning(f"Metadata file not found: {filepath}")
                return None

            with open(path, 'r', encoding='utf-8') as f:
                metadata = json.load(f)

            logger.debug(f"Metadata loaded from {filepath}")
            return metadata

        except Exception as e:
            logger.error(f"Error loading metadata: {e}")
            return None

    def _save_metadata(self, path: Path, metadata: Dict[str, Any]) -> None:
        """
        Save metadata to JSON file.

        Args:
            path: Path to save metadata
            metadata: Metadata dictionary
        """
        try:
            # Add timestamp if not present
            if "save_timestamp" not in metadata:
                metadata["save_timestamp"] = datetime.now().isoformat()

            with open(path, 'w', encoding='utf-8') as f:
                json.dump(metadata, f, indent=2, ensure_ascii=False)

            logger.debug(f"Metadata saved to {path}")

        except Exception as e:
            logger.error(f"Error saving metadata: {e}")

    def list_images(self, subdirectory: str = "input",
                    extensions: Tuple[str, ...] = (".jpg", ".jpeg", ".png", ".bmp")) -> List[str]:
        """
        List image files in directory.

        Args:
            subdirectory: Subdirectory to search
            extensions: Image file extensions to include

        Returns:
            List of image file paths
        """
        try:
            directory = self.base_path / subdirectory
            if not directory.exists():
                logger.warning(f"Directory not found: {directory}")
                return []

            image_files = []
            for ext in extensions:
                image_files.extend(str(p) for p in directory.glob(f"*{ext}"))
                image_files.extend(str(p) for p in directory.glob(f"*{ext.upper()}"))

            image_files.sort()  # Sort alphabetically
            logger.debug(f"Found {len(image_files)} images in {directory}")
            return image_files

        except Exception as e:
            logger.error(f"Error listing images: {e}")
            return []

    def get_file_info(self, filepath: str) -> Optional[Dict[str, Any]]:
        """
        Get information about a file.

        Args:
            filepath: Path to file

        Returns:
            File information dictionary, or None if failed
        """
        try:
            path = Path(filepath)
            if not path.exists():
                return None

            stats = path.stat()
            return {
                "path": str(path),
                "name": path.name,
                "size": stats.st_size,
                "created": datetime.fromtimestamp(stats.st_ctime).isoformat(),
                "modified": datetime.fromtimestamp(stats.st_mtime).isoformat(),
                "is_file": path.is_file(),
                "is_dir": path.is_dir(),
            }

        except Exception as e:
            logger.error(f"Error getting file info: {e}")
            return None

    def cleanup_old_files(self, subdirectory: str = "output",
                          max_files: int = 100, max_age_days: int = 30) -> int:
        """
        Clean up old files in directory.

        Args:
            subdirectory: Subdirectory to clean
            max_files: Maximum number of files to keep (by date)
            max_age_days: Maximum age of files in days

        Returns:
            Number of files deleted
        """
        try:
            directory = self.base_path / subdirectory
            if not directory.exists():
                logger.warning(f"Directory not found: {directory}")
                return 0

            # Get all files with modification time
            files = []
            for file_path in directory.iterdir():
                if file_path.is_file() and file_path.name != ".gitkeep":
                    mtime = file_path.stat().st_mtime
                    files.append((file_path, mtime))

            # Sort by modification time (oldest first)
            files.sort(key=lambda x: x[1])

            deleted_count = 0
            cutoff_time = datetime.now().timestamp() - (max_age_days * 24 * 3600)

            # Delete old files
            for i, (file_path, mtime) in enumerate(files):
                should_delete = False

                # Delete if too old
                if mtime < cutoff_time:
                    should_delete = True
                    reason = "age"
                # Delete if we have more than max_files (keep newest ones)
                elif len(files) - i > max_files:
                    should_delete = True
                    reason = "count"
                else:
                    continue

                if should_delete:
                    try:
                        file_path.unlink()
                        deleted_count += 1
                        logger.debug(f"Deleted old file {file_path.name} ({reason})")
                    except Exception as e:
                        logger.error(f"Error deleting file {file_path}: {e}")

            logger.info(f"Cleaned up {deleted_count} old files from {directory}")
            return deleted_count

        except Exception as e:
            logger.error(f"Error cleaning up files: {e}")
            return 0

    def get_storage_info(self) -> Dict[str, Any]:
        """
        Get storage usage information.

        Returns:
            Storage information dictionary
        """
        try:
            info = {"total_size": 0, "file_count": 0, "directories": {}}

            for item in self.base_path.rglob("*"):
                if item.is_file():
                    info["total_size"] += item.stat().st_size
                    info["file_count"] += 1

                    # Count by directory
                    rel_dir = str(item.parent.relative_to(self.base_path))
                    if rel_dir not in info["directories"]:
                        info["directories"][rel_dir] = {"size": 0, "count": 0}
                    info["directories"][rel_dir]["size"] += item.stat().st_size
                    info["directories"][rel_dir]["count"] += 1

            # Convert sizes to human-readable format
            info["total_size_human"] = self._format_size(info["total_size"])
            for dir_name, dir_info in info["directories"].items():
                dir_info["size_human"] = self._format_size(dir_info["size"])

            return info

        except Exception as e:
            logger.error(f"Error getting storage info: {e}")
            return {"total_size": 0, "file_count": 0, "directories": {}}

    def _format_size(self, size_bytes: int) -> str:
        """Format size in bytes to human-readable string."""
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.2f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.2f} PB"

    def __str__(self) -> str:
        """String representation of file manager."""
        info = self.get_storage_info()
        return (f"FileManager(base_path={self.base_path}, "
                f"files={info['file_count']}, size={info['total_size_human']})")