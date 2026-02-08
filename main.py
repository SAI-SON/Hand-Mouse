"""
AI Hand Gesture Controlled Virtual Mouse System
Main entry point - Real-time hand tracking with gesture recognition

Controls:
- Q: Quit application
- +/-: Adjust smoothing
- S: Take screenshot
- C: Clear canvas
- R: Reset filters
"""

import cv2
import numpy as np
import time
import sys
import os

from hand_tracker import HandTracker, ThreadedVideoCapture
from gesture_controller import GestureController, GestureType
from mouse_controller import MouseController, ScrollController
from volume_controller import VolumeController, VolumeVisualizer
from utils import (
    FPSCounter, VirtualCanvas, take_screenshot,
    draw_ui_panel, draw_hand_landmarks, draw_bounding_box, get_screen_size
)


class HandGestureMouseSystem:
    """Main application class for hand gesture mouse control"""
    
    def __init__(
        self,
        camera_id: int = 0,
        frame_width: int = 640,
        frame_height: int = 480,
        show_landmarks: bool = True,
        show_bounding_box: bool = True,
        flip_frame: bool = True
    ):
        print("\n" + "="*60)
        print("   🖐️  AI Hand Gesture Controlled Mouse System")
        print("="*60 + "\n")
        
        self.frame_width = frame_width
        self.frame_height = frame_height
        self.show_landmarks = show_landmarks
        self.show_bounding_box = show_bounding_box
        self.flip_frame = flip_frame
        
        # Initialize components
        print("[Init] Starting video capture...")
        self.cap = ThreadedVideoCapture(camera_id, frame_width, frame_height)
        
        print("[Init] Loading hand tracker (MediaPipe)...")
        self.hand_tracker = HandTracker(
            max_hands=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.7,
            model_complexity=0
        )
        
        print("[Init] Initializing gesture controller...")
        self.gesture_controller = GestureController(click_threshold=35.0)
        self.gesture_controller.set_tracker(self.hand_tracker)
        
        print("[Init] Initializing mouse controller...")
        self.mouse_controller = MouseController(
            frame_width=frame_width,
            frame_height=frame_height,
            smoothing_factor=0.4,
            boundary_reduction=0.15
        )
        
        print("[Init] Initializing scroll controller...")
        self.scroll_controller = ScrollController(sensitivity=1.0)
        
        print("[Init] Initializing volume controller...")
        self.volume_controller = VolumeController()
        self.volume_visualizer = VolumeVisualizer()
        
        print("[Init] Setting up virtual canvas...")
        self.canvas = VirtualCanvas(frame_width, frame_height)
        
        # Utilities
        self.fps_counter = FPSCounter(smoothing_factor=0.9)
        
        # State
        self.running = False
        self.current_volume = self.volume_controller.get_volume()
        self.screenshot_folder = "screenshots"
        self.last_gesture_name = "None"
        
        print("\n[Ready] System initialized successfully!\n")
    
    def run(self):
        """Main application loop"""
        self.cap.start()
        self.running = True
        
        print("[Running] Hand gesture control active")
        print("[Controls] Q=Quit | +/-=Smoothing | S=Screenshot | C=Clear | R=Reset\n")
        
        while self.running:
            # Read frame
            ret, frame = self.cap.read()
            if not ret or frame is None:
                continue
            
            # Flip frame for mirror effect
            if self.flip_frame:
                frame = cv2.flip(frame, 1)
            
            # Update FPS
            fps = self.fps_counter.update()
            
            # Process hand tracking
            hands = self.hand_tracker.process_frame(frame)
            
            # Current mode and gesture
            mode = self.gesture_controller.get_current_mode()
            gesture_name = "None"
            is_drawing = False
            
            if hands:
                hand = hands[0]  # Use first detected hand
                
                # Draw landmarks
                if self.show_landmarks:
                    frame = self.hand_tracker.draw_landmarks(frame, hand)
                
                # Draw bounding box
                if self.show_bounding_box:
                    frame = draw_bounding_box(frame, hand.landmarks)
                
                # Detect gesture
                result = self.gesture_controller.detect_gesture(hand)
                mode = self.gesture_controller.get_current_mode()
                gesture_name = self.gesture_controller.get_gesture_name(result.gesture)
                self.last_gesture_name = gesture_name
                
                # Process gesture
                self._process_gesture(result, frame)
                
                # Check if drawing
                is_drawing = result.gesture == GestureType.DRAW_MODE
            else:
                # No hand detected - reset states
                self.scroll_controller.reset()
                self.gesture_controller.reset_state()
            
            # Overlay canvas if in draw mode or has content
            if np.any(self.canvas.get_canvas()):
                frame = self.canvas.overlay_on_frame(frame)
            
            # Draw UI panel
            vol = self.current_volume if mode == "VOLUME" else None
            frame = draw_ui_panel(frame, fps, mode, self.last_gesture_name, vol, is_drawing)
            
            # Draw volume bar if in volume mode
            if mode == "VOLUME":
                frame = self.volume_visualizer.draw(frame, self.current_volume)
            
            # Display frame
            cv2.imshow("Hand Gesture Mouse Control", frame)
            
            # Handle keyboard input
            key = cv2.waitKey(1) & 0xFF
            self._handle_keyboard(key)
        
        self.cleanup()
    
    def _process_gesture(self, result, frame):
        """Process detected gesture and execute action"""
        gesture = result.gesture
        position = result.position
        
        if not self.gesture_controller.can_execute_action(gesture):
            return
        
        # Mouse movement
        if gesture == GestureType.MOVE_CURSOR and position:
            self.mouse_controller.move_cursor(position[0], position[1])
        
        # Left click
        elif gesture == GestureType.LEFT_CLICK:
            if position:
                self.mouse_controller.move_cursor(position[0], position[1])
            self.mouse_controller.left_click()
            print("[Action] Left Click")
        
        # Right click
        elif gesture == GestureType.RIGHT_CLICK:
            if position:
                self.mouse_controller.move_cursor(position[0], position[1])
            self.mouse_controller.right_click()
            print("[Action] Right Click")
        
        # Double click
        elif gesture == GestureType.DOUBLE_CLICK:
            if position:
                self.mouse_controller.move_cursor(position[0], position[1])
            self.mouse_controller.double_click()
            print("[Action] Double Click")
        
        # Drag start
        elif gesture == GestureType.DRAG_START:
            if not result.extra_data or not result.extra_data.get('continuing'):
                self.mouse_controller.start_drag()
                print("[Action] Drag Started")
            if position:
                self.mouse_controller.move_cursor(position[0], position[1])
        
        # Drag release
        elif gesture == GestureType.DRAG_RELEASE:
            self.mouse_controller.end_drag()
            print("[Action] Drag Released")
        
        # Scroll mode
        elif gesture == GestureType.SCROLL_MODE and result.extra_data:
            scroll_delta = result.extra_data.get('scroll_delta', 0)
            if abs(scroll_delta) > 2:
                self.mouse_controller.scroll(scroll_delta, sensitivity=0.3)
        
        # Volume mode
        elif gesture == GestureType.VOLUME_MODE and result.extra_data:
            vol_percent = result.extra_data.get('volume_percent', 50)
            self.current_volume = self.volume_controller.set_volume(vol_percent)
        
        # Screenshot
        elif gesture == GestureType.SCREENSHOT:
            filepath = take_screenshot(self.screenshot_folder)
            print(f"[Action] Screenshot saved: {filepath}")
        
        # Draw mode
        elif gesture == GestureType.DRAW_MODE and position:
            self.canvas.draw(position[0], position[1])
        
        # Clear canvas
        elif gesture == GestureType.CLEAR_CANVAS:
            self.canvas.clear()
            print("[Action] Canvas Cleared")
    
    def _handle_keyboard(self, key):
        """Handle keyboard input"""
        if key == ord('q') or key == ord('Q'):
            self.running = False
        
        elif key == ord('+') or key == ord('='):
            # Increase smoothing
            current = self.mouse_controller.smoothing_filter.smoothing_factor
            self.mouse_controller.set_smoothing(current + 0.05)
            print(f"[Setting] Smoothing: {self.mouse_controller.smoothing_filter.smoothing_factor:.2f}")
        
        elif key == ord('-'):
            # Decrease smoothing
            current = self.mouse_controller.smoothing_filter.smoothing_factor
            self.mouse_controller.set_smoothing(current - 0.05)
            print(f"[Setting] Smoothing: {self.mouse_controller.smoothing_filter.smoothing_factor:.2f}")
        
        elif key == ord('s') or key == ord('S'):
            filepath = take_screenshot(self.screenshot_folder)
            print(f"[Manual] Screenshot saved: {filepath}")
        
        elif key == ord('c') or key == ord('C'):
            self.canvas.clear()
            print("[Manual] Canvas cleared")
        
        elif key == ord('r') or key == ord('R'):
            self.mouse_controller.reset_filters()
            self.scroll_controller.reset()
            print("[Manual] Filters reset")
    
    def cleanup(self):
        """Clean up resources"""
        print("\n[Cleanup] Shutting down...")
        self.cap.stop()
        self.hand_tracker.release()
        cv2.destroyAllWindows()
        print("[Done] Goodbye!\n")


def main():
    """Entry point"""
    # Configuration
    CAMERA_ID = 0
    FRAME_WIDTH = 640
    FRAME_HEIGHT = 480
    
    try:
        system = HandGestureMouseSystem(
            camera_id=CAMERA_ID,
            frame_width=FRAME_WIDTH,
            frame_height=FRAME_HEIGHT,
            show_landmarks=True,
            show_bounding_box=True,
            flip_frame=True
        )
        system.run()
        
    except KeyboardInterrupt:
        print("\n[Interrupted] Stopping...")
    except Exception as e:
        print(f"\n[Error] {e}")
        raise


if __name__ == "__main__":
    main()
