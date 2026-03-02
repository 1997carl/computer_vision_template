"""
Tests for image processing module.
"""

import pytest
import numpy as np
import cv2
from datetime import datetime

from image_processing.binarization import BinarizationProcessor, BinarizationMethod
from image_processing.timestamp import TimestampOverlay
from image_processing.image_processor import ImageProcessor, create_image_processor


class TestBinarizationProcessor:
    """Tests for BinarizationProcessor class."""

    def test_initialization_default(self):
        """Test default initialization."""
        processor = BinarizationProcessor()
        assert processor.method == BinarizationMethod.GLOBAL_THRESHOLD
        assert processor.threshold == 128
        assert processor.max_value == 255
        assert processor.block_size == 11  # Should be odd
        assert processor.c == 2

    def test_initialization_custom(self):
        """Test initialization with custom parameters."""
        processor = BinarizationProcessor(
            method=BinarizationMethod.ADAPTIVE_GAUSSIAN,
            threshold=100,
            max_value=200,
            block_size=15,
            c=5
        )
        assert processor.method == BinarizationMethod.ADAPTIVE_GAUSSIAN
        assert processor.threshold == 100
        assert processor.max_value == 200
        assert processor.block_size == 15  # Should stay odd
        assert processor.c == 5

    def test_initialization_even_block_size(self):
        """Test initialization with even block size (should be made odd)."""
        processor = BinarizationProcessor(block_size=10)
        assert processor.block_size == 11  # Should become odd

    def test_validate_parameters_valid(self):
        """Test parameter validation with valid values."""
        processor = BinarizationProcessor(
            threshold=150,
            max_value=255,
            block_size=11
        )
        # Should not raise exception
        processor._validate_parameters()

    def test_validate_parameters_invalid_threshold(self):
        """Test parameter validation with invalid threshold."""
        processor = BinarizationProcessor()
        processor.threshold = 300  # Invalid

        with pytest.raises(ValueError, match="Threshold must be between 0 and 255"):
            processor._validate_parameters()

    def test_validate_parameters_invalid_max_value(self):
        """Test parameter validation with invalid max value."""
        processor = BinarizationProcessor()
        processor.max_value = -10  # Invalid

        with pytest.raises(ValueError, match="Max value must be between 0 and 255"):
            processor._validate_parameters()

    def test_validate_parameters_invalid_block_size(self):
        """Test parameter validation with invalid block size."""
        processor = BinarizationProcessor()
        processor.block_size = 1  # Invalid (too small)

        with pytest.raises(ValueError, match="Block size must be at least 3"):
            processor._validate_parameters()

    def test_process_global_threshold_color(self, sample_image):
        """Test global thresholding on color image."""
        processor = BinarizationProcessor(
            method=BinarizationMethod.GLOBAL_THRESHOLD,
            threshold=128
        )
        result = processor.process(sample_image)

        assert result is not None
        assert len(result.shape) == 2  # Should be grayscale
        assert result.shape[:2] == sample_image.shape[:2]
        assert result.dtype == np.uint8

        # Check that result is binary (only 0 and 255 values)
        unique_values = np.unique(result)
        assert set(unique_values).issubset({0, 255})

    def test_process_global_threshold_grayscale(self, sample_grayscale_image):
        """Test global thresholding on grayscale image."""
        processor = BinarizationProcessor(
            method=BinarizationMethod.GLOBAL_THRESHOLD,
            threshold=128
        )
        result = processor.process(sample_grayscale_image)

        assert result is not None
        assert len(result.shape) == 2
        assert result.shape == sample_grayscale_image.shape
        assert result.dtype == np.uint8

    def test_process_adaptive_mean(self, sample_grayscale_image):
        """Test adaptive mean thresholding."""
        processor = BinarizationProcessor(
            method=BinarizationMethod.ADAPTIVE_MEAN,
            block_size=11,
            c=2
        )
        result = processor.process(sample_grayscale_image)

        assert result is not None
        assert len(result.shape) == 2
        assert result.dtype == np.uint8

    def test_process_adaptive_gaussian(self, sample_grayscale_image):
        """Test adaptive Gaussian thresholding."""
        processor = BinarizationProcessor(
            method=BinarizationMethod.ADAPTIVE_GAUSSIAN,
            block_size=11,
            c=2
        )
        result = processor.process(sample_grayscale_image)

        assert result is not None
        assert len(result.shape) == 2
        assert result.dtype == np.uint8

    def test_process_otsu(self, sample_grayscale_image):
        """Test Otsu's thresholding."""
        processor = BinarizationProcessor(
            method=BinarizationMethod.OTSU
        )
        result = processor.process(sample_grayscale_image)

        assert result is not None
        assert len(result.shape) == 2
        assert result.dtype == np.uint8

    def test_process_empty_image(self):
        """Test processing empty image."""
        processor = BinarizationProcessor()
        empty_image = np.array([], dtype=np.uint8).reshape(0, 0, 3)
        result = processor.process(empty_image)

        assert result is not None
        assert result.size == 0

    def test_process_none_image(self):
        """Test processing None image."""
        processor = BinarizationProcessor()
        result = processor.process(None)

        assert result is None

    def test_set_parameters(self):
        """Test setting parameters."""
        processor = BinarizationProcessor()

        new_params = {
            "method": "adaptive_mean",
            "threshold": 100,
            "max_value": 200,
            "block_size": 15,
            "c": 5
        }
        processor.set_parameters(new_params)

        assert processor.method == BinarizationMethod.ADAPTIVE_MEAN
        assert processor.threshold == 100
        assert processor.max_value == 200
        assert processor.block_size == 15  # Should stay odd
        assert processor.c == 5

    def test_set_parameters_method_enum(self):
        """Test setting method parameter with enum value."""
        processor = BinarizationProcessor()

        processor.set_parameters({
            "method": BinarizationMethod.ADAPTIVE_GAUSSIAN
        })
        assert processor.method == BinarizationMethod.ADAPTIVE_GAUSSIAN

    def test_get_parameters(self):
        """Test getting parameters."""
        processor = BinarizationProcessor(
            method=BinarizationMethod.ADAPTIVE_GAUSSIAN,
            threshold=100,
            max_value=200,
            block_size=15,
            c=5
        )

        params = processor.get_parameters()
        assert params["method"] == "adaptive_gaussian"
        assert params["threshold"] == 100
        assert params["max_value"] == 200
        assert params["block_size"] == 15
        assert params["c"] == 5

    def test_get_methods(self):
        """Test getting available methods."""
        processor = BinarizationProcessor()
        methods = processor.get_methods()

        expected_methods = ["global", "adaptive_mean", "adaptive_gaussian", "otsu"]
        assert set(methods) == set(expected_methods)
        assert len(methods) == len(expected_methods)


