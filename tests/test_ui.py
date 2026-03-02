"""
Tests for UI module.
Note: These tests mock Pygame to avoid requiring a display.
"""

import pytest
import numpy as np
from unittest.mock import Mock, patch, MagicMock

from ui.display import ImageDisplay, UIEvent, UIInterface


class TestUIInterface:
    """Tests for UIInterface abstract class."""

    def test_interface_definition(self):
        """Test that UIInterface defines required methods."""
        methods = UIInterface.__abstractmethods__
        expected_methods = {
            'update_display',
            'update_status',
            'get_events',
            'is_running',
            'close'
        }
        assert methods == expected_methods

        # Verify abstract class cannot be instantiated
        with pytest.raises(TypeError):
            UIInterface()


class TestUIEvent:
    """Tests for UIEvent enumeration."""

    def test_event_values(self):
        """Test UIEvent enumeration values."""
        events = list(UIEvent)
        expected_events = [
            UIEvent.QUIT,
            UIEvent.SAVE_FRAME,
            UIEvent.TOGGLE_PROCESSING,
            UIEvent.INCREASE_THRESHOLD,
            UIEvent.DECREASE_THRESHOLD,
            UIEvent.CHANGE_METHOD,
            UIEvent.TOGGLE_TIMESTAMP,
        ]

        assert set(events) == set(expected_events)
        assert len(events) == len(expected_events)

        # Check string values
        assert UIEvent.QUIT.value == "quit"
        assert UIEvent.SAVE_FRAME.value == "save_frame"
        assert UIEvent.TOGGLE_PROCESSING.value == "toggle_processing"


