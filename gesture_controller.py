"""
Gesture Controller Module
Recognizes hand gestures and maps them to actions
"""

import numpy as np
from typing import Tuple, Optional, List
from enum import Enum, auto
from dataclasses import dataclass
import time

from hand_tracker import HandLandmarks, HandTracker
from utils import calculate_distance, ClickDebouncer


class GestureType(Enum):
    """Enumeration of supported gestures"""
    NONE = auto()
    MOVE_CURSOR = auto()      # Index finger up
    LEFT_CLICK = auto()       # Index + Thumb close
    RIGHT_CLICK = auto()      # Middle + Thumb close
    DOUBLE_CLICK = auto()     # Index + Middle close
    DRAG_START = auto()       # Fist
    DRAG_RELEASE = auto()     # Open palm
    SCROLL_MODE = auto()      # Two fingers up (index + middle)
    VOLUME_MODE = auto()      # Thumb + pinky up
    SCREENSHOT = auto()       # Three fingers up
    DRAW_MODE = auto()        # Ring finger only
    CLEAR_CANVAS = auto()     # Open palm (5 fingers)


@dataclass
class GestureResult:
    """Container for gesture detection result"""
    gesture: GestureType
    confidence: float
    position: Optional[Tuple[int, int]] = None
    extra_data: Optional[dict] = None


