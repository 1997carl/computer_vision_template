"""
Main application entry point for Camera Image Processing System.
"""

import sys
import time
import signal
from typing import Optional, Dict, Any
from datetime import datetime
import cv2

# Import project modules
from camera.camera_capture import CameraCapture
from image_processing.image_processor import ImageProcessor, create_image_processor
from ui.display import ImageDisplay, UIEvent
from utils.config_loader import ConfigManager
from utils.file_io import FileManager
from utils.logger import setup_logging, get_logger

logger = get_logger(__name__)


class CameraImageProcessor:
    """Main application controller."""

    def __init__(self, config_path: str = "config/config.yaml"):
        """
        Initialize the application.

        Args:
            config_path: Path to configuration file
        """
        self.config_path = config_path
        self.config = None
        self.camera = None
        self.image_processor = None
        self.ui = None
        self.file_manager = None
        self.is_running = False
        self.frame_count = 0
        self.processing_enabled = True
        self.save_next_frame = False

        # Statistics
        self.start_time = None
        self.stats = {
            "frames_processed": 0,
            "frames_saved": 0,
            "errors": 0,
            "avg_fps": 0.0,
        }

        # Signal handling for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

    def initialize(self) -> bool:
        """
        Initialize all components.

        Returns:
            True if initialization successful, False otherwise
        """
        try:
            logger.info("Initializing Camera Image Processing System")

            # Step 1: Load configuration
            self.config = ConfigManager(self.config_path)
            if not self.config.validate():
                logger.error("Configuration validation failed")
                return False

            # Step 2: Set up logging
            log_config = self.config.get("system", {})
            setup_logging(log_config)

            # Step 3: Initialize file manager
            save_path = self.config.get("system.save_path", "data/output")
            self.file_manager = FileManager()

            # Step 4: Initialize camera
            camera_config = self.config.get("camera", {})
            self.camera = CameraCapture(
                max_retries=camera_config.get("max_retries", 3),
                retry_delay=camera_config.get("retry_delay", 1.0)
            )

            if not self.camera.open(camera_config.get("device_id", 0)):
                logger.error("Failed to open camera")
                return False

            # Set camera properties
            self._configure_camera(camera_config)

            # Step 5: Initialize image processor
            processing_config = self.config.get("processing", {})
            self.image_processor = create_image_processor(processing_config)

            # Step 6: Initialize UI
            ui_config = self.config.get("ui", {})
            self.ui = ImageDisplay(
                window_size=(ui_config.get("window_width", 1280),
                            ui_config.get("window_height", 480)),
                window_title=ui_config.get("window_title", "Camera Image Processing"),
                refresh_rate=ui_config.get("refresh_rate", 30)
            )

            # Step 7: Update initial status
            self._update_status()

            logger.info("Initialization completed successfully")
            return True

        except Exception as e:
            logger.error(f"Initialization failed: {e}", exc_info=True)
            return False

    def _configure_camera(self, camera_config: Dict[str, Any]) -> None:
        """Configure camera with settings from config."""
        try:
            # Set resolution
            width = camera_config.get("width", 640)
            height = camera_config.get("height", 480)
            fps = camera_config.get("fps", 30)

            self.camera.set_property(self.camera.PROP_FRAME_WIDTH, width)
            self.camera.set_property(self.camera.PROP_FRAME_HEIGHT, height)
            self.camera.set_property(self.camera.PROP_FPS, fps)

            # Set other properties if available
            if "brightness" in camera_config:
                self.camera.set_property(self.camera.PROP_BRIGHTNESS,
                                        camera_config["brightness"])
            if "contrast" in camera_config:
                self.camera.set_property(self.camera.PROP_CONTRAST,
                                        camera_config["contrast"])

            logger.info(f"Camera configured: {width}x{height} @ {fps}fps")

        except Exception as e:
            logger.error(f"Error configuring camera: {e}")

    def run(self) -> None:
        """Run the main application loop."""
        if not self.initialize():
            logger.error("Failed to initialize application")
            return

        self.is_running = True
        self.start_time = time.time()
        logger.info("Starting main application loop")

        try:
            self.ui.start()

            while self.is_running and self.ui.is_running():
                # Process UI events
                self._process_events()

                # Capture frame
                frame = self.camera.read_frame()
                if frame is None:
                    logger.warning("Failed to capture frame")
                    time.sleep(0.1)  # Avoid tight loop
                    continue

                # Process image if enabled
                if self.processing_enabled:
                    processed_frame = self.image_processor.process(frame)
                else:
                    # Just add timestamp to original frame
                    from image_processing.timestamp import TimestampOverlay
                    timestamp = TimestampOverlay()
                    processed_frame = timestamp.overlay(frame)

                # Update display
                self.ui.update_display(frame, processed_frame)

                # Save frame if requested
                if self.save_next_frame:
                    self._save_current_frame(frame, processed_frame)
                    self.save_next_frame = False

                # Update statistics
                self.frame_count += 1
                self._update_statistics()

                # Update status periodically
                if self.frame_count % 30 == 0:  # Every 30 frames
                    self._update_status()

        except KeyboardInterrupt:
            logger.info("Application interrupted by user")
        except Exception as e:
            logger.error(f"Error in main loop: {e}", exc_info=True)
        finally:
            self.shutdown()

    def _process_events(self) -> None:
        """Process UI events."""
        events = self.ui.get_events()
        for event in events:
            if event == UIEvent.QUIT:
                self.is_running = False
                logger.info("Quit event received")
            elif event == UIEvent.SAVE_FRAME:
                self.save_next_frame = True
                logger.info("Save frame event received")
            elif event == UIEvent.TOGGLE_PROCESSING:
                self.processing_enabled = not self.processing_enabled
                status = "enabled" if self.processing_enabled else "disabled"
                logger.info(f"Image processing {status}")
            elif event == UIEvent.INCREASE_THRESHOLD:
                self._adjust_binarization_threshold(10)
            elif event == UIEvent.DECREASE_THRESHOLD:
                self._adjust_binarization_threshold(-10)
            elif event == UIEvent.CHANGE_METHOD:
                self._cycle_binarization_method()
            elif event == UIEvent.TOGGLE_TIMESTAMP:
                # Toggle timestamp in config
                current = self.config.get("processing.timestamp.show_milliseconds", True)
                self.config.set("processing.timestamp.show_milliseconds", not current)
                logger.info(f"Timestamp milliseconds: {not current}")

    def _adjust_binarization_threshold(self, delta: int) -> None:
        """Adjust binarization threshold."""
        try:
            current = self.image_processor.binarization.threshold
            new_threshold = max(0, min(255, current + delta))

            if new_threshold != current:
                params = {"binarization": {"threshold": new_threshold}}
                self.image_processor.set_parameters(params)
                logger.info(f"Binarization threshold changed from {current} to {new_threshold}")

        except Exception as e:
            logger.error(f"Error adjusting threshold: {e}")

    def _cycle_binarization_method(self) -> None:
        """Cycle through available binarization methods."""
        try:
            methods = self.image_processor.binarization.get_methods()
            current = self.image_processor.binarization.method.value

            # Find next method
            current_index = methods.index(current)
            next_index = (current_index + 1) % len(methods)
            next_method = methods[next_index]

            # Update method
            params = {"binarization": {"method": next_method}}
            self.image_processor.set_parameters(params)
            logger.info(f"Binarization method changed from {current} to {next_method}")

        except Exception as e:
            logger.error(f"Error cycling binarization method: {e}")

    def _save_current_frame(self, original: cv2.Mat, processed: cv2.Mat) -> None:
        """Save current frame to disk."""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

            # Save original frame
            original_path = self.file_manager.save_image(
                original,
                filename=f"original_{timestamp}",
                subdirectory="output",
                timestamp=False
            )

            # Save processed frame
            processed_path = self.file_manager.save_image(
                processed,
                filename=f"processed_{timestamp}",
                subdirectory="output",
                timestamp=False
            )

            if original_path and processed_path:
                self.stats["frames_saved"] += 1
                logger.info(f"Saved frames: {original_path}, {processed_path}")

                # Update status
                self.ui.update_status({
                    "last_saved": timestamp,
                    "saved_count": str(self.stats["frames_saved"])
                })

        except Exception as e:
            logger.error(f"Error saving frame: {e}")
            self.stats["errors"] += 1

    def _update_statistics(self) -> None:
        """Update application statistics."""
        elapsed = time.time() - self.start_time
        if elapsed > 0:
            self.stats["avg_fps"] = self.frame_count / elapsed
        self.stats["frames_processed"] = self.frame_count

    def _update_status(self) -> None:
        """Update UI status information."""
        try:
            # Get camera info
            camera_size = self.camera.get_frame_size()
            camera_fps = self.camera.get_property(self.camera.PROP_FPS)

            # Get processing info
            proc_stats = self.image_processor.get_statistics()
            proc_pipeline = self.image_processor.get_processing_pipeline()

            # Prepare status dictionary
            status = {
                "Camera": f"{camera_size[0]}x{camera_size[1]} @ {camera_fps:.1f}fps",
                "FPS": f"{self.stats['avg_fps']:.1f}",
                "Frames": str(self.frame_count),
                "Saved": str(self.stats["frames_saved"]),
                "Processing": "ON" if self.processing_enabled else "OFF",
                "Method": self.image_processor.binarization.method.value,
                "Threshold": str(self.image_processor.binarization.threshold),
            }

            # Add processing time if available
            if proc_stats["avg_processing_time"] > 0:
                status["ProcTime"] = f"{proc_stats['avg_processing_time']*1000:.1f}ms"

            self.ui.update_status(status)

        except Exception as e:
            logger.error(f"Error updating status: {e}")

    def _signal_handler(self, signum, frame) -> None:
        """Handle termination signals."""
        logger.info(f"Received signal {signum}, shutting down...")
        self.is_running = False

    def shutdown(self) -> None:
        """Shutdown application and clean up resources."""
        logger.info("Shutting down application...")

        # Calculate final statistics
        elapsed = time.time() - self.start_time if self.start_time else 0
        if elapsed > 0:
            avg_fps = self.frame_count / elapsed
            logger.info(f"Average FPS: {avg_fps:.2f}")

        logger.info(f"Total frames processed: {self.frame_count}")
        logger.info(f"Total frames saved: {self.stats['frames_saved']}")
        logger.info(f"Total errors: {self.stats['errors']}")

        # Clean up resources
        if self.ui:
            self.ui.close()
            logger.info("UI closed")

        if self.camera:
            self.camera.close()
            logger.info("Camera closed")

        if self.file_manager:
            # Clean up old files
            cleaned = self.file_manager.cleanup_old_files(max_files=100, max_age_days=7)
            logger.info(f"Cleaned up {cleaned} old files")

        # Save configuration
        if self.config:
            self.config.save()
            logger.info("Configuration saved")

        logger.info("Application shutdown complete")


def main() -> int:
    """
    Main entry point.

    Returns:
        Exit code (0 for success, non-zero for error)
    """
    app = None
    try:
        # Parse command line arguments
        config_path = "config/config.yaml"
        if len(sys.argv) > 1:
            config_path = sys.argv[1]

        # Create and run application
        app = CameraImageProcessor(config_path)
        app.run()

        return 0

    except Exception as e:
        logger.error(f"Application error: {e}", exc_info=True)
        return 1

    finally:
        if app:
            app.shutdown()


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)