"""
Tests for main application module.
"""

import pytest
import sys
import time
from unittest.mock import Mock, patch, MagicMock, call

from src.main import CameraImageProcessor
from camera.camera_capture import CameraCapture
from image_processing.image_processor import ImageProcessor
from ui.display import ImageDisplay, UIEvent
from utils.config_loader import ConfigManager
from utils.file_io import FileManager


class TestCameraImageProcessor:
    """Tests for CameraImageProcessor class."""

    @patch('src.main.ConfigManager')
    @patch('src.main.FileManager')
    @patch('src.main.CameraCapture')
    @patch('src.main.ImageProcessor')
    @patch('src.main.ImageDisplay')
    def test_initialization(self, mock_display, mock_processor,
                           mock_camera, mock_file_manager, mock_config_manager):
        """Test initialization."""
        # Mock config
        mock_config = Mock()
        mock_config.validate.return_value = True
        mock_config.get.side_effect = lambda key, default=None: {
            "system.save_path": "data/output",
            "camera.device_id": 0,
            "camera.max_retries": 3,
            "camera.retry_delay": 1.0,
            "ui.window_width": 1280,
            "ui.window_height": 480,
            "ui.window_title": "Camera Image Processing",
            "ui.refresh_rate": 30,
        }.get(key, default)
        mock_config_manager.return_value = mock_config

        # Mock camera
        mock_camera_instance = Mock()
        mock_camera_instance.open.return_value = True
        mock_camera.return_value = mock_camera_instance

        # Create processor
        processor = CameraImageProcessor("test_config.yaml")

        assert processor.config_path == "test_config.yaml"
        assert processor.camera is None
        assert processor.image_processor is None
        assert processor.ui is None
        assert processor.file_manager is None
        assert not processor.is_running
        assert processor.frame_count == 0
        assert processor.processing_enabled is True
        assert processor.save_next_frame is False

    @patch('src.main.setup_logging')
    @patch('src.main.ConfigManager')
    @patch('src.main.FileManager')
    @patch('src.main.CameraCapture')
    @patch('src.main.create_image_processor')
    @patch('src.main.ImageDisplay')
    def test_initialize_success(self, mock_display, mock_create_processor,
                               mock_camera, mock_file_manager, mock_config_manager,
                               mock_setup_logging):
        """Test successful initialization."""
        # Mock config
        mock_config = Mock()
        mock_config.validate.return_value = True
        mock_config.get.side_effect = lambda key, default=None: {
            "system.save_path": "data/output",
            "system.log_level": "INFO",
            "camera.device_id": 0,
            "camera.max_retries": 3,
            "camera.retry_delay": 1.0,
            "camera.width": 640,
            "camera.height": 480,
            "camera.fps": 30,
            "ui.window_width": 1280,
            "ui.window_height": 480,
            "ui.window_title": "Camera Image Processing",
            "ui.refresh_rate": 30,
        }.get(key, default)
        mock_config_manager.return_value = mock_config

        # Mock camera
        mock_camera_instance = Mock()
        mock_camera_instance.open.return_value = True
        mock_camera_instance.PROP_FRAME_WIDTH = 3
        mock_camera_instance.PROP_FRAME_HEIGHT = 4
        mock_camera_instance.PROP_FPS = 5
        mock_camera_instance.PROP_BRIGHTNESS = 10
        mock_camera_instance.PROP_CONTRAST = 11
        mock_camera.return_value = mock_camera_instance

        # Mock file manager
        mock_file_manager_instance = Mock()
        mock_file_manager.return_value = mock_file_manager_instance

        # Mock image processor
        mock_processor_instance = Mock()
        mock_create_processor.return_value = mock_processor_instance

        # Mock UI
        mock_display_instance = Mock()
        mock_display.return_value = mock_display_instance

        # Create and initialize processor
        processor = CameraImageProcessor()
        success = processor.initialize()

        assert success is True
        assert processor.config == mock_config
        assert processor.camera == mock_camera_instance
        assert processor.image_processor == mock_processor_instance
        assert processor.ui == mock_display_instance
        assert processor.file_manager == mock_file_manager_instance

        # Verify calls
        mock_camera_instance.open.assert_called_once_with(0)
        mock_camera_instance.set_property.assert_any_call(3, 640)  # width
        mock_camera_instance.set_property.assert_any_call(4, 480)  # height
        mock_camera_instance.set_property.assert_any_call(5, 30)   # fps

    @patch('src.main.ConfigManager')
    def test_initialize_config_validation_failed(self, mock_config_manager):
        """Test initialization with config validation failure."""
        # Mock config that fails validation
        mock_config = Mock()
        mock_config.validate.return_value = False
        mock_config_manager.return_value = mock_config

        processor = CameraImageProcessor()
        success = processor.initialize()

        assert success is False

    @patch('src.main.ConfigManager')
    @patch('src.main.CameraCapture')
    def test_initialize_camera_open_failed(self, mock_camera, mock_config_manager):
        """Test initialization with camera open failure."""
        # Mock config
        mock_config = Mock()
        mock_config.validate.return_value = True
        mock_config.get.return_value = None
        mock_config_manager.return_value = mock_config

        # Mock camera that fails to open
        mock_camera_instance = Mock()
        mock_camera_instance.open.return_value = False
        mock_camera.return_value = mock_camera_instance

        processor = CameraImageProcessor()
        success = processor.initialize()

        assert success is False

    @patch('src.main.setup_logging')
    @patch('src.main.ConfigManager')
    @patch('src.main.FileManager')
    @patch('src.main.CameraCapture')
    @patch('src.main.create_image_processor')
    @patch('src.main.ImageDisplay')
    def test_configure_camera(self, mock_display, mock_create_processor,
                             mock_camera, mock_file_manager, mock_config_manager,
                             mock_setup_logging):
        """Test camera configuration."""
        # Mock camera
        mock_camera_instance = Mock()
        mock_camera_instance.PROP_FRAME_WIDTH = 1
        mock_camera_instance.PROP_FRAME_HEIGHT = 2
        mock_camera_instance.PROP_FPS = 3
        mock_camera_instance.PROP_BRIGHTNESS = 10
        mock_camera_instance.PROP_CONTRAST = 11
        mock_camera.return_value = mock_camera_instance

        # Create processor
        processor = CameraImageProcessor()
        processor.camera = mock_camera_instance

        # Test configuration
        camera_config = {
            "width": 800,
            "height": 600,
            "fps": 25,
            "brightness": 0.7,
            "contrast": 0.8
        }
        processor._configure_camera(camera_config)

        # Verify property settings
        expected_calls = [
            call(1, 800),  # width
            call(2, 600),  # height
            call(3, 25),   # fps
            call(10, 0.7), # brightness
            call(11, 0.8)  # contrast
        ]
        mock_camera_instance.set_property.assert_has_calls(expected_calls, any_order=True)

    @patch('src.main.setup_logging')
    @patch('src.main.ConfigManager')
    @patch('src.main.FileManager')
    @patch('src.main.CameraCapture')
    @patch('src.main.create_image_processor')
    @patch('src.main.ImageDisplay')
    def test_process_events(self, mock_display, mock_create_processor,
                           mock_camera, mock_file_manager, mock_config_manager,
                           mock_setup_logging):
        """Test event processing."""
        # Mock UI
        mock_ui_instance = Mock()
        mock_ui_instance.get_events.side_effect = [
            [UIEvent.SAVE_FRAME, UIEvent.TOGGLE_PROCESSING],
            [UIEvent.INCREASE_THRESHOLD],
            [UIEvent.DECREASE_THRESHOLD],
            [UIEvent.CHANGE_METHOD],
            [UIEvent.TOGGLE_TIMESTAMP],
            [UIEvent.QUIT]
        ]
        mock_display.return_value = mock_ui_instance

        # Mock image processor
        mock_processor_instance = Mock()
        mock_processor_instance.binarization.method.value = "global"
        mock_processor_instance.binarization.threshold = 128
        mock_processor_instance.binarization.get_methods.return_value = ["global", "adaptive_mean"]
        mock_create_processor.return_value = mock_processor_instance

        # Mock config
        mock_config = Mock()
        mock_config.get.return_value = True  # show_milliseconds
        mock_config.set.return_value = True
        mock_config.validate.return_value = True
        mock_config_manager.return_value = mock_config

        # Create and initialize processor
        processor = CameraImageProcessor()
        processor.ui = mock_ui_instance
        processor.image_processor = mock_processor_instance
        processor.config = mock_config
        processor.is_running = True

        # Process events
        processor._process_events()  # SAVE_FRAME, TOGGLE_PROCESSING
        assert processor.save_next_frame is True
        assert processor.processing_enabled is False

        processor._process_events()  # INCREASE_THRESHOLD
        mock_processor_instance.set_parameters.assert_called_with({
            "binarization": {"threshold": 138}
        })

        processor._process_events()  # DECREASE_THRESHOLD
        mock_processor_instance.set_parameters.assert_called_with({
            "binarization": {"threshold": 118}
        })

        processor._process_events()  # CHANGE_METHOD
        mock_processor_instance.set_parameters.assert_called_with({
            "binarization": {"method": "adaptive_mean"}
        })

        processor._process_events()  # TOGGLE_TIMESTAMP
        mock_config.set.assert_called_with("processing.timestamp.show_milliseconds", False)

        processor._process_events()  # QUIT
        assert processor.is_running is False

    @patch('src.main.datetime')
    @patch('src.main.FileManager')
    def test_save_current_frame(self, mock_file_manager, mock_datetime):
        """Test saving current frame."""
        # Mock datetime
        mock_now = Mock()
        mock_now.strftime.return_value = "20230101_120000"
        mock_datetime.now.return_value = mock_now

        # Mock file manager
        mock_file_manager_instance = Mock()
        mock_file_manager_instance.save_image.side_effect = [
            "/path/to/original.jpg",
            "/path/to/processed.jpg"
        ]
        mock_file_manager.return_value = mock_file_manager_instance

        # Test images
        original_image = Mock()
        processed_image = Mock()

        # Create processor
        processor = CameraImageProcessor()
        processor.file_manager = mock_file_manager_instance
        processor.stats = {"frames_saved": 0, "errors": 0}
        processor.ui = Mock()

        # Save frame
        processor._save_current_frame(original_image, processed_image)

        # Verify calls
        mock_file_manager_instance.save_image.assert_any_call(
            original_image,
            filename="original_20230101_120000",
            subdirectory="output",
            timestamp=False
        )
        mock_file_manager_instance.save_image.assert_any_call(
            processed_image,
            filename="processed_20230101_120000",
            subdirectory="output",
            timestamp=False
        )

        assert processor.stats["frames_saved"] == 1
        processor.ui.update_status.assert_called_once()

    @patch('src.main.datetime')
    @patch('src.main.FileManager')
    def test_save_current_frame_failure(self, mock_file_manager, mock_datetime):
        """Test saving current frame with failure."""
        # Mock datetime
        mock_now = Mock()
        mock_now.strftime.return_value = "20230101_120000"
        mock_datetime.now.return_value = mock_now

        # Mock file manager that fails
        mock_file_manager_instance = Mock()
        mock_file_manager_instance.save_image.side_effect = [None, None]  # Both fail
        mock_file_manager.return_value = mock_file_manager_instance

        # Test images
        original_image = Mock()
        processed_image = Mock()

        # Create processor
        processor = CameraImageProcessor()
        processor.file_manager = mock_file_manager_instance
        processor.stats = {"frames_saved": 0, "errors": 0}
        processor.ui = Mock()

        # Save frame (should fail)
        processor._save_current_frame(original_image, processed_image)

        assert processor.stats["frames_saved"] == 0
        processor.ui.update_status.assert_not_called()

    @patch('src.main.time')
    def test_update_statistics(self, mock_time):
        """Test updating statistics."""
        # Mock time
        mock_time.time.side_effect = [100.0, 110.0]  # start, current

        # Create processor
        processor = CameraImageProcessor()
        processor.start_time = 100.0
        processor.frame_count = 50

        # Update statistics
        processor._update_statistics()

        assert processor.stats["frames_processed"] == 50
        assert processor.stats["avg_fps"] == 5.0  # 50 frames / 10 seconds

    @patch('src.main.CameraCapture')
    @patch('src.main.ImageProcessor')
    @patch('src.main.ImageDisplay')
    def test_update_status(self, mock_display, mock_processor_class, mock_camera_class):
        """Test updating status."""
        # Mock camera
        mock_camera_instance = Mock()
        mock_camera_instance.get_frame_size.return_value = (640, 480)
        mock_camera_instance.get_property.return_value = 30.0
        mock_camera_instance.PROP_FPS = 5
        mock_camera_class.return_value = mock_camera_instance

        # Mock image processor
        mock_processor_instance = Mock()
        mock_processor_instance.binarization.method.value = "global"
        mock_processor_instance.binarization.threshold = 128
        mock_processor_instance.get_statistics.return_value = {
            "avg_processing_time": 0.01
        }
        mock_processor_instance.get_processing_pipeline.return_value = "Test pipeline"
        mock_processor_class.return_value = mock_processor_instance

        # Mock UI
        mock_ui_instance = Mock()
        mock_display.return_value = mock_ui_instance

        # Create processor
        processor = CameraImageProcessor()
        processor.camera = mock_camera_instance
        processor.image_processor = mock_processor_instance
        processor.ui = mock_ui_instance
        processor.frame_count = 100
        processor.stats = {
            "avg_fps": 25.5,
            "frames_saved": 10
        }
        processor.processing_enabled = True

        # Update status
        processor._update_status()

        # Verify UI status update
        mock_ui_instance.update_status.assert_called_once()
        status_args = mock_ui_instance.update_status.call_args[0][0]

        expected_keys = ["Camera", "FPS", "Frames", "Saved", "Processing", "Method", "Threshold"]
        for key in expected_keys:
            assert key in status_args

    def test_signal_handler(self):
        """Test signal handler."""
        processor = CameraImageProcessor()
        processor.is_running = True

        # Send signal
        processor._signal_handler(signal.SIGINT, None)

        assert processor.is_running is False

    @patch('src.main.CameraCapture')
    @patch('src.main.ImageDisplay')
    @patch('src.main.FileManager')
    @patch('src.main.ConfigManager')
    def test_shutdown(self, mock_config_manager, mock_file_manager,
                     mock_display, mock_camera_class):
        """Test application shutdown."""
        # Mock time for elapsed time calculation
        import time
        original_time = time.time
        time.time = lambda: 200.0

        try:
            # Mock components
            mock_camera_instance = Mock()
            mock_camera_class.return_value = mock_camera_instance

            mock_ui_instance = Mock()
            mock_display.return_value = mock_ui_instance

            mock_file_manager_instance = Mock()
            mock_file_manager_instance.cleanup_old_files.return_value = 5
            mock_file_manager.return_value = mock_file_manager_instance

            mock_config_instance = Mock()
            mock_config_manager.return_value = mock_config_instance

            # Create processor
            processor = CameraImageProcessor()
            processor.camera = mock_camera_instance
            processor.ui = mock_ui_instance
            processor.file_manager = mock_file_manager_instance
            processor.config = mock_config_instance
            processor.start_time = 100.0
            processor.frame_count = 150
            processor.stats = {
                "frames_saved": 10,
                "errors": 2
            }

            # Shutdown
            processor.shutdown()

            # Verify cleanup
            mock_ui_instance.close.assert_called_once()
            mock_camera_instance.close.assert_called_once()
            mock_file_manager_instance.cleanup_old_files.assert_called_once_with(
                max_files=100, max_age_days=7
            )
            mock_config_instance.save.assert_called_once()

        finally:
            # Restore time
            time.time = original_time


