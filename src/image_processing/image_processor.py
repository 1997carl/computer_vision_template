"""
Main image processor that combines binarization and timestamp overlay.
"""

import cv2
import numpy as np
from typing import Optional, Dict, Any, Tuple
import logging
from datetime import datetime

from .binarization import BinarizationProcessor, BinarizationMethod
from .timestamp import TimestampOverlay

logger = logging.getLogger(__name__)


class ImageProcessor:
    """Main image processor combining binarization and timestamp overlay."""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize image processor.

        Args:
            config: Configuration dictionary
        """
        self.binarization = BinarizationProcessor()
        self.timestamp = TimestampOverlay()
        self.config = config or {}

        # Processing statistics
        self.frame_count = 0
        self.processing_times = []
        self._last_timestamp = None

        # Initialize from config if provided
        if config:
            self.set_parameters(config)

    def process(self, image: np.ndarray, return_intermediate: bool = False) -> np.ndarray:
        """
        Process image with binarization and timestamp overlay.

        Args:
            image: Input image (BGR format)
            return_intermediate: If True, return intermediate results as well

        Returns:
            Processed image, or tuple if return_intermediate is True
        """
        if image is None or image.size == 0:
            logger.warning("Empty image provided for processing")
            return image

        try:
            import time
            start_time = time.time()
            self.frame_count += 1

            # Step 1: Overlay timestamp on original image
            timestamp = datetime.now()
            self._last_timestamp = timestamp
            image_with_timestamp = self.timestamp.overlay(image, timestamp)

            # Step 2: Apply binarization
            binary_image = self.binarization.process(image_with_timestamp)

            # Convert binary image to 3-channel for display
            if len(binary_image.shape) == 2:
                binary_display = cv2.cvtColor(binary_image, cv2.COLOR_GRAY2BGR)
            else:
                binary_display = binary_image

            # Calculate processing time
            processing_time = time.time() - start_time
            self.processing_times.append(processing_time)

            # Keep only last 100 processing times for statistics
            if len(self.processing_times) > 100:
                self.processing_times = self.processing_times[-100:]

            logger.debug(f"Processed frame {self.frame_count} in {processing_time:.3f}s")

            if return_intermediate:
                return binary_display, image_with_timestamp, binary_image
            else:
                return binary_display

        except Exception as e:
            logger.error(f"Error processing image: {e}")
            # Return original image on error
            return image

    def set_parameters(self, params: Dict[str, Any]) -> None:
        """
        Update processor parameters.

        Args:
            params: Dictionary of parameters to update
        """
        # Update binarization parameters
        if "binarization" in params:
            self.binarization.set_parameters(params["binarization"])

        # Update timestamp parameters
        if "timestamp" in params:
            self.timestamp.set_parameters(params["timestamp"])

        # Update config
        self.config.update(params)
        logger.info("Updated image processor parameters")

    def get_parameters(self) -> Dict[str, Any]:
        """
        Get current processor parameters.

        Returns:
            Dictionary of current parameters
        """
        return {
            "binarization": self.binarization.get_parameters(),
            "timestamp": self.timestamp.get_parameters(),
            "config": self.config.copy(),
        }

    def get_statistics(self) -> Dict[str, Any]:
        """
        Get processing statistics.

        Returns:
            Dictionary of statistics
        """
        if not self.processing_times:
            avg_time = 0.0
            min_time = 0.0
            max_time = 0.0
        else:
            avg_time = sum(self.processing_times) / len(self.processing_times)
            min_time = min(self.processing_times)
            max_time = max(self.processing_times)

        return {
            "frame_count": self.frame_count,
            "avg_processing_time": avg_time,
            "min_processing_time": min_time,
            "max_processing_time": max_time,
            "last_timestamp": self._last_timestamp,
        }

    def get_processing_pipeline(self) -> str:
        """
        Get current processing pipeline description.

        Returns:
            Pipeline description string
        """
        binarization_method = self.binarization.method.value
        timestamp_pos = self.timestamp.position

        return (f"Processing Pipeline:\n"
                f"  1. Timestamp Overlay (position: {timestamp_pos})\n"
                f"  2. Binarization (method: {binarization_method}, "
                f"threshold: {self.binarization.threshold})")

    def save_processed_image(self, image: np.ndarray, output_path: str) -> bool:
        """
        Save processed image to file.

        Args:
            image: Image to save
            output_path: Output file path

        Returns:
            True if successful, False otherwise
        """
        try:
            if image is None or image.size == 0:
                logger.warning("Cannot save empty image")
                return False

            cv2.imwrite(output_path, image)
            logger.info(f"Saved processed image to {output_path}")
            return True

        except Exception as e:
            logger.error(f"Error saving image: {e}")
            return False

    def __str__(self) -> str:
        """String representation of processor."""
        stats = self.get_statistics()
        return (f"ImageProcessor(frames={stats['frame_count']}, "
                f"avg_time={stats['avg_processing_time']:.3f}s)")


# Factory function for creating image processors
def create_image_processor(config: Optional[Dict[str, Any]] = None) -> ImageProcessor:
    """
    Factory function to create an image processor.

    Args:
        config: Configuration dictionary

    Returns:
        Configured ImageProcessor instance
    """
    processor = ImageProcessor(config)
    logger.info(f"Created image processor with config: {config}")
    return processor