class GestureController:
    """
    Gesture recognition and control system
    Uses landmark positions and distances for gesture detection
    """
    
    def __init__(
        self,
        click_threshold: float = 35.0,
        scroll_sensitivity: float = 1.0,
        volume_sensitivity: float = 1.0
    ):
        """
        Initialize gesture controller
        
        Args:
            click_threshold: Distance threshold for click detection
            scroll_sensitivity: Sensitivity for scroll gestures
            volume_sensitivity: Sensitivity for volume control
        """
        self.click_threshold = click_threshold
        self.scroll_sensitivity = scroll_sensitivity
        self.volume_sensitivity = volume_sensitivity
        
        self.tracker = None  # Will be set when detecting
        self.debouncer = ClickDebouncer(delay_ms=400)
        
        # State tracking
        self.is_dragging = False
        self.prev_scroll_y = None
        self.prev_volume_distance = None
        
        # Mode tracking
        self.current_mode = "MOUSE"
        self.last_gesture = GestureType.NONE
        
    def set_tracker(self, tracker: HandTracker):
        """Set the hand tracker reference"""
        self.tracker = tracker
    
    def detect_gesture(self, hand: HandLandmarks) -> GestureResult:
        """
        Detect gesture from hand landmarks
        
        Args:
            hand: HandLandmarks object with detected landmarks
            
        Returns:
            GestureResult with detected gesture and metadata
        """
        if not self.tracker:
            return GestureResult(GestureType.NONE, 0.0)
        
        landmarks = hand.landmarks
        fingers_up = self.tracker.get_fingers_status(hand)
        fingers_count = sum(fingers_up)
        
        # Get key positions
        thumb_tip = landmarks[HandTracker.THUMB_TIP]
        index_tip = landmarks[HandTracker.INDEX_TIP]
        middle_tip = landmarks[HandTracker.MIDDLE_TIP]
        ring_tip = landmarks[HandTracker.RING_TIP]
        pinky_tip = landmarks[HandTracker.PINKY_TIP]
        
        index_mcp = landmarks[HandTracker.INDEX_MCP]
        
        # Calculate distances
        thumb_index_dist = calculate_distance(thumb_tip, index_tip)
        thumb_middle_dist = calculate_distance(thumb_tip, middle_tip)
        index_middle_dist = calculate_distance(index_tip, middle_tip)
        thumb_pinky_dist = calculate_distance(thumb_tip, pinky_tip)
        
        # ========== Gesture Detection Logic ==========
        
        # 1. Check for Screenshot (3 fingers up: index, middle, ring)
        if (fingers_up[1] and fingers_up[2] and fingers_up[3] 
            and not fingers_up[0] and not fingers_up[4]):
            self.current_mode = "SCREENSHOT"
            return GestureResult(
                GestureType.SCREENSHOT,
                0.9,
                index_tip
            )
        
        # 2. Check for Open Palm / Drag Release (all 5 fingers up)
        if fingers_count == 5:
            self.current_mode = "MOUSE"
            if self.is_dragging:
                self.is_dragging = False
                return GestureResult(
                    GestureType.DRAG_RELEASE,
                    0.95,
                    index_tip
                )
            return GestureResult(
                GestureType.CLEAR_CANVAS,
                0.85,
                index_tip
            )
        
        # 3. Check for Fist / Drag Start (no fingers up)
        if fingers_count == 0:
            self.current_mode = "DRAG"
            if not self.is_dragging:
                self.is_dragging = True
                return GestureResult(
                    GestureType.DRAG_START,
                    0.9,
                    self.tracker.get_palm_center(hand)
                )
            return GestureResult(
                GestureType.DRAG_START,
                0.9,
                self.tracker.get_palm_center(hand),
                {'continuing': True}
            )
        
        # 4. Check for Volume Mode (thumb + pinky up)
        if fingers_up[0] and fingers_up[4] and not fingers_up[1] and not fingers_up[2]:
            self.current_mode = "VOLUME"
            # Calculate volume based on thumb-pinky distance
            volume_dist = calculate_distance(thumb_tip, pinky_tip)
            volume_percent = np.interp(volume_dist, [30, 200], [0, 100])
            volume_percent = np.clip(volume_percent, 0, 100)
            
            return GestureResult(
                GestureType.VOLUME_MODE,
                0.9,
                thumb_tip,
                {'volume_distance': volume_dist, 'volume_percent': int(volume_percent)}
            )
        
        # 5. Check for Draw Mode (only ring finger up)
        if fingers_up[3] and not fingers_up[1] and not fingers_up[2] and not fingers_up[4]:
            self.current_mode = "DRAW"
            return GestureResult(
                GestureType.DRAW_MODE,
                0.85,
                ring_tip
            )
        
        # 6. Check for Scroll Mode (index + middle up, others down)
        if (fingers_up[1] and fingers_up[2] 
            and not fingers_up[3] and not fingers_up[4]):
            self.current_mode = "SCROLL"
            
            # Calculate scroll direction based on hand movement
            current_y = (index_tip[1] + middle_tip[1]) // 2
            scroll_delta = 0
            
            if self.prev_scroll_y is not None:
                scroll_delta = (self.prev_scroll_y - current_y) * self.scroll_sensitivity
            
            self.prev_scroll_y = current_y
            
            return GestureResult(
                GestureType.SCROLL_MODE,
                0.9,
                index_tip,
                {'scroll_delta': scroll_delta}
            )
        else:
            self.prev_scroll_y = None
        
        # 7. Check for Double Click (index + middle close together)
        if fingers_up[1] and fingers_up[2] and index_middle_dist < self.click_threshold:
            self.current_mode = "MOUSE"
            return GestureResult(
                GestureType.DOUBLE_CLICK,
                0.85,
                index_tip
            )
        
        # 8. Check for Left Click (index + thumb close)
        if thumb_index_dist < self.click_threshold and fingers_up[1]:
            self.current_mode = "MOUSE"
            return GestureResult(
                GestureType.LEFT_CLICK,
                0.9,
                index_tip
            )
        
        # 9. Check for Right Click (middle + thumb close)
        if thumb_middle_dist < self.click_threshold and fingers_up[2]:
            self.current_mode = "MOUSE"
            return GestureResult(
                GestureType.RIGHT_CLICK,
                0.9,
                middle_tip
            )
        
        # 10. Default: Move Cursor (index finger up only)
        if fingers_up[1] and not fingers_up[2] and not fingers_up[3] and not fingers_up[4]:
            self.current_mode = "MOUSE"
            return GestureResult(
                GestureType.MOVE_CURSOR,
                0.95,
                index_tip
            )
        
        # 11. No recognized gesture
        return GestureResult(
            GestureType.NONE,
            0.0,
            index_tip if fingers_up[1] else None
        )
    
    def can_execute_action(self, gesture: GestureType) -> bool:
        """Check if action can be executed (debouncing)"""
        # Actions that need debouncing
        debounce_actions = [
            GestureType.LEFT_CLICK,
            GestureType.RIGHT_CLICK,
            GestureType.DOUBLE_CLICK,
            GestureType.SCREENSHOT,
            GestureType.CLEAR_CANVAS
        ]
        
        if gesture in debounce_actions:
            return self.debouncer.can_click(gesture.name)
        
        return True
    
    def get_gesture_name(self, gesture: GestureType) -> str:
        """Get human-readable gesture name"""
        names = {
            GestureType.NONE: "None",
            GestureType.MOVE_CURSOR: "Move Cursor",
            GestureType.LEFT_CLICK: "Left Click",
            GestureType.RIGHT_CLICK: "Right Click",
            GestureType.DOUBLE_CLICK: "Double Click",
            GestureType.DRAG_START: "Drag",
            GestureType.DRAG_RELEASE: "Release",
            GestureType.SCROLL_MODE: "Scrolling",
            GestureType.VOLUME_MODE: "Volume",
            GestureType.SCREENSHOT: "Screenshot",
            GestureType.DRAW_MODE: "Drawing",
            GestureType.CLEAR_CANVAS: "Clear Canvas"
        }
        return names.get(gesture, "Unknown")
    
    def get_current_mode(self) -> str:
        """Get current operating mode"""
        return self.current_mode
    
    def reset_state(self):
        """Reset all state variables"""
        self.is_dragging = False
        self.prev_scroll_y = None
        self.prev_volume_distance = None
        self.current_mode = "MOUSE"
        self.debouncer.reset()