class TestMainFunction:
    """Tests for main() function."""

    @patch('src.main.CameraImageProcessor')
    def test_main_success(self, mock_processor_class):
        """Test main function with success."""
        # Mock processor
        mock_processor_instance = Mock()
        mock_processor_instance.run.return_value = None
        mock_processor_class.return_value = mock_processor_instance

        # Run main with test arguments
        from src.main import main
        exit_code = main()

        assert exit_code == 0
        mock_processor_class.assert_called_once_with("config/config.yaml")
        mock_processor_instance.run.assert_called_once()
        mock_processor_instance.shutdown.assert_called_once()

    @patch('src.main.CameraImageProcessor')
    def test_main_with_config_argument(self, mock_processor_class):
        """Test main function with config file argument."""
        # Mock processor
        mock_processor_instance = Mock()
        mock_processor_instance.run.return_value = None
        mock_processor_class.return_value = mock_processor_instance

        # Run main with custom config path
        import sys
        original_argv = sys.argv
        sys.argv = ["main.py", "custom_config.yaml"]

        try:
            from src.main import main
            exit_code = main()

            assert exit_code == 0
            mock_processor_class.assert_called_once_with("custom_config.yaml")
        finally:
            sys.argv = original_argv

    @patch('src.main.CameraImageProcessor')
    def test_main_exception(self, mock_processor_class):
        """Test main function with exception."""
        # Mock processor that raises exception
        mock_processor_instance = Mock()
        mock_processor_instance.run.side_effect = Exception("Test error")
        mock_processor_class.return_value = mock_processor_instance

        from src.main import main
        exit_code = main()

        assert exit_code == 1
        mock_processor_instance.shutdown.assert_called_once()


# Note: The actual run() method is complex and involves a main loop.
# Full testing would require more extensive mocking of all dependencies.
# These tests cover the critical paths and error conditions.