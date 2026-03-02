"""
User interface display module using Pygame.
"""

import pygame
import numpy as np
from typing import Optional, List, Dict, Any, Tuple
from enum import Enum
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class UIEvent(Enum):
    """UI event types."""
    QUIT = "quit"
    SAVE_FRAME = "save_frame"
    TOGGLE_PROCESSING = "toggle_processing"
    INCREASE_THRESHOLD = "increase_threshold"
    DECREASE_THRESHOLD = "decrease_threshold"
    CHANGE_METHOD = "change_method"
    TOGGLE_TIMESTAMP = "toggle_timestamp"


class UIInterface:
    """Abstract interface for UI components."""

    def update_display(self, original: np.ndarray, processed: np.ndarray) -> None:
        """Update display with original and processed images."""
        pass

    def update_status(self, status: Dict[str, str]) -> None:
        """Update status information."""
        pass

    def get_events(self) -> List[UIEvent]:
        """Get user input events."""
        pass

    def is_running(self) -> bool:
        """Check if UI is still running."""
        pass

    def close(self) -> None:
        """Close UI and release resources."""
        pass


class ImageDisplay(UIInterface):
    """Image display implementation using Pygame."""

    def __init__(self, window_size: Tuple[int, int] = (1280, 480),
                 window_title: str = "Camera Image Processing",
                 refresh_rate: int = 30):
        """
        Initialize image display.

        Args:
            window_size: Window size (width, height)
            window_title: Window title
            refresh_rate: Refresh rate in Hz
        """
        self.window_size = window_size
        self.window_title = window_title
        self.refresh_rate = refresh_rate
        self._is_running = False
        self._events = []

        # Pygame initialization
        pygame.init()
        self.screen = pygame.display.set_mode(window_size)
        pygame.display.set_caption(window_title)

        # Font initialization
        self.font = pygame.font.SysFont('Arial', 16)
        self.title_font = pygame.font.SysFont('Arial', 24, bold=True)

        # Colors
        self.colors = {
            'background': (40, 40, 40),
            'text': (255, 255, 255),
            'status_bg': (60, 60, 60),
            'border': (100, 100, 100),
        }

        # Display state
        self.original_image = None
        self.processed_image = None
        self.status_info = {}
        self.last_update = datetime.now()
        self.frame_count = 0

        # Control panel state
        self.show_controls = True
        self.show_timestamp = True

        logger.info(f"Initialized Pygame display with size {window_size}")

    def update_display(self, original: np.ndarray, processed: np.ndarray) -> None:
        """
        Update display with original and processed images.

        Args:
            original: Original image (BGR format)
            processed: Processed image (BGR format)
        """
        if original is None or processed is None:
            logger.warning("Cannot update display with None images")
            return

        try:
            self.original_image = original
            self.processed_image = processed
            self.frame_count += 1

            # Clear screen
            self.screen.fill(self.colors['background'])

            # Convert images to Pygame surfaces
            original_surface = self._cv2_to_pygame(original)
            processed_surface = self._cv2_to_pygame(processed)

            # Calculate positions
            padding = 20
            image_width = (self.window_size[0] - 3 * padding) // 2
            image_height = self.window_size[1] - 150  # Leave space for controls and status

            # Scale images to fit
            original_scaled = pygame.transform.scale(original_surface,
                                                     (image_width, image_height))
            processed_scaled = pygame.transform.scale(processed_surface,
                                                      (image_width, image_height))

            # Draw images
            self.screen.blit(original_scaled, (padding, 60))
            self.screen.blit(processed_scaled, (2 * padding + image_width, 60))

            # Draw titles
            original_title = self.title_font.render("Original Image", True, self.colors['text'])
            processed_title = self.title_font.render("Processed Image", True, self.colors['text'])

            self.screen.blit(original_title, (padding, 20))
            self.screen.blit(processed_title, (2 * padding + image_width, 20))

            # Draw borders
            pygame.draw.rect(self.screen, self.colors['border'],
                             (padding - 2, 58, image_width + 4, image_height + 4), 2)
            pygame.draw.rect(self.screen, self.colors['border'],
                             (2 * padding + image_width - 2, 58,
                              image_width + 4, image_height + 4), 2)

            # Draw control panel
            self._draw_control_panel()

            # Draw status bar
            self._draw_status_bar()

            # Update display
            pygame.display.flip()

            # Limit frame rate
            pygame.time.Clock().tick(self.refresh_rate)

            self.last_update = datetime.now()

        except Exception as e:
            logger.error(f"Error updating display: {e}")

    def _cv2_to_pygame(self, image: np.ndarray) -> pygame.Surface:
        """Convert OpenCV image to Pygame surface."""
        # OpenCV uses BGR, Pygame uses RGB
        if len(image.shape) == 3:
            rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        else:
            # Grayscale image
            rgb_image = cv2.cvtColor(image, cv2.COLOR_GRAY2RGB)

        # Convert to Pygame surface
        return pygame.surfarray.make_surface(rgb_image.swapaxes(0, 1))

    def _draw_control_panel(self) -> None:
        """Draw control panel with buttons and information."""
        if not self.show_controls:
            return

        panel_y = self.window_size[1] - 80
        panel_height = 60
        button_width = 120
        button_height = 30
        button_margin = 10

        # Draw panel background
        pygame.draw.rect(self.screen, self.colors['status_bg'],
                         (0, panel_y, self.window_size[0], panel_height))

        # Control buttons
        buttons = [
            {"text": "Save Frame (S)", "action": UIEvent.SAVE_FRAME, "x": 20},
            {"text": "Toggle Process (P)", "action": UIEvent.TOGGLE_PROCESSING, "x": 150},
            {"text": "Increase Thresh (+)", "action": UIEvent.INCREASE_THRESHOLD, "x": 280},
            {"text": "Decrease Thresh (-)", "action": UIEvent.DECREASE_THRESHOLD, "x": 410},
            {"text": "Change Method (M)", "action": UIEvent.CHANGE_METHOD, "x": 540},
            {"text": "Toggle Timestamp (T)", "action": UIEvent.TOGGLE_TIMESTAMP, "x": 670},
        ]

        for button in buttons:
            rect = pygame.Rect(button["x"], panel_y + 15, button_width, button_height)
            pygame.draw.rect(self.screen, (80, 80, 120), rect, border_radius=5)
            pygame.draw.rect(self.screen, (100, 100, 150), rect, 2, border_radius=5)

            text = self.font.render(button["text"], True, self.colors['text'])
            text_rect = text.get_rect(center=rect.center)
            self.screen.blit(text, text_rect)

    def _draw_status_bar(self) -> None:
        """Draw status bar at the bottom."""
        bar_y = self.window_size[1] - 20
        bar_height = 20

        # Draw status bar background
        pygame.draw.rect(self.screen, self.colors['status_bg'],
                         (0, bar_y, self.window_size[0], bar_height))

        # Prepare status text
        fps = self._calculate_fps()
        timestamp = datetime.now().strftime("%H:%M:%S")
        frame_text = f"Frame: {self.frame_count}"
        fps_text = f"FPS: {fps:.1f}"
        time_text = f"Time: {timestamp}"

        # Additional status info
        status_texts = [frame_text, fps_text, time_text]
        if self.status_info:
            for key, value in self.status_info.items():
                status_texts.append(f"{key}: {value}")

        # Draw status texts
        x_pos = 10
        for text_str in status_texts:
            text = self.font.render(text_str, True, self.colors['text'])
            self.screen.blit(text, (x_pos, bar_y))
            x_pos += text.get_width() + 20

    def _calculate_fps(self) -> float:
        """Calculate current FPS."""
        if self.frame_count <= 1:
            return 0.0

        time_diff = (datetime.now() - self.last_update).total_seconds()
        if time_diff > 0:
            return 1.0 / time_diff
        return 0.0

    def update_status(self, status: Dict[str, str]) -> None:
        """
        Update status information.

        Args:
            status: Dictionary of status key-value pairs
        """
        self.status_info.update(status)

    def get_events(self) -> List[UIEvent]:
        """
        Get user input events.

        Returns:
            List of UI events
        """
        events = []
        self._events.clear()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                events.append(UIEvent.QUIT)
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_q or event.key == pygame.K_ESCAPE:
                    events.append(UIEvent.QUIT)
                elif event.key == pygame.K_s:
                    events.append(UIEvent.SAVE_FRAME)
                elif event.key == pygame.K_p:
                    events.append(UIEvent.TOGGLE_PROCESSING)
                elif event.key == pygame.K_PLUS or event.key == pygame.K_EQUALS:
                    events.append(UIEvent.INCREASE_THRESHOLD)
                elif event.key == pygame.K_MINUS:
                    events.append(UIEvent.DECREASE_THRESHOLD)
                elif event.key == pygame.K_m:
                    events.append(UIEvent.CHANGE_METHOD)
                elif event.key == pygame.K_t:
                    events.append(UIEvent.TOGGLE_TIMESTAMP)

        self._events.extend(events)
        return events

    def is_running(self) -> bool:
        """
        Check if UI is still running.

        Returns:
            True if running, False otherwise
        """
        return self._is_running

    def close(self) -> None:
        """Close UI and release resources."""
        self._is_running = False
        pygame.quit()
        logger.info("Pygame display closed")

    def start(self) -> None:
        """Start the UI main loop."""
        self._is_running = True
        logger.info("Pygame display started")

    def __enter__(self):
        """Context manager entry."""
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()


# Import OpenCV here to avoid circular imports
try:
    import cv2
except ImportError:
    logger.warning("OpenCV not available, image conversion may fail")
    cv2 = None