class TestImageDisplay:
    """Tests for ImageDisplay class."""

    @patch('ui.display.pygame.init')
    @patch('ui.display.pygame.display.set_mode')
    @patch('ui.display.pygame.display.set_caption')
    @patch('ui.display.pygame.font.SysFont')
    def test_initialization(self, mock_font, mock_set_caption,
                           mock_set_mode, mock_pygame_init):
        """Test ImageDisplay initialization."""
        # Mock font
        mock_font_instance = Mock()
        mock_font.return_value = mock_font_instance

        # Mock display
        mock_display = Mock()
        mock_set_mode.return_value = mock_display

        # Create display
        display = ImageDisplay(
            window_size=(800, 600),
            window_title="Test Display",
            refresh_rate=60
        )

        # Verify initialization
        mock_pygame_init.assert_called_once()
        mock_set_mode.assert_called_once_with((800, 600))
        mock_set_caption.assert_called_once_with("Test Display")
        mock_font.assert_any_call('Arial', 16)
        mock_font.assert_any_call('Arial', 24, bold=True)

        assert display.window_size == (800, 600)
        assert display.window_title == "Test Display"
        assert display.refresh_rate == 60
        assert display.screen == mock_display
        assert display.font == mock_font_instance
        assert display.title_font == mock_font_instance
        assert not display._is_running
        assert display.frame_count == 0

    @patch('ui.display.pygame.init')
    @patch('ui.display.pygame.display.set_mode')
    @patch('ui.display.pygame.display.set_caption')
    @patch('ui.display.pygame.font.SysFont')
    def test_update_display(self, mock_font, mock_set_caption,
                           mock_set_mode, mock_pygame_init):
        """Test update_display method (mocked)."""
        # Mock dependencies
        mock_screen = Mock()
        mock_set_mode.return_value = mock_screen
        mock_font_instance = Mock()
        mock_font.return_value = mock_font_instance

        # Mock font render
        mock_font_instance.render.return_value = Mock(get_rect=lambda: Mock(width=100, height=20))

        # Mock pygame.transform.scale
        with patch('ui.display.pygame.transform.scale') as mock_scale:
            mock_scale.return_value = Mock()

            # Mock pygame.draw.rect and other drawing functions
            with patch('ui.display.pygame.draw.rect') as mock_rect:
                with patch('ui.display.pygame.display.flip') as mock_flip:
                    with patch('ui.display.pygame.time.Clock') as mock_clock:
                        mock_clock_instance = Mock()
                        mock_clock.return_value = mock_clock_instance

                        # Create display and update
                        display = ImageDisplay(window_size=(800, 600))
                        display.screen = mock_screen

                        # Create test images
                        original = np.zeros((100, 100, 3), dtype=np.uint8)
                        processed = np.ones((100, 100, 3), dtype=np.uint8) * 255

                        # Update display
                        display.update_display(original, processed)

                        # Verify calls
                        assert display.original_image is original
                        assert display.processed_image is processed
                        assert display.frame_count == 1

                        # Verify drawing functions were called
                        mock_screen.fill.assert_called_once()
                        mock_scale.assert_called()
                        mock_screen.blit.assert_called()
                        mock_rect.assert_called()
                        mock_flip.assert_called_once()
                        mock_clock_instance.tick.assert_called_once_with(30)  # default refresh_rate

    @patch('ui.display.pygame.init')
    @patch('ui.display.pygame.display.set_mode')
    @patch('ui.display.pygame.display.set_caption')
    @patch('ui.display.pygame.font.SysFont')
    def test_update_display_none_images(self, mock_font, mock_set_caption,
                                       mock_set_mode, mock_pygame_init):
        """Test update_display with None images."""
        # Setup
        mock_screen = Mock()
        mock_set_mode.return_value = mock_screen

        display = ImageDisplay()
        display.screen = mock_screen

        # Update with None images
        display.update_display(None, None)

        # Should not crash, images should be None
        assert display.original_image is None
        assert display.processed_image is None
        assert display.frame_count == 0  # Should not increment

    @patch('ui.display.pygame.init')
    @patch('ui.display.pygame.display.set_mode')
    @patch('ui.display.pygame.display.set_caption')
    @patch('ui.display.pygame.font.SysFont')
    def test_update_status(self, mock_font, mock_set_caption,
                          mock_set_mode, mock_pygame_init):
        """Test update_status method."""
        display = ImageDisplay()
        display.status_info = {}

        # Update status
        status = {"fps": "30.0", "camera": "connected"}
        display.update_status(status)

        assert display.status_info == status

        # Update again (should merge)
        new_status = {"fps": "60.0", "resolution": "640x480"}
        display.update_status(new_status)

        assert display.status_info == {
            "fps": "60.0",  # Updated
            "camera": "connected",  # Still there
            "resolution": "640x480"  # Added
        }

    @patch('ui.display.pygame.init')
    @patch('ui.display.pygame.display.set_mode')
    @patch('ui.display.pygame.display.set_caption')
    @patch('ui.display.pygame.font.SysFont')
    @patch('ui.display.pygame.event.get')
    def test_get_events(self, mock_event_get, mock_font,
                       mock_set_caption, mock_set_mode, mock_pygame_init):
        """Test get_events method."""
        # Mock pygame events
        mock_quit_event = Mock(type=Mock(pygame_quit=256))
        mock_quit_event.type = 256  # pygame.QUIT

        mock_keydown_event = Mock(type=Mock(pygame_keydown=768))
        mock_keydown_event.type = 768  # pygame.KEYDOWN
        mock_keydown_event.key = Mock(pygame_k_q=113, pygame_k_escape=27,
                                      pygame_k_s=115, pygame_k_p=112,
                                      pygame_k_plus=61, pygame_k_minus=45,
                                      pygame_k_m=109, pygame_k_t=116)

        # Setup mock
        class MockKey:
            pass

        mock_key = MockKey()
        mock_key.K_q = 113
        mock_key.K_ESCAPE = 27
        mock_key.K_s = 115
        mock_key.K_p = 112
        mock_key.K_PLUS = 61
        mock_key.K_EQUALS = 61
        mock_key.K_MINUS = 45
        mock_key.K_m = 109
        mock_key.K_t = 116

        with patch('ui.display.pygame', Mock(K=mock_key)):
            # Test quit event
            mock_event_get.return_value = [mock_quit_event]
            display = ImageDisplay()
            events = display.get_events()

            assert events == [UIEvent.QUIT]

            # Test key events
            test_cases = [
                (113, UIEvent.QUIT),  # q
                (27, UIEvent.QUIT),   # ESC
                (115, UIEvent.SAVE_FRAME),  # s
                (112, UIEvent.TOGGLE_PROCESSING),  # p
                (61, UIEvent.INCREASE_THRESHOLD),  # + or =
                (45, UIEvent.DECREASE_THRESHOLD),  # -
                (109, UIEvent.CHANGE_METHOD),  # m
                (116, UIEvent.TOGGLE_TIMESTAMP),  # t
            ]

            for key_code, expected_event in test_cases:
                mock_keydown_event.key = key_code
                mock_event_get.return_value = [mock_keydown_event]
                events = display.get_events()
                assert events == [expected_event]

    @patch('ui.display.pygame.init')
    @patch('ui.display.pygame.display.set_mode')
    @patch('ui.display.pygame.display.set_caption')
    @patch('ui.display.pygame.font.SysFont')
    def test_is_running(self, mock_font, mock_set_caption,
                       mock_set_mode, mock_pygame_init):
        """Test is_running method."""
        display = ImageDisplay()

        # Initially not running
        assert display.is_running() is False

        # After start
        display.start()
        assert display.is_running() is True

        # After close
        display.close()
        assert display.is_running() is False

    @patch('ui.display.pygame.init')
    @patch('ui.display.pygame.display.set_mode')
    @patch('ui.display.pygame.display.set_caption')
    @patch('ui.display.pygame.font.SysFont')
    @patch('ui.display.pygame.quit')
    def test_close(self, mock_pygame_quit, mock_font,
                  mock_set_caption, mock_set_mode, mock_pygame_init):
        """Test close method."""
        display = ImageDisplay()
        display._is_running = True

        display.close()

        assert display._is_running is False
        mock_pygame_quit.assert_called_once()

    @patch('ui.display.pygame.init')
    @patch('ui.display.pygame.display.set_mode')
    @patch('ui.display.pygame.display.set_caption')
    @patch('ui.display.pygame.font.SysFont')
    def test_context_manager(self, mock_font, mock_set_caption,
                            mock_set_mode, mock_pygame_init):
        """Test context manager usage."""
        with patch.object(ImageDisplay, 'start') as mock_start:
            with patch.object(ImageDisplay, 'close') as mock_close:
                with ImageDisplay() as display:
                    assert isinstance(display, ImageDisplay)
                    mock_start.assert_called_once()

                mock_close.assert_called_once()

    @patch('ui.display.pygame.init')
    @patch('ui.display.pygame.display.set_mode')
    @patch('ui.display.pygame.display.set_caption')
    @patch('ui.display.pygame.font.SysFont')
    def test_calculate_fps(self, mock_font, mock_set_caption,
                          mock_set_mode, mock_pygame_init):
        """Test FPS calculation."""
        import datetime

        display = ImageDisplay()
        display.frame_count = 10
        display.last_update = datetime.datetime.now()

        # Mock datetime.now to return a time 0.1 seconds later
        with patch('ui.display.datetime') as mock_datetime:
            later_time = display.last_update + datetime.timedelta(seconds=0.1)
            mock_datetime.now.return_value = later_time

            fps = display._calculate_fps()
            assert fps == 10.0  # 1 / 0.1 = 10

        # Test with zero time difference
        display.last_update = datetime.datetime.now()
        fps = display._calculate_fps()
        assert fps == 0.0

        # Test with frame_count <= 1
        display.frame_count = 1
        fps = display._calculate_fps()
        assert fps == 0.0

    @patch('ui.display.pygame.init')
    @patch('ui.display.pygame.display.set_mode')
    @patch('ui.display.pygame.display.set_caption')
    @patch('ui.display.pygame.font.SysFont')
    def test_cv2_to_pygame(self, mock_font, mock_set_caption,
                          mock_set_mode, mock_pygame_init):
        """Test image conversion (requires cv2 mock)."""
        with patch('ui.display.cv2') as mock_cv2:
            # Mock cv2.cvtColor
            mock_cv2.cvtColor.return_value = np.zeros((100, 100, 3), dtype=np.uint8)

            # Mock pygame.surfarray.make_surface
            with patch('ui.display.pygame.surfarray.make_surface') as mock_make_surface:
                mock_make_surface.return_value = Mock()

                display = ImageDisplay()
                test_image = np.zeros((100, 100, 3), dtype=np.uint8)

                result = display._cv2_to_pygame(test_image)

                # Verify conversion
                mock_cv2.cvtColor.assert_called_once()
                mock_make_surface.assert_called_once()
                assert result is not None

            # Test grayscale image
            with patch('ui.display.pygame.surfarray.make_surface') as mock_make_surface:
                mock_make_surface.return_value = Mock()
                mock_cv2.reset_mock()

                grayscale_image = np.zeros((100, 100), dtype=np.uint8)
                display._cv2_to_pygame(grayscale_image)

                # Should also convert grayscale to RGB
                mock_cv2.cvtColor.assert_called_once()

    @patch('ui.display.pygame.init')
    @patch('ui.display.pygame.display.set_mode')
    @patch('ui.display.pygame.display.set_caption')
    @patch('ui.display.pygame.font.SysFont')
    def test_cv2_import_error(self, mock_font, mock_set_caption,
                             mock_set_mode, mock_pygame_init):
        """Test behavior when OpenCV is not available."""
        # Temporarily remove cv2 from the module
        import ui.display as display_module
        original_cv2 = display_module.cv2
        display_module.cv2 = None

        try:
            display = ImageDisplay()
            # Should not crash on initialization
            assert display is not None
        finally:
            # Restore cv2
            display_module.cv2 = original_cv2


if __name__ == "__main__":
    pytest.main([__file__, "-v"])