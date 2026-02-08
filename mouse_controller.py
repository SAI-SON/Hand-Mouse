"""
Mouse Controller Module
Handles cursor movement, clicks, and drag operations using PyAutoGUI
"""

import pyautogui
import numpy as np
from typing import Tuple, Optional
import time

from utils import (
    SmoothingFilter, 
    MovingAverageFilter, 
    DampingController,
    map_coordinates,
    get_screen_size
)


# Disable PyAutoGUI fail-safe for production use
# (moving mouse to corner will not stop the program)
pyautogui.FAILSAFE = False

# Set PyAutoGUI to be faster
pyautogui.PAUSE = 0.01


class MouseController:
    """
    Controls system mouse cursor using hand coordinates
    Implements smoothing, damping, and coordinate mapping
    """
    
    def __init__(
        self,
        frame_width: int = 640,
        frame_height: int = 480,
        smoothing_factor: float = 0.4,
        boundary_reduction: float = 0.15,
        use_moving_average: bool = True,
        moving_average_window: int = 5,
        damping_threshold: float = 5.0
    ):
        """
        Initialize mouse controller
        
        Args:
            frame_width: Camera frame width
            frame_height: Camera frame height
            smoothing_factor: Exponential smoothing factor (lower = smoother)
            boundary_reduction: Frame boundary reduction ratio
            use_moving_average: Use moving average filter in addition to exponential
            moving_average_window: Window size for moving average
            damping_threshold: Threshold for jitter damping
        """
        self.frame_width = frame_width
        self.frame_height = frame_height
        self.boundary_reduction = boundary_reduction
        
        # Get screen dimensions
        self.screen_width, self.screen_height = get_screen_size()
        
        # Initialize filters
        self.smoothing_filter = SmoothingFilter(smoothing_factor)
        self.moving_average_filter = MovingAverageFilter(moving_average_window) if use_moving_average else None
        self.damping_controller = DampingController(damping_threshold)
        
        # State
        self.is_dragging = False
        self.prev_position = None
        
    def move_cursor(self, x: int, y: int, flip_x: bool = True) -> Tuple[int, int]:
        """
        Move cursor to mapped position with smoothing
        
        Args:
            x: X coordinate in camera frame
            y: Y coordinate in camera frame
            flip_x: Mirror the x-axis for natural movement
            
        Returns:
            Tuple of actual screen coordinates moved to
        """
        # Flip x-axis if needed (mirror mode)
        if flip_x:
            x = self.frame_width - x
        
        # Map camera coordinates to screen coordinates
        screen_x, screen_y = map_coordinates(
            x, y,
            self.frame_width, self.frame_height,
            self.screen_width, self.screen_height,
            self.boundary_reduction
        )
        
        # Apply smoothing
        screen_x, screen_y = self.smoothing_filter.smooth(screen_x, screen_y)
        
        # Apply moving average if enabled
        if self.moving_average_filter:
            screen_x, screen_y = self.moving_average_filter.smooth(screen_x, screen_y)
        
        # Apply damping to reduce jitter
        screen_x, screen_y = self.damping_controller.apply(screen_x, screen_y)
        
        # Ensure coordinates are within screen bounds
        screen_x = int(np.clip(screen_x, 0, self.screen_width - 1))
        screen_y = int(np.clip(screen_y, 0, self.screen_height - 1))
        
        # Move the cursor
        if self.is_dragging:
            pyautogui.moveTo(screen_x, screen_y, _pause=False)
        else:
            pyautogui.moveTo(screen_x, screen_y, _pause=False)
        
        self.prev_position = (screen_x, screen_y)
        
        return screen_x, screen_y
    
    def left_click(self):
        """Perform left click"""
        pyautogui.click(_pause=False)
    
    def right_click(self):
        """Perform right click"""
        pyautogui.rightClick(_pause=False)
    
    def double_click(self):
        """Perform double click"""
        pyautogui.doubleClick(_pause=False)
    
    def start_drag(self):
        """Start drag operation"""
        if not self.is_dragging:
            self.is_dragging = True
            pyautogui.mouseDown(_pause=False)
    
    def end_drag(self):
        """End drag operation"""
        if self.is_dragging:
            self.is_dragging = False
            pyautogui.mouseUp(_pause=False)
    
    def scroll(self, delta: float, sensitivity: float = 0.5):
        """
        Perform scroll operation
        
        Args:
            delta: Scroll amount (positive = up, negative = down)
            sensitivity: Scroll sensitivity multiplier
        """
        # Convert delta to scroll clicks
        scroll_amount = int(delta * sensitivity)
        
        if abs(scroll_amount) > 0:
            pyautogui.scroll(scroll_amount, _pause=False)
    
    def get_current_position(self) -> Tuple[int, int]:
        """Get current cursor position"""
        return pyautogui.position()
    
    def set_frame_dimensions(self, width: int, height: int):
        """Update frame dimensions"""
        self.frame_width = width
        self.frame_height = height
    
    def reset_filters(self):
        """Reset all filters"""
        self.smoothing_filter.reset()
        if self.moving_average_filter:
            self.moving_average_filter.reset()
        self.damping_controller.reset()
    
    def set_smoothing(self, factor: float):
        """Adjust smoothing factor dynamically"""
        self.smoothing_filter.smoothing_factor = np.clip(factor, 0.1, 0.9)
    
    def set_boundary_reduction(self, reduction: float):
        """Adjust boundary reduction dynamically"""
        self.boundary_reduction = np.clip(reduction, 0.05, 0.3)


class ScrollController:
    """Dedicated scroll controller with enhanced smoothing"""
    
    def __init__(self, sensitivity: float = 1.0):
        self.sensitivity = sensitivity
        self.prev_y = None
        self.smoothing = SmoothingFilter(0.6)
        self.accumulated_scroll = 0.0
        self.scroll_threshold = 20  # Minimum pixels to trigger scroll
    
    def update(self, y: float) -> int:
        """
        Update scroll based on y position
        
        Args:
            y: Current y position
            
        Returns:
            Scroll amount (positive = up, negative = down)
        """
        if self.prev_y is None:
            self.prev_y = y
            return 0
        
        # Calculate delta
        delta = self.prev_y - y  # Inverted for natural scrolling
        
        # Smooth the delta
        smoothed_y = self.smoothing.smooth(y, 0)[0]
        
        # Accumulate scroll
        self.accumulated_scroll += delta * self.sensitivity
        
        # Convert to discrete scroll clicks
        scroll_clicks = 0
        if abs(self.accumulated_scroll) >= self.scroll_threshold:
            scroll_clicks = int(self.accumulated_scroll / self.scroll_threshold)
            self.accumulated_scroll = self.accumulated_scroll % self.scroll_threshold
        
        self.prev_y = y
        
        return scroll_clicks
    
    def reset(self):
        """Reset scroll state"""
        self.prev_y = None
        self.accumulated_scroll = 0.0
        self.smoothing.reset()
    
    def set_sensitivity(self, sensitivity: float):
        """Adjust scroll sensitivity"""
        self.sensitivity = np.clip(sensitivity, 0.1, 3.0)