class TestTimestampOverlay:
    """Tests for TimestampOverlay class."""

    def test_initialization_default(self):
        """Test default initialization."""
        overlay = TimestampOverlay()
        assert overlay.position == (10, 30)
        assert overlay.font_scale == 0.7
        assert overlay.color == (255, 255, 255)
        assert overlay.thickness == 2
        assert overlay.font == cv2.FONT_HERSHEY_SIMPLEX
        assert overlay.format_str == "%Y-%m-%d %H:%M:%S.%f"
        assert overlay.show_milliseconds is True

    def test_initialization_custom(self):
        """Test initialization with custom parameters."""
        overlay = TimestampOverlay(
            position=(50, 100),
            font_scale=1.0,
            color=(0, 255, 0),
            thickness=3,
            font=cv2.FONT_HERSHEY_COMPLEX,
            format_str="%H:%M:%S",
            show_milliseconds=False
        )
        assert overlay.position == (50, 100)
        assert overlay.font_scale == 1.0
        assert overlay.color == (0, 255, 0)
        assert overlay.thickness == 3
        assert overlay.font == cv2.FONT_HERSHEY_COMPLEX
        assert overlay.format_str == "%H:%M:%S"
        assert overlay.show_milliseconds is False

    def test_validate_parameters_valid(self):
        """Test parameter validation with valid values."""
        overlay = TimestampOverlay(
            position=(10, 20),
            font_scale=1.0,
            color=(255, 255, 255),
            thickness=2
        )
        # Should not raise exception
        overlay._validate_parameters()

    def test_validate_parameters_invalid_position(self):
        """Test parameter validation with invalid position."""
        overlay = TimestampOverlay()
        overlay.position = (10,)  # Invalid tuple length

        with pytest.raises(ValueError, match="Position must be a tuple of 2 integers"):
            overlay._validate_parameters()

    def test_validate_parameters_invalid_font_scale(self):
        """Test parameter validation with invalid font scale."""
        overlay = TimestampOverlay()
        overlay.font_scale = -1.0  # Invalid

        with pytest.raises(ValueError, match="Font scale must be positive"):
            overlay._validate_parameters()

    def test_validate_parameters_invalid_color(self):
        """Test parameter validation with invalid color."""
        overlay = TimestampOverlay()
        overlay.color = (255, 255)  # Invalid tuple length

        with pytest.raises(ValueError, match="Color must be a tuple of 3 integers"):
            overlay._validate_parameters()

    def test_validate_parameters_invalid_thickness(self):
        """Test parameter validation with invalid thickness."""
        overlay = TimestampOverlay()
        overlay.thickness = 0  # Invalid

        with pytest.raises(ValueError, match="Thickness must be at least 1"):
            overlay._validate_parameters()

    def test_overlay_with_timestamp(self, sample_image):
        """Test timestamp overlay with provided timestamp."""
        overlay = TimestampOverlay(position=(10, 30))
        timestamp = datetime(2023, 1, 1, 12, 30, 45, 123456)

        result = overlay.overlay(sample_image, timestamp)

        assert result is not None
        assert isinstance(result, np.ndarray)
        assert result.shape == sample_image.shape
        assert result.dtype == sample_image.dtype

        # Images should not be identical (timestamp added)
        assert not np.array_equal(result, sample_image)

    def test_overlay_without_timestamp(self, sample_image):
        """Test timestamp overlay without provided timestamp."""
        overlay = TimestampOverlay(position=(10, 30))
        result = overlay.overlay(sample_image)

        assert result is not None
        assert isinstance(result, np.ndarray)
        assert result.shape == sample_image.shape

    def test_overlay_empty_image(self):
        """Test timestamp overlay on empty image."""
        overlay = TimestampOverlay()
        empty_image = np.array([], dtype=np.ndarray).reshape(0, 0, 3)
        result = overlay.overlay(empty_image)

        assert result is not None
        assert result.size == 0

    def test_overlay_none_image(self):
        """Test timestamp overlay on None image."""
        overlay = TimestampOverlay()
        result = overlay.overlay(None)

        assert result is None

    def test_overlay_with_background(self, sample_image):
        """Test timestamp overlay with background rectangle."""
        overlay = TimestampOverlay(position=(10, 30))
        result = overlay.overlay(sample_image)

        # The result should have timestamp text
        assert result is not None

    def test_set_parameters(self):
        """Test setting parameters."""
        overlay = TimestampOverlay()

        new_params = {
            "position": [50, 100],
            "font_scale": 1.5,
            "color": [0, 255, 0],
            "thickness": 3,
            "font": cv2.FONT_HERSHEY_COMPLEX,
            "format_str": "%H:%M:%S",
            "show_milliseconds": False
        }
        overlay.set_parameters(new_params)

        assert overlay.position == (50, 100)
        assert overlay.font_scale == 1.5
        assert overlay.color == (0, 255, 0)
        assert overlay.thickness == 3
        assert overlay.font == cv2.FONT_HERSHEY_COMPLEX
        assert overlay.format_str == "%H:%M:%S"
        assert overlay.show_milliseconds is False

    def test_get_parameters(self):
        """Test getting parameters."""
        overlay = TimestampOverlay(
            position=(50, 100),
            font_scale=1.5,
            color=(0, 255, 0),
            thickness=3,
            font=cv2.FONT_HERSHEY_COMPLEX,
            format_str="%H:%M:%S",
            show_milliseconds=False
        )

        params = overlay.get_parameters()
        assert params["position"] == (50, 100)
        assert params["font_scale"] == 1.5
        assert params["color"] == (0, 255, 0)
        assert params["thickness"] == 3
        assert params["font"] == cv2.FONT_HERSHEY_COMPLEX
        assert params["format_str"] == "%H:%M:%S"
        assert params["show_milliseconds"] is False

    def test_get_current_timestamp(self):
        """Test getting current formatted timestamp."""
        overlay = TimestampOverlay(show_milliseconds=True)
        timestamp_str = overlay.get_current_timestamp()

        assert isinstance(timestamp_str, str)
        assert len(timestamp_str) > 0

        # Test without milliseconds
        overlay.show_milliseconds = False
        timestamp_str_no_ms = overlay.get_current_timestamp()
        assert isinstance(timestamp_str_no_ms, str)
        assert '.' not in timestamp_str_no_ms  # Should not contain milliseconds


