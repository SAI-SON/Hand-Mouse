"""
Utility functions for Hand Gesture Mouse Control System
Contains helper functions for calculations, smoothing, and common operations
"""

import numpy as np
import time
import os
from datetime import datetime
from typing import Tuple, List, Optional
import cv2


class FPSCounter:
    """High-precision FPS counter with smoothing"""
    
    def __init__(self, smoothing_factor: float = 0.9):
        self.smoothing_factor = smoothing_factor
        self.prev_time = time.perf_counter()
        self.fps = 0.0
    
    def update(self) -> float:
        """Update and return current FPS"""
        current_time = time.perf_counter()
        delta = current_time - self.prev_time
        self.prev_time = current_time
        
        if delta > 0:
            instant_fps = 1.0 / delta
            self.fps = self.smoothing_factor * self.fps + (1 - self.smoothing_factor) * instant_fps
        
        return self.fps
    
    def get_fps(self) -> float:
        return self.fps


class SmoothingFilter:
    """Exponential smoothing filter for cursor movement"""
    
    def __init__(self, smoothing_factor: float = 0.5):
        self.smoothing_factor = smoothing_factor
        self.prev_x = None
        self.prev_y = None
    
    def smooth(self, x: float, y: float) -> Tuple[float, float]:
        """Apply exponential smoothing to coordinates"""
        if self.prev_x is None:
            self.prev_x = x
            self.prev_y = y
            return x, y
        
        smoothed_x = self.smoothing_factor * self.prev_x + (1 - self.smoothing_factor) * x
        smoothed_y = self.smoothing_factor * self.prev_y + (1 - self.smoothing_factor) * y
        
        self.prev_x = smoothed_x
        self.prev_y = smoothed_y
        
        return smoothed_x, smoothed_y
    
    def reset(self):
        """Reset the filter state"""
        self.prev_x = None
        self.prev_y = None


class MovingAverageFilter:
    """Moving average filter for smoother cursor movement"""
    
    def __init__(self, window_size: int = 5):
        self.window_size = window_size
        self.x_history = []
        self.y_history = []
    
    def smooth(self, x: float, y: float) -> Tuple[float, float]:
        """Apply moving average smoothing"""
        self.x_history.append(x)
        self.y_history.append(y)
        
        if len(self.x_history) > self.window_size:
            self.x_history.pop(0)
            self.y_history.pop(0)
        
        avg_x = np.mean(self.x_history)
        avg_y = np.mean(self.y_history)
        
        return avg_x, avg_y
    
    def reset(self):
        """Reset the filter state"""
        self.x_history = []
        self.y_history = []


class DampingController:
    """Damping controller to prevent cursor jitter"""
    
    def __init__(self, threshold: float = 3.0, damping: float = 0.3):
        self.threshold = threshold
        self.damping = damping
        self.prev_x = None
        self.prev_y = None
    
    def apply(self, x: float, y: float) -> Tuple[float, float]:
        """Apply damping to reduce jitter"""
        if self.prev_x is None:
            self.prev_x = x
            self.prev_y = y
            return x, y
        
        dx = x - self.prev_x
        dy = y - self.prev_y
        distance = np.sqrt(dx**2 + dy**2)
        
        if distance < self.threshold:
            # Apply heavy damping for small movements
            new_x = self.prev_x + dx * self.damping
            new_y = self.prev_y + dy * self.damping
        else:
            # Normal movement
            new_x = x
            new_y = y
        
        self.prev_x = new_x
        self.prev_y = new_y
        
        return new_x, new_y
    
    def reset(self):
        self.prev_x = None
        self.prev_y = None


class ClickDebouncer:
    """Debouncer to prevent repeated click triggers"""
    
    def __init__(self, delay_ms: int = 300):
        self.delay_ms = delay_ms
        self.last_click_time = {}
    
    def can_click(self, action_type: str) -> bool:
        """Check if enough time has passed since last click"""
        current_time = time.time() * 1000
        
        if action_type not in self.last_click_time:
            self.last_click_time[action_type] = current_time
            return True
        
        if current_time - self.last_click_time[action_type] >= self.delay_ms:
            self.last_click_time[action_type] = current_time
            return True
        
        return False
    
    def reset(self, action_type: Optional[str] = None):
        """Reset debouncer for specific action or all"""
        if action_type:
            self.last_click_time.pop(action_type, None)
        else:
            self.last_click_time = {}


