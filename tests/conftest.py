"""
Pytest configuration and fixtures for Camera Image Processing System.
"""

import pytest
import numpy as np
import cv2
import tempfile
import yaml
from pathlib import Path


@pytest.fixture
def sample_image():
    """Create a sample test image."""
    # Create a simple test image: gradient from black to white
    height, width = 100, 100
    image = np.zeros((height, width, 3), dtype=np.uint8)

    # Create gradient
    for i in range(width):
        value = int(255 * i / width)
        image[:, i] = [value, value, value]

    return image


@pytest.fixture
def sample_grayscale_image():
    """Create a sample grayscale test image."""
    height, width = 100, 100
    image = np.zeros((height, width), dtype=np.uint8)

    # Create gradient
    for i in range(width):
        value = int(255 * i / width)
        image[:, i] = value

    return image


@pytest.fixture
def sample_binary_image():
    """Create a sample binary test image."""
    height, width = 100, 100
    image = np.zeros((height, width), dtype=np.uint8)

    # Create checkerboard pattern
    for i in range(height):
        for j in range(width):
            if (i // 20 + j // 20) % 2 == 0:
                image[i, j] = 255

    return image


@pytest.fixture
def temp_config_file():
    """Create a temporary configuration file for testing."""
    config = {
        "camera": {
            "device_id": 0,
            "width": 640,
            "height": 480,
            "fps": 30,
        },
        "processing": {
            "binarization": {
                "method": "global",
                "threshold": 128,
                "max_value": 255,
            },
            "timestamp": {
                "position": [10, 30],
                "font_scale": 0.7,
                "color": [255, 255, 255],
            },
        },
        "ui": {
            "window_width": 1280,
            "window_height": 480,
            "refresh_rate": 30,
        },
        "system": {
            "save_path": "test_output",
            "log_level": "DEBUG",
        },
    }

    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
        yaml.dump(config, f)
        temp_path = f.name

    yield temp_path

    # Cleanup
    Path(temp_path).unlink(missing_ok=True)


@pytest.fixture
def temp_output_dir():
    """Create a temporary output directory for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir


@pytest.fixture
def mock_camera(sample_image):
    """Create a mock camera for testing."""
    class MockCamera:
        def __init__(self):
            self.is_opened_flag = True
            self.frame_count = 0
            self.test_image = sample_image

        def open(self, device_id=0):
            self.is_opened_flag = True
            return True

        def close(self):
            self.is_opened_flag = False

        def read_frame(self):
            if self.is_opened_flag:
                self.frame_count += 1
                return self.test_image.copy()
            return None

        def is_opened(self):
            return self.is_opened_flag

        def set_property(self, prop_id, value):
            return True

        def get_property(self, prop_id):
            if prop_id == cv2.CAP_PROP_FRAME_WIDTH:
                return 640
            elif prop_id == cv2.CAP_PROP_FRAME_HEIGHT:
                return 480
            elif prop_id == cv2.CAP_PROP_FPS:
                return 30.0
            return 0.0

    return MockCamera()


@pytest.fixture
def mock_ui():
    """Create a mock UI for testing."""
    class MockUI:
        def __init__(self):
            self.is_running_flag = True
            self.events = []
            self.last_display = None
            self.last_status = None

        def update_display(self, original, processed):
            self.last_display = (original, processed)

        def update_status(self, status):
            self.last_status = status

        def get_events(self):
            events = self.events.copy()
            self.events.clear()
            return events

        def is_running(self):
            return self.is_running_flag

        def close(self):
            self.is_running_flag = False

        def start(self):
            self.is_running_flag = True

    return MockUI()