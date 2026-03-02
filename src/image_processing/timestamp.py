"""
Timestamp overlay module.
"""

import cv2
import numpy as np
from datetime import datetime
from typing import Tuple, Dict, Any
import logging

logger = logging.getLogger(__name__)


class TimestampOverlay:
    """Timestamp overlay processor."""

    def __init__(self, position: Tuple[int, int] = (10, 30),
                 font_scale: float = 0.7, color: Tuple[int, int, int] = (255, 255, 255),
                 thickness: int = 2, font: int = cv2.FONT_HERSHEY_SIMPLEX,
                 format_str: str = "%Y-%m-%d %H:%M:%S.%f",
                 show_milliseconds: bool = True):
        """
        Initialize timestamp overlay.

        Args:
            position: (x, y) position of timestamp
            font_scale: Font scale factor
            color: Text color (B, G, R)
            thickness: Text thickness
            font: OpenCV font type
            format_str: Datetime format string
            show_milliseconds: Whether to show milliseconds
        """
        self.position = position
        self.font_scale = font_scale
        self.color = color
        self.thickness = thickness
        self.font = font
        self.format_str = format_str
        self.show_milliseconds = show_milliseconds

        # Validate parameters
        self._validate_parameters()

    def _validate_parameters(self) -> None:
        """Validate overlay parameters."""
        if not isinstance(self.position, tuple) or len(self.position) != 2:
            raise ValueError(f"Position must be a tuple of 2 integers, got {self.position}")
        if self.font_scale <= 0:
            raise ValueError(f"Font scale must be positive, got {self.font_scale}")
        if not isinstance(self.color, tuple) or len(self.color) != 3:
            raise ValueError(f"Color must be a tuple of 3 integers, got {self.color}")
        if self.thickness < 1:
            raise ValueError(f"Thickness must be at least 1, got {self.thickness}")

    def overlay(self, image: np.ndarray, timestamp: datetime = None) -> np.ndarray:
        """
        Overlay timestamp on image.

        Args:
            image: Input image (BGR format)
            timestamp: Datetime object, current time if None

        Returns:
            Image with timestamp overlay
        """
        if image is None or image.size == 0:
            logger.warning("Empty image provided for timestamp overlay")
            return image

        try:
            # Create a copy to avoid modifying original
            result = image.copy()

            # Get current time if not provided
            if timestamp is None:
                timestamp = datetime.now()

            # Format timestamp
            if self.show_milliseconds:
                # Include milliseconds
                text = timestamp.strftime(self.format_str)[:-3]  # Remove last 3 digits of microseconds
            else:
                # Without milliseconds
                text = timestamp.strftime(self.format_str.split('.')[0])

            # Get text size for background rectangle
            text_size = cv2.getTextSize(text, self.font, self.font_scale, self.thickness)[0]
            text_width, text_height = text_size

            # Calculate background rectangle coordinates
            x, y = self.position
            padding = 5
            rect_x1 = x - padding
            rect_y1 = y - text_height - padding
            rect_x2 = x + text_width + padding
            rect_y2 = y + padding

            # Draw semi-transparent background rectangle
            if rect_x1 >= 0 and rect_y1 >= 0 and rect_x2 <= image.shape[1] and rect_y2 <= image.shape[0]:
                overlay = result.copy()
                cv2.rectangle(overlay, (rect_x1, rect_y1), (rect_x2, rect_y2),
                              (0, 0, 0), -1)  # Black background
                cv2.addWeighted(overlay, 0.5, result, 0.5, 0, result)

            # Draw timestamp text
            cv2.putText(result, text, (x, y), self.font, self.font_scale,
                        self.color, self.thickness)

            logger.debug(f"Overlayed timestamp: {text} at position {self.position}")
            return result

        except Exception as e:
            logger.error(f"Error overlaying timestamp: {e}")
            # Return original image on error
            return image

    def set_parameters(self, params: Dict[str, Any]) -> None:
        """
        Update overlay parameters.

        Args:
            params: Dictionary of parameters to update
        """
        if "position" in params:
            self.position = tuple(params["position"])
        if "font_scale" in params:
            self.font_scale = float(params["font_scale"])
        if "color" in params:
            self.color = tuple(params["color"])
        if "thickness" in params:
            self.thickness = int(params["thickness"])
        if "font" in params:
            self.font = int(params["font"])
        if "format_str" in params:
            self.format_str = str(params["format_str"])
        if "show_milliseconds" in params:
            self.show_milliseconds = bool(params["show_milliseconds"])

        self._validate_parameters()
        logger.info(f"Updated timestamp parameters: {params}")

    def get_parameters(self) -> Dict[str, Any]:
        """
        Get current overlay parameters.

        Returns:
            Dictionary of current parameters
        """
        return {
            "position": self.position,
            "font_scale": self.font_scale,
            "color": self.color,
            "thickness": self.thickness,
            "font": self.font,
            "format_str": self.format_str,
            "show_milliseconds": self.show_milliseconds,
        }

    def get_current_timestamp(self) -> str:
        """
        Get current formatted timestamp.

        Returns:
            Formatted timestamp string
        """
        timestamp = datetime.now()
        if self.show_milliseconds:
            return timestamp.strftime(self.format_str)[:-3]
        else:
            return timestamp.strftime(self.format_str.split('.')[0])

    def __str__(self) -> str:
        """String representation of overlay."""
        return (f"TimestampOverlay(position={self.position}, "
                f"font_scale={self.font_scale}, color={self.color})")