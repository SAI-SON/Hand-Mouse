"""
Hand Tracker Module using MediaPipe
Detects and tracks hand landmarks in real-time
Compatible with MediaPipe 0.10.x+
"""

import cv2
import numpy as np
from typing import List, Tuple, Optional, Dict
from dataclasses import dataclass
from threading import Thread, Lock
import time

# Try new API first, fall back to legacy
try:
    import mediapipe as mp
    from mediapipe.tasks import python
    from mediapipe.tasks.python import vision
    from mediapipe.framework.formats import landmark_pb2
    USE_LEGACY_API = False
    print("[MediaPipe] Using Tasks API (0.10.x+)")
except ImportError:
    import mediapipe as mp
    USE_LEGACY_API = True
    print("[MediaPipe] Using Legacy API")


@dataclass
class HandLandmarks:
    """Container for hand landmark data"""
    landmarks: List[Tuple[int, int]]  # Pixel coordinates
    normalized_landmarks: List[Tuple[float, float, float]]  # Normalized 0-1
    handedness: str  # "Left" or "Right"
    confidence: float


class ThreadedVideoCapture:
    """Threaded video capture for improved performance"""
    
    def __init__(self, src: int = 0, width: int = 640, height: int = 480):
        self.cap = cv2.VideoCapture(src, cv2.CAP_DSHOW)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        self.cap.set(cv2.CAP_PROP_FPS, 30)
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
        self.frame = None
        self.ret = False
        self.running = False
        self.lock = Lock()
        self.thread = None
    
    def start(self):
        """Start the capture thread"""
        self.running = True
        self.thread = Thread(target=self._update, daemon=True)
        self.thread.start()
        time.sleep(0.5)
        return self
    
    def _update(self):
        """Continuously read frames in background"""
        while self.running:
            ret, frame = self.cap.read()
            with self.lock:
                self.ret = ret
                self.frame = frame
    
    def read(self) -> Tuple[bool, Optional[np.ndarray]]:
        """Read the latest frame"""
        with self.lock:
            return self.ret, self.frame.copy() if self.frame is not None else None
    
    def stop(self):
        """Stop the capture thread"""
        self.running = False
        if self.thread is not None:
            self.thread.join(timeout=1.0)
        self.cap.release()
    
    def isOpened(self) -> bool:
        return self.cap.isOpened()


class HandTrackerLegacy:
    """Legacy Hand Tracker using old MediaPipe API"""
    
    WRIST = 0
    THUMB_CMC = 1
    THUMB_MCP = 2
    THUMB_IP = 3
    THUMB_TIP = 4
    INDEX_MCP = 5
    INDEX_PIP = 6
    INDEX_DIP = 7
    INDEX_TIP = 8
    MIDDLE_MCP = 9
    MIDDLE_PIP = 10
    MIDDLE_DIP = 11
    MIDDLE_TIP = 12
    RING_MCP = 13
    RING_PIP = 14
    RING_DIP = 15
    RING_TIP = 16
    PINKY_MCP = 17
    PINKY_PIP = 18
    PINKY_DIP = 19
    PINKY_TIP = 20
    
    def __init__(self, max_hands=1, min_detection_confidence=0.7, 
                 min_tracking_confidence=0.7, model_complexity=0):
        self.mp_hands = mp.solutions.hands
        self.mp_drawing = mp.solutions.drawing_utils
        
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=max_hands,
            min_detection_confidence=min_detection_confidence,
            min_tracking_confidence=min_tracking_confidence,
            model_complexity=model_complexity
        )
        
        self.frame_width = 640
        self.frame_height = 480
        self.results = None
    
    def process_frame(self, frame: np.ndarray) -> Optional[List[HandLandmarks]]:
        self.frame_height, self.frame_width = frame.shape[:2]
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        self.results = self.hands.process(rgb_frame)
        
        if not self.results.multi_hand_landmarks:
            return None
        
        hands_data = []
        for idx, hand_landmarks in enumerate(self.results.multi_hand_landmarks):
            handedness = "Right"
            confidence = 1.0
            if self.results.multi_handedness:
                handedness = self.results.multi_handedness[idx].classification[0].label
                confidence = self.results.multi_handedness[idx].classification[0].score
            
            landmarks = []
            normalized_landmarks = []
            
            for lm in hand_landmarks.landmark:
                px = int(lm.x * self.frame_width)
                py = int(lm.y * self.frame_height)
                landmarks.append((px, py))
                normalized_landmarks.append((lm.x, lm.y, lm.z))
            
            hands_data.append(HandLandmarks(
                landmarks=landmarks,
                normalized_landmarks=normalized_landmarks,
                handedness=handedness,
                confidence=confidence
            ))
        
        return hands_data
    
    def draw_landmarks(self, frame: np.ndarray, hand: HandLandmarks) -> np.ndarray:
        if self.results and self.results.multi_hand_landmarks:
            for hand_lm in self.results.multi_hand_landmarks:
                self.mp_drawing.draw_landmarks(
                    frame, hand_lm, self.mp_hands.HAND_CONNECTIONS,
                    self.mp_drawing.DrawingSpec(color=(0, 255, 0), thickness=2, circle_radius=3),
                    self.mp_drawing.DrawingSpec(color=(255, 0, 0), thickness=2)
                )
        return frame
    
    def release(self):
        self.hands.close()


