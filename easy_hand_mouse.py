"""
🖐️ Easy Hand Gesture Mouse Control
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
A beginner-friendly, single-file Python implementation for controlling
your computer using natural hand gestures via webcam.

Features:
  ✓ Cursor Movement (smooth, jitter-free)
  ✓ Left/Right/Double Click
  ✓ Drag & Drop
  ✓ Scroll Mode
  ✓ Screenshot Capture
  ✓ Pause/Resume System

Controls:
- Index finger → Move cursor
- Thumb + Index pinch → Left click
- Thumb + Middle pinch → Right click  
- Index + Middle together → Double click
- Fist → Drag | Open palm → Release
- Two fingers (V) → Scroll mode
- Three fingers → Screenshot
- Open palm 2 sec → Pause/Resume
- Press 'Q' to quit, 'R' to reset
"""

import cv2
import numpy as np
import time
import os
import urllib.request
from datetime import datetime

# ═══════════════════════════════════════════════════════════════
# ⚙️ CONFIGURATION - Easy to tune!
# ═══════════════════════════════════════════════════════════════
SMOOTHENING = 7              # Cursor smoothness (higher = smoother, 1-10)
SMOOTH_FAST = 3              # Smoothing when moving fast
CLICK_DELAY = 0.5            # Seconds between clicks
SCROLL_SENSITIVITY = 30      # Scroll speed
FRAME_MARGIN = 80            # Edge margin to avoid jitter
CLICK_THRESHOLD = 40         # Distance for click detection
JITTER_THRESHOLD = 5         # Ignore tiny movements (pixels)
VELOCITY_THRESHOLD = 100     # Threshold for fast movement
CAM_WIDTH, CAM_HEIGHT = 640, 480

# Landmark IDs
THUMB_TIP, INDEX_TIP, MIDDLE_TIP, RING_TIP, PINKY_TIP = 4, 8, 12, 16, 20
THUMB_IP = 3
INDEX_PIP, MIDDLE_PIP, RING_PIP, PINKY_PIP = 6, 10, 14, 18

# ═══════════════════════════════════════════════════════════════
# 🛠️ HELPER FUNCTIONS
# ═══════════════════════════════════════════════════════════════
def distance(p1, p2):
    """Euclidean distance between two points"""
    return np.sqrt((p2[0] - p1[0])**2 + (p2[1] - p1[1])**2)

def take_screenshot():
    """Save screenshot with timestamp"""
    import pyautogui
    folder = "screenshots"
    os.makedirs(folder, exist_ok=True)
    filename = f"screenshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
    path = os.path.join(folder, filename)
    pyautogui.screenshot(path)
    return filename