def calculate_distance(p1: Tuple[float, float], p2: Tuple[float, float]) -> float:
    """Calculate Euclidean distance between two points"""
    return np.sqrt((p2[0] - p1[0])**2 + (p2[1] - p1[1])**2)


def map_coordinates(
    x: float, y: float,
    src_width: int, src_height: int,
    dst_width: int, dst_height: int,
    boundary_reduction: float = 0.1
) -> Tuple[int, int]:
    """
    Map coordinates from source frame to destination screen
    with boundary reduction to avoid edge shakiness
    """
    # Calculate boundaries
    left_bound = src_width * boundary_reduction
    right_bound = src_width * (1 - boundary_reduction)
    top_bound = src_height * boundary_reduction
    bottom_bound = src_height * (1 - boundary_reduction)
    
    # Clamp coordinates within boundaries
    x = np.clip(x, left_bound, right_bound)
    y = np.clip(y, top_bound, bottom_bound)
    
    # Map to screen coordinates using numpy interpolation
    screen_x = np.interp(x, (left_bound, right_bound), (0, dst_width))
    screen_y = np.interp(y, (top_bound, bottom_bound), (0, dst_height))
    
    return int(screen_x), int(screen_y)


def take_screenshot(save_folder: str = "screenshots") -> str:
    """Take a screenshot and save with timestamp"""
    import pyautogui
    
    # Create folder if not exists
    if not os.path.exists(save_folder):
        os.makedirs(save_folder)
    
    # Generate filename with timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"screenshot_{timestamp}.png"
    filepath = os.path.join(save_folder, filename)
    
    # Take and save screenshot
    screenshot = pyautogui.screenshot()
    screenshot.save(filepath)
    
    return filepath


def draw_ui_panel(
    frame: np.ndarray,
    fps: float,
    mode: str,
    gesture: str,
    volume: Optional[int] = None,
    is_drawing: bool = False
) -> np.ndarray:
    """Draw semi-transparent UI overlay panel"""
    h, w = frame.shape[:2]
    
    # Create overlay
    overlay = frame.copy()
    
    # Draw semi-transparent panel
    panel_height = 120
    cv2.rectangle(overlay, (10, 10), (280, panel_height), (30, 30, 30), -1)
    cv2.rectangle(overlay, (10, 10), (280, panel_height), (100, 100, 100), 2)
    
    # Blend overlay
    alpha = 0.7
    frame = cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0)
    
    # Draw text
    font = cv2.FONT_HERSHEY_SIMPLEX
    font_scale = 0.5
    color = (255, 255, 255)
    thickness = 1
    
    # FPS
    fps_color = (0, 255, 0) if fps >= 20 else (0, 165, 255) if fps >= 15 else (0, 0, 255)
    cv2.putText(frame, f"FPS: {fps:.1f}", (20, 35), font, font_scale, fps_color, thickness)
    
    # Mode
    mode_colors = {
        "MOUSE": (0, 255, 0),
        "SCROLL": (255, 165, 0),
        "VOLUME": (255, 0, 255),
        "DRAW": (0, 255, 255),
        "DRAG": (255, 0, 0)
    }
    mode_color = mode_colors.get(mode, (255, 255, 255))
    cv2.putText(frame, f"Mode: {mode}", (20, 55), font, font_scale, mode_color, thickness)
    
    # Gesture
    cv2.putText(frame, f"Gesture: {gesture}", (20, 75), font, font_scale, color, thickness)
    
    # Volume bar (if in volume mode)
    if volume is not None:
        cv2.putText(frame, f"Volume: {volume}%", (20, 95), font, font_scale, (255, 0, 255), thickness)
        # Volume bar
        bar_width = int(2 * volume)
        cv2.rectangle(frame, (20, 100), (20 + bar_width, 110), (255, 0, 255), -1)
        cv2.rectangle(frame, (20, 100), (220, 110), (100, 100, 100), 1)
    
    # Drawing indicator
    if is_drawing:
        cv2.circle(frame, (260, 30), 8, (0, 255, 255), -1)
    
    return frame


