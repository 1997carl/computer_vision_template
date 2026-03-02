"""
Tests for camera module.
"""

import pytest
import numpy as np
import cv2
from unittest.mock import Mock, patch, MagicMock

from camera.camera_capture import CameraCapture, CameraInterface


class TestCameraInterface:
    """Tests for CameraInterface abstract class."""

    def test_interface_definition(self):
        """Test that CameraInterface defines required methods."""
        # Check that all abstract methods are defined
        methods = CameraInterface.__abstractmethods__
        expected_methods = {
            'open',
            'close',
            'read_frame',
            'set_property',
            'get_property',
            'is_opened'
        }
        assert methods == expected_methods

        # Verify abstract class cannot be instantiated
        with pytest.raises(TypeError):
            CameraInterface()


class TestCameraCapture:
    """Tests for CameraCapture class."""

    @patch('camera.camera_capture.cv2.VideoCapture')
    def test_initialization(self, mock_video_capture):
        """Test CameraCapture initialization."""
        mock_cap = Mock()
        mock_cap.isOpened.return_value = True
        mock_video_capture.return_value = mock_cap

        camera = CameraCapture(max_retries=5, retry_delay=0.1)
        assert camera.max_retries == 5
        assert camera.retry_delay == 0.1
        assert camera.cap is None
        assert camera.device_id == 0
        assert not camera._is_running

    @patch('camera.camera_capture.cv2.VideoCapture')
    def test_open_success(self, mock_video_capture):
        """Test successful camera opening."""
        mock_cap = Mock()
        mock_cap.isOpened.return_value = True
        mock_video_capture.return_value = mock_cap

        camera = CameraCapture()
        success = camera.open(device_id=0)

        assert success is True
        assert camera.cap == mock_cap
        assert camera._is_running is True
        mock_video_capture.assert_called_once_with(0)

        # Verify default properties are set
        expected_calls = [
            ((cv2.CAP_PROP_FRAME_WIDTH, 640),),
            ((cv2.CAP_PROP_FRAME_HEIGHT, 480),),
            ((cv2.CAP_PROP_FPS, 30),)
        ]
        for call_args in expected_calls:
            mock_cap.set.assert_any_call(*call_args)

    @patch('camera.camera_capture.cv2.VideoCapture')
    def test_open_failure(self, mock_video_capture):
        """Test camera opening failure."""
        mock_cap = Mock()
        mock_cap.isOpened.return_value = False
        mock_video_capture.return_value = mock_cap

        camera = CameraCapture(max_retries=2, retry_delay=0.01)
        success = camera.open()

        assert success is False
        assert camera.cap == mock_cap
        assert camera._is_running is False
        assert mock_video_capture.call_count == 2  # Should retry

    @patch('camera.camera_capture.cv2.VideoCapture')
    def test_open_with_exception(self, mock_video_capture):
        """Test camera opening with exception."""
        mock_video_capture.side_effect = Exception("Camera error")

        camera = CameraCapture(max_retries=1)
        success = camera.open()

        assert success is False
        assert camera.cap is None

    @patch('camera.camera_capture.cv2.VideoCapture')
    def test_close(self, mock_video_capture):
        """Test camera closing."""
        mock_cap = Mock()
        mock_cap.isOpened.return_value = True
        mock_cap.release = Mock()
        mock_video_capture.return_value = mock_cap

        camera = CameraCapture()
        camera.open()
        assert camera.is_opened() is True

        camera.close()

        mock_cap.release.assert_called_once()
        assert camera.cap is None
        assert camera._is_running is False
        assert camera.is_opened() is False

    def test_close_without_open(self):
        """Test closing camera that was never opened."""
        camera = CameraCapture()
        camera.close()  # Should not raise exception
        assert camera.cap is None

    @patch('camera.camera_capture.cv2.VideoCapture')
    def test_read_frame_success(self, mock_video_capture):
        """Test successful frame reading."""
        mock_cap = Mock()
        mock_cap.isOpened.return_value = True
        test_frame = np.zeros((480, 640, 3), dtype=np.uint8)
        mock_cap.read.return_value = (True, test_frame)
        mock_video_capture.return_value = mock_cap

        camera = CameraCapture()
        camera.open()
        frame = camera.read_frame()

        assert frame is not None
        assert isinstance(frame, np.ndarray)
        assert frame.shape == (480, 640, 3)
        assert camera.get_frame_count() == 1

    @patch('camera.camera_capture.cv2.VideoCapture')
    def test_read_frame_failure(self, mock_video_capture):
        """Test frame reading failure."""
        mock_cap = Mock()
        mock_cap.isOpened.return_value = True
        mock_cap.read.return_value = (False, None)
        mock_video_capture.return_value = mock_cap

        camera = CameraCapture()
        camera.open()
        frame = camera.read_frame()

        assert frame is None

    @patch('camera.camera_capture.cv2.VideoCapture')
    def test_read_frame_camera_not_opened(self, mock_video_capture):
        """Test frame reading when camera is not opened."""
        mock_cap = Mock()
        mock_cap.isOpened.return_value = False
        mock_video_capture.return_value = mock_cap

        camera = CameraCapture()
        # Don't call open()
        frame = camera.read_frame()

        assert frame is None

    @patch('camera.camera_capture.cv2.VideoCapture')
    def test_set_property(self, mock_video_capture):
        """Test setting camera property."""
        mock_cap = Mock()
        mock_cap.isOpened.return_value = True
        mock_cap.set.return_value = True
        mock_video_capture.return_value = mock_cap

        camera = CameraCapture()
        camera.open()

        success = camera.set_property(camera.PROP_BRIGHTNESS, 0.7)
        assert success is True
        mock_cap.set.assert_called_with(camera.PROP_BRIGHTNESS, 0.7)

    @patch('camera.camera_capture.cv2.VideoCapture')
    def test_set_property_camera_not_opened(self, mock_video_capture):
        """Test setting property when camera is not opened."""
        camera = CameraCapture()
        success = camera.set_property(camera.PROP_BRIGHTNESS, 0.7)

        assert success is False

    @patch('camera.camera_capture.cv2.VideoCapture')
    def test_get_property(self, mock_video_capture):
        """Test getting camera property."""
        mock_cap = Mock()
        mock_cap.isOpened.return_value = True
        mock_cap.get.return_value = 640.0
        mock_video_capture.return_value = mock_cap

        camera = CameraCapture()
        camera.open()

        value = camera.get_property(camera.PROP_FRAME_WIDTH)
        assert value == 640.0
        mock_cap.get.assert_called_with(camera.PROP_FRAME_WIDTH)

    @patch('camera.camera_capture.cv2.VideoCapture')
    def test_get_property_camera_not_opened(self, mock_video_capture):
        """Test getting property when camera is not opened."""
        camera = CameraCapture()
        value = camera.get_property(camera.PROP_FRAME_WIDTH)

        assert value == -1.0

    @patch('camera.camera_capture.cv2.VideoCapture')
    def test_get_frame_size(self, mock_video_capture):
        """Test getting frame size."""
        mock_cap = Mock()
        mock_cap.isOpened.return_value = True
        mock_cap.get.side_effect = [640.0, 480.0]
        mock_video_capture.return_value = mock_cap

        camera = CameraCapture()
        camera.open()

        width, height = camera.get_frame_size()
        assert width == 640
        assert height == 480

    @patch('camera.camera_capture.cv2.VideoCapture')
    def test_context_manager(self, mock_video_capture):
        """Test camera as context manager."""
        mock_cap = Mock()
        mock_cap.isOpened.return_value = True
        mock_cap.release = Mock()
        mock_video_capture.return_value = mock_cap

        with CameraCapture() as camera:
            assert camera.is_opened() is True

        mock_cap.release.assert_called_once()
        assert camera.is_opened() is False

    @patch('camera.camera_capture.cv2.VideoCapture')
    def test_reconnect(self, mock_video_capture):
        """Test camera reconnection."""
        mock_cap = Mock()
        mock_cap.isOpened.return_value = True
        mock_cap.read.return_value = (False, None)  # Simulate read failure
        mock_cap.release = Mock()
        mock_video_capture.return_value = mock_cap

        camera = CameraCapture()
        camera.open()

        # First read should fail and trigger reconnect
        frame = camera.read_frame()
        assert frame is None

        # Reconnect should have been called
        mock_cap.release.assert_called()
        assert mock_video_capture.call_count >= 2  # Initial open + reconnect

    def test_validate_property_constants(self):
        """Test that camera property constants are correctly defined."""
        camera = CameraCapture()

        # Check that OpenCV constants are accessible
        assert hasattr(camera, 'PROP_FRAME_WIDTH')
        assert hasattr(camera, 'PROP_FRAME_HEIGHT')
        assert hasattr(camera, 'PROP_FPS')
        assert hasattr(camera, 'PROP_BRIGHTNESS')
        assert hasattr(camera, 'PROP_CONTRAST')

        # Constants should be integers
        assert isinstance(camera.PROP_FRAME_WIDTH, int)
        assert isinstance(camera.PROP_FRAME_HEIGHT, int)
        assert isinstance(camera.PROP_FPS, int)

    @patch('camera.camera_capture.cv2.VideoCapture')
    def test_destructor(self, mock_video_capture):
        """Test camera destructor calls close."""
        mock_cap = Mock()
        mock_cap.isOpened.return_value = True
        mock_cap.release = Mock()
        mock_video_capture.return_value = mock_cap

        camera = CameraCapture()
        camera.open()
        assert camera.is_opened() is True

        # Simulate object deletion
        del camera

        # Give it a moment for destructor to run
        import gc
        gc.collect()

        # The release should have been called
        mock_cap.release.assert_called_once()