class HandTrackerTasks:
    """Modern Hand Tracker using MediaPipe Tasks API (0.10.x+)"""
    
    WRIST = 0
    THUMB_CMC = 1
    THUMB_MCP = 2
    THUMB_IP = 3
    THUMB_TIP = 4
    INDEX_MCP = 5
    INDEX_PIP = 6
    INDEX_DIP = 7
    INDEX_TIP = 8
    MIDDLE_MCP = 9
    MIDDLE_PIP = 10
    MIDDLE_DIP = 11
    MIDDLE_TIP = 12
    RING_MCP = 13
    RING_PIP = 14
    RING_DIP = 15
    RING_TIP = 16
    PINKY_MCP = 17
    PINKY_PIP = 18
    PINKY_DIP = 19
    PINKY_TIP = 20
    
    def __init__(self, max_hands=1, min_detection_confidence=0.7,
                 min_tracking_confidence=0.7, model_complexity=0):
        
        self.frame_width = 640
        self.frame_height = 480
        self.latest_result = None
        
        # Download model if needed
        import os
        import urllib.request
        
        model_path = os.path.join(os.path.dirname(__file__), "hand_landmarker.task")
        if not os.path.exists(model_path):
            print("[MediaPipe] Downloading hand landmarker model...")
            url = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
            urllib.request.urlretrieve(url, model_path)
            print("[MediaPipe] Model downloaded successfully")
        
        # Create options
        base_options = python.BaseOptions(model_asset_path=model_path)
        options = vision.HandLandmarkerOptions(
            base_options=base_options,
            running_mode=vision.RunningMode.IMAGE,
            num_hands=max_hands,
            min_hand_detection_confidence=min_detection_confidence,
            min_hand_presence_confidence=min_tracking_confidence,
            min_tracking_confidence=min_tracking_confidence
        )
        
        self.detector = vision.HandLandmarker.create_from_options(options)
    
    def process_frame(self, frame: np.ndarray) -> Optional[List[HandLandmarks]]:
        self.frame_height, self.frame_width = frame.shape[:2]
        
        # Convert to MediaPipe Image
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
        
        # Detect
        result = self.detector.detect(mp_image)
        self.latest_result = result
        
        if not result.hand_landmarks:
            return None
        
        hands_data = []
        for idx, hand_lms in enumerate(result.hand_landmarks):
            # Get handedness
            handedness = "Right"
            confidence = 1.0
            if result.handedness and idx < len(result.handedness):
                handedness = result.handedness[idx][0].category_name
                confidence = result.handedness[idx][0].score
            
            landmarks = []
            normalized_landmarks = []
            
            for lm in hand_lms:
                px = int(lm.x * self.frame_width)
                py = int(lm.y * self.frame_height)
                landmarks.append((px, py))
                normalized_landmarks.append((lm.x, lm.y, lm.z))
            
            hands_data.append(HandLandmarks(
                landmarks=landmarks,
                normalized_landmarks=normalized_landmarks,
                handedness=handedness,
                confidence=confidence
            ))
        
        return hands_data
    
    def draw_landmarks(self, frame: np.ndarray, hand: HandLandmarks) -> np.ndarray:
        """Draw hand landmarks on frame"""
        landmarks = hand.landmarks
        
        # Connections for hand
        connections = [
            (0, 1), (1, 2), (2, 3), (3, 4),
            (0, 5), (5, 6), (6, 7), (7, 8),
            (0, 9), (9, 10), (10, 11), (11, 12),
            (0, 13), (13, 14), (14, 15), (15, 16),
            (0, 17), (17, 18), (18, 19), (19, 20),
            (5, 9), (9, 13), (13, 17)
        ]
        
        # Draw connections
        for conn in connections:
            if conn[0] < len(landmarks) and conn[1] < len(landmarks):
                cv2.line(frame, landmarks[conn[0]], landmarks[conn[1]], (0, 255, 0), 2)
        
        # Draw landmarks
        for i, lm in enumerate(landmarks):
            color = (0, 0, 255) if i in [4, 8, 12, 16, 20] else (0, 255, 0)
            cv2.circle(frame, lm, 5, color, -1)
        
        return frame
    
    def release(self):
        self.detector.close()