def draw_hand_landmarks(
    frame: np.ndarray,
    landmarks: List[Tuple[int, int]],
    connections: List[Tuple[int, int]] = None
) -> np.ndarray:
    """Draw hand landmarks and connections on frame"""
    if not landmarks:
        return frame
    
    # Default MediaPipe hand connections
    if connections is None:
        connections = [
            (0, 1), (1, 2), (2, 3), (3, 4),  # Thumb
            (0, 5), (5, 6), (6, 7), (7, 8),  # Index
            (0, 9), (9, 10), (10, 11), (11, 12),  # Middle
            (0, 13), (13, 14), (14, 15), (15, 16),  # Ring
            (0, 17), (17, 18), (18, 19), (19, 20),  # Pinky
            (5, 9), (9, 13), (13, 17)  # Palm
        ]
    
    # Draw connections
    for connection in connections:
        if connection[0] < len(landmarks) and connection[1] < len(landmarks):
            start = landmarks[connection[0]]
            end = landmarks[connection[1]]
            cv2.line(frame, start, end, (0, 255, 0), 2)
    
    # Draw landmarks
    for i, landmark in enumerate(landmarks):
        # Fingertips in different color
        if i in [4, 8, 12, 16, 20]:
            cv2.circle(frame, landmark, 8, (0, 0, 255), -1)
            cv2.circle(frame, landmark, 10, (255, 255, 255), 2)
        else:
            cv2.circle(frame, landmark, 5, (0, 255, 0), -1)
    
    return frame


def draw_bounding_box(
    frame: np.ndarray,
    landmarks: List[Tuple[int, int]],
    padding: int = 20
) -> np.ndarray:
    """Draw bounding box around hand"""
    if not landmarks:
        return frame
    
    x_coords = [lm[0] for lm in landmarks]
    y_coords = [lm[1] for lm in landmarks]
    
    x_min = max(0, min(x_coords) - padding)
    y_min = max(0, min(y_coords) - padding)
    x_max = min(frame.shape[1], max(x_coords) + padding)
    y_max = min(frame.shape[0], max(y_coords) + padding)
    
    cv2.rectangle(frame, (x_min, y_min), (x_max, y_max), (255, 0, 255), 2)
    
    return frame


class VirtualCanvas:
    """Virtual canvas for drawing mode"""
    
    def __init__(self, width: int, height: int):
        self.width = width
        self.height = height
        self.canvas = np.zeros((height, width, 3), dtype=np.uint8)
        self.prev_point = None
        self.brush_color = (0, 255, 255)  # Cyan
        self.brush_size = 5
    
    def draw(self, x: int, y: int):
        """Draw at the given position"""
        current_point = (x, y)
        
        if self.prev_point is not None:
            cv2.line(self.canvas, self.prev_point, current_point, 
                    self.brush_color, self.brush_size)
        
        self.prev_point = current_point
    
    def stop_drawing(self):
        """Stop current stroke"""
        self.prev_point = None
    
    def clear(self):
        """Clear the canvas"""
        self.canvas = np.zeros((self.height, self.width, 3), dtype=np.uint8)
        self.prev_point = None
    
    def get_canvas(self) -> np.ndarray:
        """Get the canvas image"""
        return self.canvas
    
    def overlay_on_frame(self, frame: np.ndarray) -> np.ndarray:
        """Overlay canvas on camera frame"""
        # Create mask where canvas has content
        gray = cv2.cvtColor(self.canvas, cv2.COLOR_BGR2GRAY)
        _, mask = cv2.threshold(gray, 1, 255, cv2.THRESH_BINARY)
        
        # Use canvas where it has content
        mask_3ch = cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)
        frame = np.where(mask_3ch > 0, self.canvas, frame)
        
        return frame


def get_screen_size() -> Tuple[int, int]:
    """Get primary screen resolution"""
    try:
        from screeninfo import get_monitors
        monitor = get_monitors()[0]
        return monitor.width, monitor.height
    except:
        # Fallback
        import pyautogui
        return pyautogui.size()