def draw_ui(frame, fps, mode, gesture_text, is_paused):
    """Draw UI overlay"""
    h, w = frame.shape[:2]
    overlay = frame.copy()
    cv2.rectangle(overlay, (10, 10), (250, 130), (30, 30, 30), -1)
    frame = cv2.addWeighted(overlay, 0.7, frame, 0.3, 0)
    
    colors = {"MOVE": (0,255,0), "SCROLL": (255,165,0), "DRAG": (0,0,255), "PAUSED": (128,128,128)}
    color = colors.get(mode, (255,255,255))
    
    cv2.putText(frame, f"FPS: {int(fps)}", (20, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0,255,0), 2)
    cv2.putText(frame, f"Mode: {mode}", (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
    cv2.putText(frame, f"Gesture: {gesture_text}", (20, 85), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255,255,255), 1)
    status = "PAUSED" if is_paused else "ACTIVE"
    status_color = (0,0,255) if is_paused else (0,255,0)
    cv2.putText(frame, f"Status: {status}", (20, 110), cv2.FONT_HERSHEY_SIMPLEX, 0.5, status_color, 2)
    
    guide = "Q=Quit | Index=Move | Pinch=Click | V=Scroll | Fist=Drag"
    cv2.putText(frame, guide, (10, h-15), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (200,200,200), 1)
    
    return frame

def draw_hand_landmarks(frame, landmarks, w, h):
    """Draw hand landmarks on frame"""
    connections = [
        (0, 1), (1, 2), (2, 3), (3, 4),
        (0, 5), (5, 6), (6, 7), (7, 8),
        (0, 9), (9, 10), (10, 11), (11, 12),
        (0, 13), (13, 14), (14, 15), (15, 16),
        (0, 17), (17, 18), (18, 19), (19, 20),
        (5, 9), (9, 13), (13, 17)
    ]
    
    points = []
    for lm in landmarks:
        px, py = int(lm.x * w), int(lm.y * h)
        points.append((px, py))
    
    for conn in connections:
        cv2.line(frame, points[conn[0]], points[conn[1]], (0, 255, 0), 2)
    
    for i, pt in enumerate(points):
        color = (0, 0, 255) if i in [4, 8, 12, 16, 20] else (0, 255, 0)
        cv2.circle(frame, pt, 5, color, -1)
    
    return frame, points

# ═══════════════════════════════════════════════════════════════
# 🚀 MAIN FUNCTION
# ═══════════════════════════════════════════════════════════════
def main():
    import pyautogui
    import mediapipe as mp
    from mediapipe.tasks import python
    from mediapipe.tasks.python import vision
    
    pyautogui.FAILSAFE = False
    pyautogui.PAUSE = 0
    
    SCREEN_W, SCREEN_H = pyautogui.size()
    
    # Download model if needed
    model_path = os.path.join(os.path.dirname(__file__) or ".", "hand_landmarker.task")
    if not os.path.exists(model_path):
        print("[Setup] Downloading hand landmarker model...")
        url = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
        urllib.request.urlretrieve(url, model_path)
        print("[Setup] Model downloaded!")
    
    # Create hand landmarker
    base_options = python.BaseOptions(model_asset_path=model_path)
    options = vision.HandLandmarkerOptions(
        base_options=base_options,
        running_mode=vision.RunningMode.IMAGE,
        num_hands=1,
        min_hand_detection_confidence=0.7,
        min_hand_presence_confidence=0.7,
        min_tracking_confidence=0.7
    )
    detector = vision.HandLandmarker.create_from_options(options)
    
    # State variables
    prev_x, prev_y = SCREEN_W // 2, SCREEN_H // 2
    prev_time = time.time()
    click_cooldown = {}
    is_dragging = False
    is_paused = False
    pause_timer = 0
    prev_scroll_y = None
    mode = "MOVE"
    gesture_text = "None"
    
    def can_click(action):
        nonlocal click_cooldown
        now = time.time()
        if action not in click_cooldown or now - click_cooldown[action] > CLICK_DELAY:
            click_cooldown[action] = now
            return True
        return False
    
    def smooth_cursor(x, y):
        nonlocal prev_x, prev_y
        
        # Calculate movement distance for velocity-based smoothing
        dx = abs(x - prev_x)
        dy = abs(y - prev_y)
        movement = np.sqrt(dx**2 + dy**2)
        
        # Ignore micro-jitter (very small movements)
        if dx < JITTER_THRESHOLD and dy < JITTER_THRESHOLD:
            return int(prev_x), int(prev_y)
        
        # Adaptive smoothing: less smoothing for fast movements, more for slow
        if movement > VELOCITY_THRESHOLD:
            smooth_factor = SMOOTH_FAST  # Fast movement = less smoothing = snappier
        elif movement > VELOCITY_THRESHOLD / 2:
            # Interpolate between fast and slow smoothing
            ratio = movement / VELOCITY_THRESHOLD
            smooth_factor = SMOOTHENING - (SMOOTHENING - SMOOTH_FAST) * ratio
        else:
            smooth_factor = SMOOTHENING  # Slow movement = more smoothing = precise
        
        smooth_factor = max(1, smooth_factor)
        
        # Apply exponential moving average
        new_x = prev_x + (x - prev_x) / smooth_factor
        new_y = prev_y + (y - prev_y) / smooth_factor
        
        prev_x, prev_y = new_x, new_y
        return int(new_x), int(new_y)
    
    def is_finger_up(lms, tip_id, pip_id, w, h):
        tip_y = int(lms[tip_id].y * h)
        pip_y = int(lms[pip_id].y * h)
        return tip_y < pip_y
    
    def count_fingers(lms, w, h):
        fingers = []
        # Thumb
        thumb_tip_x = int(lms[THUMB_TIP].x * w)
        thumb_ip_x = int(lms[THUMB_IP].x * w)
        fingers.append(thumb_tip_x < thumb_ip_x)
        # Others
        fingers.append(is_finger_up(lms, INDEX_TIP, INDEX_PIP, w, h))
        fingers.append(is_finger_up(lms, MIDDLE_TIP, MIDDLE_PIP, w, h))
        fingers.append(is_finger_up(lms, RING_TIP, RING_PIP, w, h))
        fingers.append(is_finger_up(lms, PINKY_TIP, PINKY_PIP, w, h))
        return fingers
    
    print("\n" + "="*50)
    print("  🖐️ Hand Gesture Mouse Control")
    print("="*50)
    print("Controls: Q=Quit | R=Reset")
    print("="*50 + "\n")
    
    # Initialize camera with retry logic and error handling
    print("[Camera] Initializing...")
    cap = None
    for idx in [0, 1, 2]:
        try:
            print(f"[Camera] Trying index {idx}...")
            cap = cv2.VideoCapture(idx, cv2.CAP_DSHOW)
            
            if cap.isOpened():
                # Set properties with error handling
                try:
                    cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAM_WIDTH)
                    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAM_HEIGHT)
                except:
                    pass  # Some cameras don't support setting resolution
                
                time.sleep(0.3)
                ret, test_frame = cap.read()
                
                if ret and test_frame is not None:
                    print(f"[Camera] ✓ Connected to camera {idx}")
                    break
            
            cap.release()
            cap = None
        except Exception as e:
            print(f"[Camera] Error with camera {idx}: {e}")
            if cap:
                try:
                    cap.release()
                except:
                    pass
            cap = None
    
    if cap is None:
        print("\n[Error] ❌ No camera found!")
        print("  Possible causes:")
        print("  • Camera is being used by another app")
        print("  • Camera is not connected")
        print("  • Close other apps using the camera (Streamlit, Zoom, etc.)")
        input("\nPress Enter to exit...")
        return
    
    print("[Ready] 🎯 Show your hand to start!\n")
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        frame = cv2.flip(frame, 1)
        h, w = frame.shape[:2]
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # FPS
        curr_time = time.time()
        fps = 1 / (curr_time - prev_time) if curr_time != prev_time else 30
        prev_time = curr_time
        
        # Process hand
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        result = detector.detect(mp_image)
        
        if result.hand_landmarks:
            lms = result.hand_landmarks[0]
            frame, points = draw_hand_landmarks(frame, lms, w, h)
            
            # Get key points
            thumb = points[THUMB_TIP]
            index = points[INDEX_TIP]
            middle = points[MIDDLE_TIP]
            
            fingers = count_fingers(lms, w, h)
            fingers_up = sum(fingers)
            
            # PAUSE/RESUME
            if fingers_up == 5:
                if pause_timer == 0:
                    pause_timer = time.time()
                elif time.time() - pause_timer > 2:
                    is_paused = not is_paused
                    pause_timer = 0
                    print(f"[System] {'PAUSED' if is_paused else 'RESUMED'}")
            else:
                pause_timer = 0
            
            if is_paused:
                mode = "PAUSED"
                gesture_text = "System Paused"
            else:
                # SCREENSHOT
                if fingers[1] and fingers[2] and fingers[3] and not fingers[4]:
                    if can_click("screenshot"):
                        fname = take_screenshot()
                        gesture_text = "Screenshot!"
                        print(f"[Screenshot] Saved: {fname}")
                
                # DRAG
                elif fingers_up == 0:
                    mode = "DRAG"
                    gesture_text = "Dragging"
                    if not is_dragging:
                        pyautogui.mouseDown()
                        is_dragging = True
                        print("[Action] Drag Started")
                    ix, iy = index
                    sx = int(np.interp(ix, (FRAME_MARGIN, w-FRAME_MARGIN), (0, SCREEN_W)))
                    sy = int(np.interp(iy, (FRAME_MARGIN, h-FRAME_MARGIN), (0, SCREEN_H)))
                    sx, sy = smooth_cursor(sx, sy)
                    pyautogui.moveTo(sx, sy)
                
                # RELEASE DRAG
                elif fingers_up == 5 and is_dragging:
                    pyautogui.mouseUp()
                    is_dragging = False
                    mode = "MOVE"
                    gesture_text = "Released"
                    print("[Action] Drag Released")
                
                # SCROLL
                elif fingers[1] and fingers[2] and not fingers[3] and not fingers[4]:
                    mode = "SCROLL"
                    gesture_text = "Scrolling"
                    center_y = (index[1] + middle[1]) // 2
                    if prev_scroll_y is not None:
                        delta = prev_scroll_y - center_y
                        if abs(delta) > 5:
                            pyautogui.scroll(int(delta / SCROLL_SENSITIVITY * 10))
                    prev_scroll_y = center_y
                
                # CLICKS
                else:
                    prev_scroll_y = None
                    mode = "MOVE"
                    
                    thumb_index_dist = distance(thumb, index)
                    thumb_middle_dist = distance(thumb, middle)
                    index_middle_dist = distance(index, middle)
                    
                    if thumb_index_dist < CLICK_THRESHOLD and fingers[1]:
                        gesture_text = "Left Click"
                        if can_click("left"):
                            pyautogui.click()
                            print("[Action] Left Click")
                            cv2.circle(frame, index, 20, (0,255,0), -1)
                    
                    elif thumb_middle_dist < CLICK_THRESHOLD and fingers[2]:
                        gesture_text = "Right Click"
                        if can_click("right"):
                            pyautogui.rightClick()
                            print("[Action] Right Click")
                            cv2.circle(frame, middle, 20, (0,0,255), -1)
                    
                    elif index_middle_dist < CLICK_THRESHOLD and fingers[1] and fingers[2]:
                        gesture_text = "Double Click"
                        if can_click("double"):
                            pyautogui.doubleClick()
                            print("[Action] Double Click")
                    
                    elif fingers[1] and not fingers[2] and not fingers[3]:
                        gesture_text = "Moving"
                        ix, iy = index
                        sx = int(np.interp(ix, (FRAME_MARGIN, w-FRAME_MARGIN), (0, SCREEN_W)))
                        sy = int(np.interp(iy, (FRAME_MARGIN, h-FRAME_MARGIN), (0, SCREEN_H)))
                        sx, sy = smooth_cursor(sx, sy)
                        pyautogui.moveTo(sx, sy)
                    else:
                        gesture_text = "None"
        else:
            gesture_text = "No hand"
            prev_scroll_y = None
        
        frame = draw_ui(frame, fps, mode, gesture_text, is_paused)
        cv2.imshow("Hand Gesture Mouse", frame)
        
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q') or key == ord('Q'):
            break
        elif key == ord('r') or key == ord('R'):
            prev_x, prev_y = SCREEN_W // 2, SCREEN_H // 2
            is_paused = False
            is_dragging = False
            print("[System] Reset")
    
    cap.release()
    cv2.destroyAllWindows()
    detector.close()
    print("\n[Goodbye] 👋\n")

if __name__ == "__main__":
    main()
