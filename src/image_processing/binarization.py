"""
Image binarization module.
"""

import cv2
import numpy as np
from enum import Enum
from typing import Optional, Tuple, Dict, Any
import logging

logger = logging.getLogger(__name__)


class BinarizationMethod(Enum):
    """Binarization methods enumeration."""
    GLOBAL_THRESHOLD = "global"
    ADAPTIVE_MEAN = "adaptive_mean"
    ADAPTIVE_GAUSSIAN = "adaptive_gaussian"
    OTSU = "otsu"


class BinarizationProcessor:
    """Image binarization processor."""

    def __init__(self, method: BinarizationMethod = BinarizationMethod.GLOBAL_THRESHOLD,
                 threshold: int = 128, max_value: int = 255,
                 block_size: int = 11, c: int = 2):
        """
        Initialize binarization processor.

        Args:
            method: Binarization method
            threshold: Threshold value for global thresholding
            max_value: Maximum value to use with threshold
            block_size: Block size for adaptive thresholding (must be odd)
            c: Constant subtracted from mean for adaptive thresholding
        """
        self.method = method
        self.threshold = threshold
        self.max_value = max_value
        self.block_size = block_size if block_size % 2 == 1 else block_size + 1
        self.c = c

        # Validate parameters
        self._validate_parameters()

    def _validate_parameters(self) -> None:
        """Validate processor parameters."""
        if not 0 <= self.threshold <= 255:
            raise ValueError(f"Threshold must be between 0 and 255, got {self.threshold}")
        if not 0 <= self.max_value <= 255:
            raise ValueError(f"Max value must be between 0 and 255, got {self.max_value}")
        if self.block_size < 3:
            raise ValueError(f"Block size must be at least 3, got {self.block_size}")

    def process(self, image: np.ndarray) -> np.ndarray:
        """
        Apply binarization to image.

        Args:
            image: Input image (BGR or grayscale)

        Returns:
            Binarized image (single channel)
        """
        if image is None or image.size == 0:
            logger.warning("Empty image provided for binarization")
            return image

        try:
            # Convert to grayscale if needed
            if len(image.shape) == 3:
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            else:
                gray = image.copy()

            # Apply selected binarization method
            if self.method == BinarizationMethod.GLOBAL_THRESHOLD:
                _, binary = cv2.threshold(gray, self.threshold, self.max_value,
                                          cv2.THRESH_BINARY)
            elif self.method == BinarizationMethod.ADAPTIVE_MEAN:
                binary = cv2.adaptiveThreshold(gray, self.max_value,
                                               cv2.ADAPTIVE_THRESH_MEAN_C,
                                               cv2.THRESH_BINARY,
                                               self.block_size, self.c)
            elif self.method == BinarizationMethod.ADAPTIVE_GAUSSIAN:
                binary = cv2.adaptiveThreshold(gray, self.max_value,
                                               cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                               cv2.THRESH_BINARY,
                                               self.block_size, self.c)
            elif self.method == BinarizationMethod.OTSU:
                # Otsu's method with global thresholding
                _, binary = cv2.threshold(gray, 0, self.max_value,
                                          cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            else:
                logger.warning(f"Unknown binarization method: {self.method}, using global threshold")
                _, binary = cv2.threshold(gray, self.threshold, self.max_value,
                                          cv2.THRESH_BINARY)

            logger.debug(f"Applied {self.method.value} binarization")
            return binary

        except Exception as e:
            logger.error(f"Error in binarization: {e}")
            # Return original image on error
            return image

    def set_parameters(self, params: Dict[str, Any]) -> None:
        """
        Update processor parameters.

        Args:
            params: Dictionary of parameters to update
        """
        if "method" in params:
            if isinstance(params["method"], str):
                self.method = BinarizationMethod(params["method"])
            elif isinstance(params["method"], BinarizationMethod):
                self.method = params["method"]
        if "threshold" in params:
            self.threshold = int(params["threshold"])
        if "max_value" in params:
            self.max_value = int(params["max_value"])
        if "block_size" in params:
            self.block_size = int(params["block_size"])
            if self.block_size % 2 == 0:
                self.block_size += 1
        if "c" in params:
            self.c = int(params["c"])

        self._validate_parameters()
        logger.info(f"Updated binarization parameters: {params}")

    def get_parameters(self) -> Dict[str, Any]:
        """
        Get current processor parameters.

        Returns:
            Dictionary of current parameters
        """
        return {
            "method": self.method.value,
            "threshold": self.threshold,
            "max_value": self.max_value,
            "block_size": self.block_size,
            "c": self.c,
        }

    def get_methods(self) -> list:
        """
        Get available binarization methods.

        Returns:
            List of method names
        """
        return [method.value for method in BinarizationMethod]

    def __str__(self) -> str:
        """String representation of processor."""
        return (f"BinarizationProcessor(method={self.method.value}, "
                f"threshold={self.threshold}, max_value={self.max_value})")