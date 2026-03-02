"""
Camera capture module using OpenCV.
"""

import cv2
import numpy as np
from typing import Optional, Tuple, Dict, Any
import logging
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)


class CameraInterface(ABC):
    """Abstract interface for camera devices."""

    @abstractmethod
    def open(self, device_id: int = 0) -> bool:
        """Open camera device."""
        pass

    @abstractmethod
    def close(self) -> None:
        """Close camera device."""
        pass

    @abstractmethod
    def read_frame(self) -> Optional[np.ndarray]:
        """Read a frame from camera."""
        pass

    @abstractmethod
    def set_property(self, prop_id: int, value: float) -> bool:
        """Set camera property."""
        pass

    @abstractmethod
    def get_property(self, prop_id: int) -> float:
        """Get camera property value."""
        pass

    @abstractmethod
    def is_opened(self) -> bool:
        """Check if camera is opened."""
        pass


class CameraCapture(CameraInterface):
    """Camera capture implementation using OpenCV."""

    def __init__(self, max_retries: int = 3, retry_delay: float = 1.0):
        """
        Initialize camera capture.

        Args:
            max_retries: Maximum number of retry attempts
            retry_delay: Delay between retries in seconds
        """
        self.cap = None
        self.device_id = 0
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self._frame_count = 0
        self._is_running = False

        # Camera properties constants (OpenCV)
        self.PROP_FRAME_WIDTH = cv2.CAP_PROP_FRAME_WIDTH
        self.PROP_FRAME_HEIGHT = cv2.CAP_PROP_FRAME_HEIGHT
        self.PROP_FPS = cv2.CAP_PROP_FPS
        self.PROP_BRIGHTNESS = cv2.CAP_PROP_BRIGHTNESS
        self.PROP_CONTRAST = cv2.CAP_PROP_CONTRAST

    def open(self, device_id: int = 0) -> bool:
        """
        Open camera device with retry mechanism.

        Args:
            device_id: Camera device ID (0 for default)

        Returns:
            True if camera opened successfully, False otherwise
        """
        self.device_id = device_id

        for attempt in range(self.max_retries):
            try:
                logger.info(f"Opening camera device {device_id}, attempt {attempt + 1}")
                self.cap = cv2.VideoCapture(device_id)

                if self.cap.isOpened():
                    # Set default properties
                    self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                    self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                    self.cap.set(cv2.CAP_PROP_FPS, 30)

                    self._is_running = True
                    logger.info(f"Camera device {device_id} opened successfully")
                    return True
                else:
                    logger.warning(f"Failed to open camera device {device_id}")

            except Exception as e:
                logger.error(f"Error opening camera device {device_id}: {e}")

            # Retry delay
            if attempt < self.max_retries - 1:
                import time
                time.sleep(self.retry_delay)

        logger.error(f"Failed to open camera device {device_id} after {self.max_retries} attempts")
        return False

    def close(self) -> None:
        """Close camera device and release resources."""
        if self.cap is not None and self.cap.isOpened():
            self.cap.release()
            self._is_running = False
            logger.info("Camera device closed")
        self.cap = None

    def read_frame(self) -> Optional[np.ndarray]:
        """
        Read a frame from camera.

        Returns:
            BGR image as numpy array, or None if failed
        """
        if not self.is_opened():
            logger.warning("Camera not opened, attempting to reopen")
            if not self.open(self.device_id):
                return None

        try:
            ret, frame = self.cap.read()

            if ret and frame is not None:
                self._frame_count += 1
                return frame
            else:
                logger.warning("Failed to read frame from camera")
                # Try to reconnect
                self._reconnect()
                return None

        except Exception as e:
            logger.error(f"Error reading frame: {e}")
            self._reconnect()
            return None

    def _reconnect(self) -> None:
        """Attempt to reconnect to camera."""
        logger.info("Attempting to reconnect to camera")
        self.close()
        self.open(self.device_id)

    def set_property(self, prop_id: int, value: float) -> bool:
        """
        Set camera property.

        Args:
            prop_id: Property ID (OpenCV constants)
            value: Property value

        Returns:
            True if successful, False otherwise
        """
        if not self.is_opened():
            logger.warning("Camera not opened, cannot set property")
            return False

        try:
            success = self.cap.set(prop_id, value)
            if success:
                logger.debug(f"Set camera property {prop_id} to {value}")
            else:
                logger.warning(f"Failed to set camera property {prop_id}")
            return success
        except Exception as e:
            logger.error(f"Error setting camera property: {e}")
            return False

    def get_property(self, prop_id: int) -> float:
        """
        Get camera property value.

        Args:
            prop_id: Property ID (OpenCV constants)

        Returns:
            Property value, or -1 if failed
        """
        if not self.is_opened():
            logger.warning("Camera not opened, cannot get property")
            return -1.0

        try:
            value = self.cap.get(prop_id)
            return value
        except Exception as e:
            logger.error(f"Error getting camera property: {e}")
            return -1.0

    def is_opened(self) -> bool:
        """
        Check if camera is opened.

        Returns:
            True if camera is opened, False otherwise
        """
        return self.cap is not None and self.cap.isOpened() and self._is_running

    def get_frame_size(self) -> Tuple[int, int]:
        """
        Get current frame size.

        Returns:
            Tuple of (width, height)
        """
        if not self.is_opened():
            return (0, 0)

        width = int(self.get_property(self.PROP_FRAME_WIDTH))
        height = int(self.get_property(self.PROP_FRAME_HEIGHT))
        return (width, height)

    def get_frame_count(self) -> int:
        """
        Get total number of frames read.

        Returns:
            Frame count
        """
        return self._frame_count

    def __enter__(self):
        """Context manager entry."""
        self.open()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()

    def __del__(self):
        """Destructor."""
        self.close()