# Create the appropriate tracker class
class HandTracker:
    """Hand Tracker wrapper - auto-selects appropriate API version"""
    
    WRIST = 0
    THUMB_CMC = 1
    THUMB_MCP = 2
    THUMB_IP = 3
    THUMB_TIP = 4
    INDEX_MCP = 5
    INDEX_PIP = 6
    INDEX_DIP = 7
    INDEX_TIP = 8
    MIDDLE_MCP = 9
    MIDDLE_PIP = 10
    MIDDLE_DIP = 11
    MIDDLE_TIP = 12
    RING_MCP = 13
    RING_PIP = 14
    RING_DIP = 15
    RING_TIP = 16
    PINKY_MCP = 17
    PINKY_PIP = 18
    PINKY_DIP = 19
    PINKY_TIP = 20
    
    def __init__(self, max_hands=1, min_detection_confidence=0.7,
                 min_tracking_confidence=0.7, model_complexity=0):
        
        # Try Tasks API first, fall back to legacy
        try:
            self._tracker = HandTrackerTasks(
                max_hands=max_hands,
                min_detection_confidence=min_detection_confidence,
                min_tracking_confidence=min_tracking_confidence,
                model_complexity=model_complexity
            )
            self._api = "tasks"
        except Exception as e:
            print(f"[MediaPipe] Tasks API failed ({e}), trying legacy...")
            self._tracker = HandTrackerLegacy(
                max_hands=max_hands,
                min_detection_confidence=min_detection_confidence,
                min_tracking_confidence=min_tracking_confidence,
                model_complexity=model_complexity
            )
            self._api = "legacy"
        
        self.frame_width = 640
        self.frame_height = 480
    
    def process_frame(self, frame: np.ndarray) -> Optional[List[HandLandmarks]]:
        result = self._tracker.process_frame(frame)
        self.frame_width = self._tracker.frame_width
        self.frame_height = self._tracker.frame_height
        return result
    
    def get_fingertips(self, hand: HandLandmarks) -> Dict[str, Tuple[int, int]]:
        return {
            'thumb': hand.landmarks[self.THUMB_TIP],
            'index': hand.landmarks[self.INDEX_TIP],
            'middle': hand.landmarks[self.MIDDLE_TIP],
            'ring': hand.landmarks[self.RING_TIP],
            'pinky': hand.landmarks[self.PINKY_TIP]
        }
    
    def get_landmark(self, hand: HandLandmarks, landmark_id: int) -> Tuple[int, int]:
        return hand.landmarks[landmark_id]
    
    def is_finger_up(self, hand: HandLandmarks, finger: str) -> bool:
        landmarks = hand.landmarks
        
        if finger == 'thumb':
            if hand.handedness == "Right":
                return landmarks[self.THUMB_TIP][0] < landmarks[self.THUMB_IP][0]
            else:
                return landmarks[self.THUMB_TIP][0] > landmarks[self.THUMB_IP][0]
        
        finger_tips = {
            'index': (self.INDEX_TIP, self.INDEX_PIP),
            'middle': (self.MIDDLE_TIP, self.MIDDLE_PIP),
            'ring': (self.RING_TIP, self.RING_PIP),
            'pinky': (self.PINKY_TIP, self.PINKY_PIP)
        }
        
        if finger in finger_tips:
            tip_id, pip_id = finger_tips[finger]
            return landmarks[tip_id][1] < landmarks[pip_id][1]
        
        return False
    
    def count_fingers_up(self, hand: HandLandmarks) -> int:
        return sum(self.is_finger_up(hand, f) for f in ['thumb', 'index', 'middle', 'ring', 'pinky'])
    
    def get_fingers_status(self, hand: HandLandmarks) -> List[bool]:
        return [self.is_finger_up(hand, f) for f in ['thumb', 'index', 'middle', 'ring', 'pinky']]
    
    def draw_landmarks(self, frame: np.ndarray, hand: HandLandmarks) -> np.ndarray:
        return self._tracker.draw_landmarks(frame, hand)
    
    def get_palm_center(self, hand: HandLandmarks) -> Tuple[int, int]:
        palm_indices = [0, 5, 9, 13, 17]
        x_sum = sum(hand.landmarks[i][0] for i in palm_indices)
        y_sum = sum(hand.landmarks[i][1] for i in palm_indices)
        return (x_sum // len(palm_indices), y_sum // len(palm_indices))
    
    def release(self):
        self._tracker.release()