class TestImageProcessor:
    """Tests for ImageProcessor class."""

    def test_initialization_default(self):
        """Test default initialization."""
        processor = ImageProcessor()
        assert processor.binarization is not None
        assert processor.timestamp is not None
        assert processor.config == {}
        assert processor.frame_count == 0
        assert processor.processing_times == []

    def test_initialization_with_config(self):
        """Test initialization with configuration."""
        config = {
            "binarization": {
                "method": "adaptive_gaussian",
                "threshold": 100
            },
            "timestamp": {
                "position": [50, 100],
                "font_scale": 1.0
            }
        }
        processor = ImageProcessor(config)

        assert processor.binarization.method == BinarizationMethod.ADAPTIVE_GAUSSIAN
        assert processor.binarization.threshold == 100
        assert processor.timestamp.position == (50, 100)
        assert processor.timestamp.font_scale == 1.0
        assert processor.config == config

    def test_process_basic(self, sample_image):
        """Test basic image processing."""
        processor = ImageProcessor()
        result = processor.process(sample_image)

        assert result is not None
        assert isinstance(result, np.ndarray)
        # Result should be 3-channel for display
        assert len(result.shape) == 3
        assert result.shape[2] == 3

        assert processor.frame_count == 1
        assert len(processor.processing_times) == 1

    def test_process_with_intermediate_results(self, sample_image):
        """Test image processing with intermediate results."""
        processor = ImageProcessor()
        binary_display, image_with_timestamp, binary_image = processor.process(
            sample_image, return_intermediate=True
        )

        assert binary_display is not None
        assert image_with_timestamp is not None
        assert binary_image is not None

        # Check shapes
        assert len(binary_display.shape) == 3  # 3-channel display
        assert len(image_with_timestamp.shape) == 3  # 3-channel with timestamp
        assert len(binary_image.shape) == 2  # Binary image is grayscale

    def test_process_empty_image(self):
        """Test processing empty image."""
        processor = ImageProcessor()
        empty_image = np.array([], dtype=np.uint8).reshape(0, 0, 3)
        result = processor.process(empty_image)

        assert result is not None
        assert result.size == 0

    def test_set_parameters(self):
        """Test setting parameters."""
        processor = ImageProcessor()

        params = {
            "binarization": {
                "method": "adaptive_mean",
                "threshold": 150
            },
            "timestamp": {
                "position": [20, 40],
                "font_scale": 1.2
            }
        }
        processor.set_parameters(params)

        assert processor.binarization.method == BinarizationMethod.ADAPTIVE_MEAN
        assert processor.binarization.threshold == 150
        assert processor.timestamp.position == (20, 40)
        assert processor.timestamp.font_scale == 1.2
        assert "binarization" in processor.config
        assert "timestamp" in processor.config

    def test_get_parameters(self):
        """Test getting parameters."""
        config = {
            "binarization": {
                "method": "adaptive_gaussian",
                "threshold": 100
            },
            "timestamp": {
                "position": [50, 100],
                "font_scale": 1.0
            }
        }
        processor = ImageProcessor(config)

        params = processor.get_parameters()
        assert params["binarization"]["method"] == "adaptive_gaussian"
        assert params["binarization"]["threshold"] == 100
        assert params["timestamp"]["position"] == (50, 100)
        assert params["timestamp"]["font_scale"] == 1.0
        assert "config" in params

    def test_get_statistics(self, sample_image):
        """Test getting processing statistics."""
        processor = ImageProcessor()

        # Process some images
        for _ in range(3):
            processor.process(sample_image)

        stats = processor.get_statistics()
        assert stats["frame_count"] == 3
        assert stats["avg_processing_time"] > 0
        assert stats["min_processing_time"] > 0
        assert stats["max_processing_time"] > 0
        assert stats["last_timestamp"] is not None

    def test_get_processing_pipeline(self):
        """Test getting processing pipeline description."""
        processor = ImageProcessor()
        pipeline = processor.get_processing_pipeline()

        assert isinstance(pipeline, str)
        assert "Processing Pipeline" in pipeline
        assert "Timestamp Overlay" in pipeline
        assert "Binarization" in pipeline

    def test_save_processed_image(self, sample_image, temp_output_dir):
        """Test saving processed image."""
        import os
        processor = ImageProcessor()
        result = processor.process(sample_image)

        output_path = os.path.join(temp_output_dir, "test_output.jpg")
        success = processor.save_processed_image(result, output_path)

        assert success is True
        assert os.path.exists(output_path)

        # Verify the saved image can be loaded
        saved_image = cv2.imread(output_path)
        assert saved_image is not None
        assert saved_image.shape == result.shape

    def test_save_empty_image(self, temp_output_dir):
        """Test saving empty image."""
        import os
        processor = ImageProcessor()
        empty_image = np.array([], dtype=np.uint8).reshape(0, 0, 3)

        output_path = os.path.join(temp_output_dir, "empty_output.jpg")
        success = processor.save_processed_image(empty_image, output_path)

        assert success is False
        assert not os.path.exists(output_path)


def test_create_image_processor():
    """Test factory function for creating image processors."""
    config = {
        "binarization": {
            "method": "adaptive_gaussian",
            "threshold": 100
        }
    }
    processor = create_image_processor(config)

    assert isinstance(processor, ImageProcessor)
    assert processor.binarization.method == BinarizationMethod.ADAPTIVE_GAUSSIAN
    assert processor.binarization.threshold == 100