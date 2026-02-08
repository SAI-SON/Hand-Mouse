"""
🤖 AI Gesture + Voice Controlled Virtual OS Assistant
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Full touchless control system combining Hand Gestures + Voice Commands
Control your computer without touching it!

HAND GESTURES:
  ☝️  Index finger      → Move cursor
  🤏 Thumb + Index     → Left click
  🤏 Thumb + Middle    → Right click
  ✊ Fist              → Drag mode
  ✌️  V-gesture         → Scroll
  🤟 Three fingers     → Voice mode
  🖐️  Open palm         → Pause
  🤙 Thumb + Pinky     → Switch modes

VOICE COMMANDS:
  🌐 "Open YouTube", "Search for...", "Close tab"
  🎵 "Play", "Pause", "Next song", "Volume up"
  📱 "Open notepad", "Open VS Code", "Close application"
  ⚙️  "Lock screen", "Show desktop", "Screenshot"

Run: streamlit run app.py
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import streamlit as st
import cv2
import numpy as np
import time
import os
import json
import threading
import subprocess
import webbrowser
import urllib.request
from datetime import datetime
from queue import Queue

# ═══════════════════════════════════════════════════════════════
# ⚙️ CONFIGURATION
# ═══════════════════════════════════════════════════════════════
DEFAULT_CONFIG = {
    "smoothening": 5,
    "click_delay": 0.5,
    "scroll_sensitivity": 30,
    "frame_margin": 100,
    "click_threshold": 35,
    "jitter_threshold": 3,
    "voice_enabled": True,
    "tts_enabled": True,
    "wake_word": "assistant",
    "voice_timeout": 5,
    "confirm_dangerous": True,
}

# Landmark IDs
THUMB_TIP, INDEX_TIP, MIDDLE_TIP, RING_TIP, PINKY_TIP = 4, 8, 12, 16, 20
THUMB_IP = 3
INDEX_PIP, MIDDLE_PIP, RING_PIP, PINKY_PIP = 6, 10, 14, 18

# ═══════════════════════════════════════════════════════════════
# 🗣️ VOICE COMMAND DEFINITIONS
# ═══════════════════════════════════════════════════════════════
VOICE_COMMANDS = {
    # Browser Control
    "browser": {
        "open youtube": lambda: webbrowser.open("https://youtube.com"),
        "open google": lambda: webbrowser.open("https://google.com"),
        "open chatgpt": lambda: webbrowser.open("https://chat.openai.com"),
        "open github": lambda: webbrowser.open("https://github.com"),
        "open twitter": lambda: webbrowser.open("https://twitter.com"),
        "open facebook": lambda: webbrowser.open("https://facebook.com"),
        "open instagram": lambda: webbrowser.open("https://instagram.com"),
        "open whatsapp": lambda: webbrowser.open("https://web.whatsapp.com"),
        "open gmail": lambda: webbrowser.open("https://mail.google.com"),
        "new tab": lambda: pyautogui.hotkey('ctrl', 't'),
        "close tab": lambda: pyautogui.hotkey('ctrl', 'w'),
        "refresh": lambda: pyautogui.hotkey('ctrl', 'r'),
        "refresh page": lambda: pyautogui.hotkey('ctrl', 'r'),
        "go back": lambda: pyautogui.hotkey('alt', 'left'),
        "go forward": lambda: pyautogui.hotkey('alt', 'right'),
        "scroll down": lambda: pyautogui.scroll(-5),
        "scroll up": lambda: pyautogui.scroll(5),
        "page down": lambda: pyautogui.press('pagedown'),
        "page up": lambda: pyautogui.press('pageup'),
        "zoom in": lambda: pyautogui.hotkey('ctrl', 'plus'),
        "zoom out": lambda: pyautogui.hotkey('ctrl', 'minus'),
    },
    
    # Application Control
    "apps": {
        "open notepad": lambda: os.startfile("notepad.exe"),
        "open calculator": lambda: os.startfile("calc.exe"),
        "open file explorer": lambda: os.startfile("explorer.exe"),
        "open vs code": lambda: subprocess.Popen(["code"]),
        "open command prompt": lambda: os.startfile("cmd.exe"),
        "open powershell": lambda: os.startfile("powershell.exe"),
        "open task manager": lambda: subprocess.Popen(["taskmgr"]),
        "open settings": lambda: os.startfile("ms-settings:"),
        "open paint": lambda: os.startfile("mspaint.exe"),
        "open word": lambda: subprocess.Popen(["start", "winword"], shell=True),
        "open excel": lambda: subprocess.Popen(["start", "excel"], shell=True),
        "switch window": lambda: pyautogui.hotkey('alt', 'tab'),
        "close window": lambda: pyautogui.hotkey('alt', 'F4'),
        "minimize": lambda: pyautogui.hotkey('win', 'down'),
        "maximize": lambda: pyautogui.hotkey('win', 'up'),
        "minimize all": lambda: pyautogui.hotkey('win', 'd'),
    },
    
    # Media Control
    "media": {
        "play": lambda: pyautogui.press('playpause'),
        "pause": lambda: pyautogui.press('playpause'),
        "play pause": lambda: pyautogui.press('playpause'),
        "next": lambda: pyautogui.press('nexttrack'),
        "next song": lambda: pyautogui.press('nexttrack'),
        "previous": lambda: pyautogui.press('prevtrack'),
        "previous song": lambda: pyautogui.press('prevtrack'),
        "volume up": lambda: pyautogui.press('volumeup'),
        "increase volume": lambda: pyautogui.press('volumeup'),
        "volume down": lambda: pyautogui.press('volumedown'),
        "decrease volume": lambda: pyautogui.press('volumedown'),
        "mute": lambda: pyautogui.press('volumemute'),
        "unmute": lambda: pyautogui.press('volumemute'),
        "stop": lambda: pyautogui.press('stop'),
    },
    
    # System Control
    "system": {
        "lock screen": lambda: subprocess.run(["rundll32.exe", "user32.dll,LockWorkStation"]),
        "show desktop": lambda: pyautogui.hotkey('win', 'd'),
        "screenshot": lambda: pyautogui.hotkey('win', 'shift', 's'),
        "take screenshot": lambda: pyautogui.hotkey('win', 'shift', 's'),
        "copy": lambda: pyautogui.hotkey('ctrl', 'c'),
        "paste": lambda: pyautogui.hotkey('ctrl', 'v'),
        "cut": lambda: pyautogui.hotkey('ctrl', 'x'),
        "undo": lambda: pyautogui.hotkey('ctrl', 'z'),
        "redo": lambda: pyautogui.hotkey('ctrl', 'y'),
        "select all": lambda: pyautogui.hotkey('ctrl', 'a'),
        "save": lambda: pyautogui.hotkey('ctrl', 's'),
        "find": lambda: pyautogui.hotkey('ctrl', 'f'),
        "escape": lambda: pyautogui.press('escape'),
        "enter": lambda: pyautogui.press('enter'),
    },
    
    # Dangerous commands (require confirmation)
    "dangerous": {
        "shutdown": lambda: subprocess.run(["shutdown", "/s", "/t", "30"]),
        "shut down": lambda: subprocess.run(["shutdown", "/s", "/t", "30"]),
        "restart": lambda: subprocess.run(["shutdown", "/r", "/t", "30"]),
        "restart computer": lambda: subprocess.run(["shutdown", "/r", "/t", "30"]),
        "sleep": lambda: subprocess.run(["rundll32.exe", "powrprof.dll,SetSuspendState", "0", "1", "0"]),
        "sleep mode": lambda: subprocess.run(["rundll32.exe", "powrprof.dll,SetSuspendState", "0", "1", "0"]),
    },
    
    # Assistant Control
    "assistant": {
        "stop listening": "stop_voice",
        "pause assistant": "pause",
        "resume assistant": "resume",
        "exit assistant": "exit",
        "stop program": "exit",
        "goodbye": "exit",
    }
}

# Synonym mapping
SYNONYMS = {
    "close tab": ["exit tab", "terminate tab"],
    "open youtube": ["youtube", "go to youtube"],
    "open google": ["google", "go to google"],
    "play": ["start playing", "resume"],
    "pause": ["stop playing"],
    "volume up": ["louder", "turn up"],
    "volume down": ["quieter", "turn down"],
    "shutdown": ["turn off", "power off"],
    "screenshot": ["capture screen", "screen capture"],
}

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

def is_finger_up(lms, tip_id, pip_id, w, h):
    tip_y = int(lms[tip_id].y * h)
    pip_y = int(lms[pip_id].y * h)
    return tip_y < pip_y

def count_fingers(lms, w, h):
    fingers = []
    thumb_tip_x = int(lms[THUMB_TIP].x * w)
    thumb_ip_x = int(lms[THUMB_IP].x * w)
    fingers.append(thumb_tip_x < thumb_ip_x)
    fingers.append(is_finger_up(lms, INDEX_TIP, INDEX_PIP, w, h))
    fingers.append(is_finger_up(lms, MIDDLE_TIP, MIDDLE_PIP, w, h))
    fingers.append(is_finger_up(lms, RING_TIP, RING_PIP, w, h))
    fingers.append(is_finger_up(lms, PINKY_TIP, PINKY_PIP, w, h))
    return fingers

# ═══════════════════════════════════════════════════════════════
# 🗣️ VOICE PROCESSING
# ═══════════════════════════════════════════════════════════════
class VoiceAssistant:
    """Voice recognition and TTS system"""
    
    def __init__(self):
        self.is_listening = False
        self.last_command = None
        self.command_queue = Queue()
        self.tts_queue = Queue()
        self.recognizer = None
        self.microphone = None
        self.tts_engine = None
        self._init_voice()
    
    def _init_voice(self):
        """Initialize speech recognition and TTS"""
        try:
            import speech_recognition as sr
            self.recognizer = sr.Recognizer()
            self.microphone = sr.Microphone()
            
            # Adjust for ambient noise
            with self.microphone as source:
                self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
        except Exception as e:
            print(f"[Voice] Speech recognition init failed: {e}")
        
        try:
            import pyttsx3
            self.tts_engine = pyttsx3.init()
            self.tts_engine.setProperty('rate', 180)
            self.tts_engine.setProperty('volume', 0.9)
        except Exception as e:
            print(f"[Voice] TTS init failed: {e}")
    
    def speak(self, text):
        """Text to speech"""
        if self.tts_engine:
            try:
                self.tts_engine.say(text)
                self.tts_engine.runAndWait()
            except:
                pass
    
    def listen(self, timeout=5):
        """Listen for voice command"""
        if not self.recognizer or not self.microphone:
            return None
        
        try:
            import speech_recognition as sr
            with self.microphone as source:
                audio = self.recognizer.listen(source, timeout=timeout, phrase_time_limit=5)
            
            try:
                text = self.recognizer.recognize_google(audio).lower()
                return text
            except sr.UnknownValueError:
                return None
            except sr.RequestError:
                return None
        except Exception as e:
            return None
    
    def process_command(self, text):
        """Process voice command and return action"""
        if not text:
            return None, None
        
        text = text.lower().strip()
        
        # Remove filler words
        fillers = ["please", "can you", "could you", "would you", "i want to", "i need to"]
        for filler in fillers:
            text = text.replace(filler, "").strip()
        
        # Check synonyms first
        for cmd, synonyms in SYNONYMS.items():
            for syn in synonyms:
                if syn in text:
                    text = text.replace(syn, cmd)
        
        # Search for command
        for category, commands in VOICE_COMMANDS.items():
            for cmd, action in commands.items():
                if cmd in text:
                    return category, (cmd, action)
        
        # Check for search command
        if "search" in text or "search for" in text:
            query = text.replace("search for", "").replace("search", "").strip()
            if query:
                return "browser", ("search", lambda: webbrowser.open(f"https://google.com/search?q={query}"))
        
        return None, None
    
    def execute_command(self, category, command_tuple, confirm_dangerous=True):
        """Execute a voice command"""
        if not command_tuple:
            return False, "No command"
        
        cmd_name, action = command_tuple
        
        # Handle string actions (special commands)
        if isinstance(action, str):
            return True, action
        
        # Confirm dangerous commands
        if category == "dangerous" and confirm_dangerous:
            return "confirm", cmd_name
        
        # Execute the command
        try:
            action()
            return True, cmd_name
        except Exception as e:
            return False, str(e)

# ═══════════════════════════════════════════════════════════════
# 🎨 STREAMLIT UI
# ═══════════════════════════════════════════════════════════════
st.set_page_config(
    page_title="AI Virtual OS Assistant",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-align: center;
        padding: 1rem 0;
    }
    .status-active { background: linear-gradient(135deg, #00b894, #00cec9); color: white; }
    .status-paused { background: linear-gradient(135deg, #e17055, #d63031); color: white; }
    .status-voice { background: linear-gradient(135deg, #6c5ce7, #a29bfe); color: white; }
    .status-box {
        padding: 1rem; border-radius: 10px; margin: 0.5rem 0;
        text-align: center; font-weight: bold;
    }
    .mode-card {
        background: linear-gradient(135deg, #2d3436, #1e272e);
        padding: 1rem; border-radius: 15px; margin: 0.5rem 0;
        border-left: 4px solid #667eea;
    }
    .voice-indicator {
        animation: pulse 1.5s infinite;
        background: #6c5ce7;
        padding: 0.5rem 1rem;
        border-radius: 20px;
        display: inline-block;
    }
    @keyframes pulse {
        0% { opacity: 1; }
        50% { opacity: 0.5; }
        100% { opacity: 1; }
    }
    .command-log {
        background: #1e1e1e;
        padding: 0.5rem;
        border-radius: 5px;
        font-family: monospace;
        font-size: 0.8rem;
    }
</style>
""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════
# 📊 SESSION STATE
# ═══════════════════════════════════════════════════════════════
if "running" not in st.session_state:
    st.session_state.running = False
if "is_paused" not in st.session_state:
    st.session_state.is_paused = False
if "mode" not in st.session_state:
    st.session_state.mode = "GESTURE"
if "gesture" not in st.session_state:
    st.session_state.gesture = "None"
if "fps" not in st.session_state:
    st.session_state.fps = 0
if "config" not in st.session_state:
    st.session_state.config = DEFAULT_CONFIG.copy()
if "action_log" not in st.session_state:
    st.session_state.action_log = []
if "voice_status" not in st.session_state:
    st.session_state.voice_status = "Idle"
if "last_voice_cmd" not in st.session_state:
    st.session_state.last_voice_cmd = ""
if "voice_active" not in st.session_state:
    st.session_state.voice_active = False
if "custom_commands" not in st.session_state:
    st.session_state.custom_commands = {}
if "pending_confirm" not in st.session_state:
    st.session_state.pending_confirm = None

# ═══════════════════════════════════════════════════════════════
# 🎛️ SIDEBAR
# ═══════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("## ⚙️ Settings")
    
    # Tabs for different settings
    tab1, tab2, tab3 = st.tabs(["🖱️ Gesture", "🎤 Voice", "🎯 Custom"])
    
    with tab1:
        st.session_state.config["smoothening"] = st.slider(
            "Cursor Smoothness", 1, 10, st.session_state.config["smoothening"])
        st.session_state.config["click_delay"] = st.slider(
            "Click Cooldown", 0.1, 1.0, st.session_state.config["click_delay"], 0.1)
        st.session_state.config["click_threshold"] = st.slider(
            "Click Threshold", 20, 60, st.session_state.config["click_threshold"])
        st.session_state.config["scroll_sensitivity"] = st.slider(
            "Scroll Speed", 10, 50, st.session_state.config["scroll_sensitivity"])
    
    with tab2:
        st.session_state.config["voice_enabled"] = st.checkbox(
            "Enable Voice Control", st.session_state.config["voice_enabled"])
        st.session_state.config["tts_enabled"] = st.checkbox(
            "Enable Voice Feedback", st.session_state.config["tts_enabled"])
        st.session_state.config["confirm_dangerous"] = st.checkbox(
            "Confirm Dangerous Commands", st.session_state.config["confirm_dangerous"])
        st.session_state.config["wake_word"] = st.text_input(
            "Wake Word", st.session_state.config["wake_word"])
    
    with tab3:
        st.markdown("### Add Custom Command")
        custom_phrase = st.text_input("Voice Phrase", placeholder="e.g., open my project")
        custom_action = st.selectbox("Action Type", ["Open URL", "Open App", "Run Command"])
        custom_value = st.text_input("Value", placeholder="URL, app name, or command")
        
        if st.button("➕ Add Command"):
            if custom_phrase and custom_value:
                st.session_state.custom_commands[custom_phrase.lower()] = {
                    "type": custom_action,
                    "value": custom_value
                }
                st.success(f"Added: '{custom_phrase}'")
        
        if st.session_state.custom_commands:
            st.markdown("### Your Commands")
            for phrase in list(st.session_state.custom_commands.keys()):
                cols = st.columns([3, 1])
                cols[0].text(phrase)
                if cols[1].button("🗑️", key=f"del_{phrase}"):
                    del st.session_state.custom_commands[phrase]
                    st.rerun()
    
    st.markdown("---")
    if st.button("🔄 Reset All", use_container_width=True):
        st.session_state.config = DEFAULT_CONFIG.copy()
        st.rerun()

# ═══════════════════════════════════════════════════════════════
# 🏠 MAIN CONTENT
# ═══════════════════════════════════════════════════════════════
st.markdown('<h1 class="main-header">🤖 AI Virtual OS Assistant</h1>', unsafe_allow_html=True)
st.markdown('<p style="text-align:center;color:#888;">Control your computer with hand gestures and voice commands</p>', unsafe_allow_html=True)

# Control buttons
col1, col2, col3, col4 = st.columns(4)
with col1:
    start_btn = st.button("▶️ Start", use_container_width=True, type="primary")
with col2:
    stop_btn = st.button("⏹️ Stop", use_container_width=True)
with col3:
    pause_btn = st.button("⏸️ Pause", use_container_width=True)
with col4:
    voice_btn = st.button("🎤 Voice Mode", use_container_width=True)

if start_btn:
    st.session_state.running = True
    st.session_state.is_paused = False
if stop_btn:
    st.session_state.running = False
if pause_btn:
    st.session_state.is_paused = not st.session_state.is_paused
if voice_btn:
    st.session_state.voice_active = not st.session_state.voice_active
    st.session_state.mode = "VOICE" if st.session_state.voice_active else "GESTURE"

# Pending confirmation
if st.session_state.pending_confirm:
    st.warning(f"⚠️ Confirm: Are you sure you want to '{st.session_state.pending_confirm}'?")
    cols = st.columns(2)
    if cols[0].button("✅ Yes, proceed", type="primary"):
        # Execute the dangerous command
        import pyautogui
        if st.session_state.pending_confirm in ["shutdown", "shut down"]:
            subprocess.run(["shutdown", "/s", "/t", "30"])
        elif st.session_state.pending_confirm in ["restart", "restart computer"]:
            subprocess.run(["shutdown", "/r", "/t", "30"])
        st.session_state.pending_confirm = None
        st.rerun()
    if cols[1].button("❌ Cancel"):
        st.session_state.pending_confirm = None
        st.rerun()

# Layout
main_col, info_col = st.columns([2, 1])

with info_col:
    # Status
    if st.session_state.voice_active:
        status_class = "status-voice"
        status_text = "🎤 VOICE MODE"
    elif st.session_state.is_paused:
        status_class = "status-paused"
        status_text = "⏸️ PAUSED"
    else:
        status_class = "status-active"
        status_text = "✅ ACTIVE"
    
    st.markdown(f'<div class="status-box {status_class}">{status_text}</div>', unsafe_allow_html=True)
    
    # Metrics
    col_a, col_b = st.columns(2)
    col_a.metric("Mode", st.session_state.mode)
    col_b.metric("FPS", st.session_state.fps)
    
    st.metric("Current Gesture", st.session_state.gesture)
    
    if st.session_state.last_voice_cmd:
        st.info(f"🗣️ Last command: {st.session_state.last_voice_cmd}")
    
    st.markdown("---")
    
    # Mode tabs
    mode_tab1, mode_tab2 = st.tabs(["✋ Gestures", "🎤 Voice"])
    
    with mode_tab1:
        gestures = [
            ("☝️ Index", "Move cursor"),
            ("🤏 Thumb+Index", "Left click"),
            ("🤏 Thumb+Middle", "Right click"),
            ("✊ Fist", "Drag"),
            ("✌️ V-gesture", "Scroll"),
            ("🤟 Three fingers", "Voice mode"),
            ("🖐️ Palm", "Pause"),
        ]
        for g, a in gestures:
            st.markdown(f"**{g}** → {a}")
    
    with mode_tab2:
        st.markdown("**🌐 Browser**")
        st.code("Open YouTube, Search for..., Close tab", language=None)
        st.markdown("**🎵 Media**")
        st.code("Play, Pause, Next song, Volume up", language=None)
        st.markdown("**📱 Apps**")
        st.code("Open notepad, Open VS Code", language=None)
        st.markdown("**⚙️ System**")
        st.code("Lock screen, Screenshot, Show desktop", language=None)
    
    st.markdown("---")
    st.markdown("### 📋 Action Log")
    for log in st.session_state.action_log[-8:]:
        st.markdown(f'<div class="command-log">{log}</div>', unsafe_allow_html=True)

with main_col:
    video_placeholder = st.empty()
    voice_status_placeholder = st.empty()
    
    if st.session_state.running:
        try:
            import pyautogui
            import mediapipe as mp
            from mediapipe.tasks import python
            from mediapipe.tasks.python import vision
            
            pyautogui.FAILSAFE = False
            pyautogui.PAUSE = 0
            SCREEN_W, SCREEN_H = pyautogui.size()
            
            # Load model
            model_path = os.path.join(os.path.dirname(__file__) or ".", "hand_landmarker.task")
            if not os.path.exists(model_path):
                with st.spinner("Downloading hand landmarker model..."):
                    url = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
                    urllib.request.urlretrieve(url, model_path)
            
            # Create detector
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
            
            # Initialize voice assistant
            voice_assistant = None
            if st.session_state.config["voice_enabled"]:
                try:
                    voice_assistant = VoiceAssistant()
                except:
                    st.warning("Voice recognition not available. Install: pip install SpeechRecognition pyttsx3 pyaudio")
            
            # State variables
            prev_x, prev_y = SCREEN_W // 2, SCREEN_H // 2
            prev_time = time.time()
            click_cooldown = {}
            is_dragging = False
            pause_timer = 0
            prev_scroll_y = None
            voice_mode_timer = 0
            
            config = st.session_state.config
            
            def can_click(action):
                nonlocal click_cooldown
                now = time.time()
                if action not in click_cooldown or now - click_cooldown[action] > config["click_delay"]:
                    click_cooldown[action] = now
                    return True
                return False
            
            def smooth_cursor(x, y):
                nonlocal prev_x, prev_y
                if abs(x - prev_x) < config["jitter_threshold"] and abs(y - prev_y) < config["jitter_threshold"]:
                    return prev_x, prev_y
                new_x = prev_x + (x - prev_x) / config["smoothening"]
                new_y = prev_y + (y - prev_y) / config["smoothening"]
                prev_x, prev_y = new_x, new_y
                return int(new_x), int(new_y)
            
            def add_log(msg):
                timestamp = datetime.now().strftime("%H:%M:%S")
                st.session_state.action_log.append(f"[{timestamp}] {msg}")
                if len(st.session_state.action_log) > 30:
                    st.session_state.action_log = st.session_state.action_log[-30:]
            
            # Camera
            cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            
            if not cap.isOpened():
                st.error("❌ Could not open camera!")
                st.session_state.running = False
            else:
                add_log("🟢 System started")
                
                while st.session_state.running:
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
                    st.session_state.fps = int(fps)
                    
                    mode = st.session_state.mode
                    gesture_text = "None"
                    
                    # Voice mode processing
                    if st.session_state.voice_active and voice_assistant:
                        voice_status_placeholder.markdown(
                            '<div class="voice-indicator">🎤 Listening...</div>',
                            unsafe_allow_html=True
                        )
                        
                        # Listen for command
                        text = voice_assistant.listen(timeout=3)
                        if text:
                            st.session_state.last_voice_cmd = text
                            add_log(f"🎤 Heard: {text}")
                            
                            # Check custom commands first
                            for phrase, cmd_data in st.session_state.custom_commands.items():
                                if phrase in text:
                                    if cmd_data["type"] == "Open URL":
                                        webbrowser.open(cmd_data["value"])
                                    elif cmd_data["type"] == "Open App":
                                        os.startfile(cmd_data["value"])
                                    elif cmd_data["type"] == "Run Command":
                                        subprocess.run(cmd_data["value"], shell=True)
                                    add_log(f"✅ Custom: {phrase}")
                                    if config["tts_enabled"]:
                                        voice_assistant.speak(f"Executing {phrase}")
                                    break
                            else:
                                # Process standard command
                                category, command = voice_assistant.process_command(text)
                                if command:
                                    result, msg = voice_assistant.execute_command(
                                        category, command, config["confirm_dangerous"]
                                    )
                                    if result == "confirm":
                                        st.session_state.pending_confirm = msg
                                        add_log(f"⚠️ Confirm: {msg}")
                                    elif result:
                                        add_log(f"✅ {msg}")
                                        if config["tts_enabled"]:
                                            voice_assistant.speak(f"Done. {msg}")
                                        if msg == "exit":
                                            st.session_state.running = False
                                        elif msg == "pause":
                                            st.session_state.is_paused = True
                                        elif msg == "resume":
                                            st.session_state.is_paused = False
                                    else:
                                        add_log(f"❌ Failed: {msg}")
                    else:
                        voice_status_placeholder.empty()
                    
                    # Gesture processing
                    if not st.session_state.is_paused:
                        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
                        result = detector.detect(mp_image)
                        
                        if result.hand_landmarks:
                            lms = result.hand_landmarks[0]
                            frame, points = draw_hand_landmarks(frame, lms, w, h)
                            
                            thumb = points[THUMB_TIP]
                            index = points[INDEX_TIP]
                            middle = points[MIDDLE_TIP]
                            pinky = points[PINKY_TIP]
                            
                            fingers = count_fingers(lms, w, h)
                            fingers_up = sum(fingers)
                            
                            # VOICE MODE (Three fingers)
                            if fingers[1] and fingers[2] and fingers[3] and not fingers[4] and not fingers[0]:
                                if voice_mode_timer == 0:
                                    voice_mode_timer = time.time()
                                elif time.time() - voice_mode_timer > 1:
                                    st.session_state.voice_active = not st.session_state.voice_active
                                    st.session_state.mode = "VOICE" if st.session_state.voice_active else "GESTURE"
                                    voice_mode_timer = 0
                                    add_log("🎤 Voice mode toggled")
                                gesture_text = "Voice Toggle"
                            else:
                                voice_mode_timer = 0
                            
                            # PAUSE (Open palm 2 sec)
                            if fingers_up == 5:
                                if pause_timer == 0:
                                    pause_timer = time.time()
                                elif time.time() - pause_timer > 2:
                                    st.session_state.is_paused = not st.session_state.is_paused
                                    pause_timer = 0
                                    add_log("⏸️ Paused" if st.session_state.is_paused else "▶️ Resumed")
                                gesture_text = "Pause Toggle"
                            else:
                                pause_timer = 0
                            
                            # MODE SWITCH (Thumb + Pinky)
                            if fingers[0] and fingers[4] and not fingers[1] and not fingers[2] and not fingers[3]:
                                modes = ["GESTURE", "MEDIA", "SYSTEM"]
                                current_idx = modes.index(st.session_state.mode) if st.session_state.mode in modes else 0
                                st.session_state.mode = modes[(current_idx + 1) % len(modes)]
                                gesture_text = f"Mode: {st.session_state.mode}"
                            
                            # DRAG (Fist)
                            elif fingers_up == 0:
                                mode = "DRAG"
                                gesture_text = "Dragging"
                                if not is_dragging:
                                    pyautogui.mouseDown()
                                    is_dragging = True
                                    add_log("🖱️ Drag started")
                                ix, iy = index
                                sx = int(np.interp(ix, (config["frame_margin"], w-config["frame_margin"]), (0, SCREEN_W)))
                                sy = int(np.interp(iy, (config["frame_margin"], h-config["frame_margin"]), (0, SCREEN_H)))
                                sx, sy = smooth_cursor(sx, sy)
                                pyautogui.moveTo(sx, sy)
                            
                            # RELEASE DRAG
                            elif fingers_up >= 4 and is_dragging:
                                pyautogui.mouseUp()
                                is_dragging = False
                                mode = "GESTURE"
                                gesture_text = "Released"
                                add_log("🖱️ Drag released")
                            
                            # SCROLL (V-gesture)
                            elif fingers[1] and fingers[2] and not fingers[3] and not fingers[4]:
                                mode = "SCROLL"
                                gesture_text = "Scrolling"
                                center_y = (index[1] + middle[1]) // 2
                                if prev_scroll_y is not None:
                                    delta = prev_scroll_y - center_y
                                    if abs(delta) > 5:
                                        pyautogui.scroll(int(delta / config["scroll_sensitivity"] * 10))
                                prev_scroll_y = center_y
                            
                            # CLICKS & MOVEMENT
                            else:
                                prev_scroll_y = None
                                
                                thumb_index_dist = distance(thumb, index)
                                thumb_middle_dist = distance(thumb, middle)
                                index_middle_dist = distance(index, middle)
                                
                                # Left click
                                if thumb_index_dist < config["click_threshold"] and fingers[1]:
                                    gesture_text = "Left Click"
                                    if can_click("left"):
                                        pyautogui.click()
                                        add_log("🖱️ Left click")
                                        cv2.circle(frame, index, 20, (0, 255, 0), -1)
                                
                                # Right click
                                elif thumb_middle_dist < config["click_threshold"] and fingers[2]:
                                    gesture_text = "Right Click"
                                    if can_click("right"):
                                        pyautogui.rightClick()
                                        add_log("🖱️ Right click")
                                        cv2.circle(frame, middle, 20, (255, 0, 0), -1)
                                
                                # Double click
                                elif index_middle_dist < config["click_threshold"] and fingers[1] and fingers[2]:
                                    gesture_text = "Double Click"
                                    if can_click("double"):
                                        pyautogui.doubleClick()
                                        add_log("🖱️ Double click")
                                
                                # Move cursor
                                elif fingers[1] and not fingers[2] and not fingers[3]:
                                    gesture_text = "Moving"
                                    ix, iy = index
                                    sx = int(np.interp(ix, (config["frame_margin"], w-config["frame_margin"]), (0, SCREEN_W)))
                                    sy = int(np.interp(iy, (config["frame_margin"], h-config["frame_margin"]), (0, SCREEN_H)))
                                    sx, sy = smooth_cursor(sx, sy)
                                    pyautogui.moveTo(sx, sy)
                        else:
                            gesture_text = "No hand"
                            prev_scroll_y = None
                    
                    st.session_state.gesture = gesture_text
                    
                    # Draw overlay
                    overlay_color = (106, 90, 205) if st.session_state.voice_active else (0, 180, 0)
                    cv2.rectangle(frame, (10, 10), (250, 100), (0, 0, 0), -1)
                    cv2.rectangle(frame, (10, 10), (250, 100), overlay_color, 2)
                    
                    mode_text = "VOICE" if st.session_state.voice_active else st.session_state.mode
                    cv2.putText(frame, f"Mode: {mode_text}", (20, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.6, overlay_color, 2)
                    cv2.putText(frame, f"Gesture: {gesture_text}", (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
                    cv2.putText(frame, f"FPS: {int(fps)}", (20, 85), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
                    
                    if st.session_state.voice_active:
                        cv2.putText(frame, "🎤 VOICE ACTIVE", (w-180, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (106, 90, 205), 2)
                    
                    # Display
                    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    video_placeholder.image(frame_rgb, channels="RGB", use_container_width=True)
                    
                    time.sleep(0.01)
                
                cap.release()
                detector.close()
                add_log("🔴 System stopped")
                
        except ImportError as e:
            st.error(f"Missing dependency: {e}")
            st.info("Install: pip install opencv-python mediapipe pyautogui numpy SpeechRecognition pyttsx3")
        except Exception as e:
            st.error(f"Error: {e}")
            st.session_state.running = False
    else:
        # Placeholder
        st.markdown("""
        <div style="
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            border-radius: 20px; padding: 80px 50px; text-align: center;
            border: 2px dashed #667eea;
        ">
            <h2 style="color: #667eea;">🤖 AI Virtual OS Assistant</h2>
            <p style="color: #888;">Click <b>▶️ Start</b> to begin touchless control</p>
            <p style="color: #666; font-size: 0.9rem;">
                Control your computer with hand gestures and voice commands<br>
                <small>Make sure camera and microphone are enabled</small>
            </p>
        </div>
        """, unsafe_allow_html=True)

# Footer
st.markdown("---")
st.markdown("""
<div style="text-align: center; color: #888; font-size: 0.9rem;">
    🤖 AI Virtual OS Assistant | Hand Gestures + Voice Control<br>
    <small>Built with Streamlit, MediaPipe, SpeechRecognition & PyAutoGUI</small>
</div>
""", unsafe_allow_html=True)
