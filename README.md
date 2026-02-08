# 🖐️ AI Hand Gesture Controlled Virtual Mouse System

A real-time AI-powered hand gesture control system that lets you control your mouse cursor, click, scroll, adjust volume, take screenshots, and draw using just your hand gestures captured via webcam.

![Python](https://img.shields.io/badge/Python-3.8+-blue)
![OpenCV](https://img.shields.io/badge/OpenCV-4.8+-green)
![MediaPipe](https://img.shields.io/badge/MediaPipe-0.10+-orange)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

## 🎯 Features Included

| Feature | Status | Description |
|---------|--------|-------------|
| ☝️ **Cursor Movement** | ✅ | Index finger controls cursor position |
| 👆 **Left Click** | ✅ | Thumb + Index finger pinch |
| 👆 **Right Click** | ✅ | Thumb + Middle finger pinch |
| 👆 **Double Click** | ✅ | Index + Middle fingers together |
| ✊ **Drag & Drop** | ✅ | Fist to drag, open palm to release |
| ✌️ **Scroll Mode** | ✅ | Two fingers (V sign) up/down |
| 📸 **Screenshot** | ✅ | Three fingers up |
| ⏸️ **Pause/Resume** | ✅ | Open palm for 2 seconds |
| 🎚️ **Smoothing** | ✅ | Anti-jitter + interpolation |
| 📊 **UI Overlay** | ✅ | FPS, Mode, Gesture, Status display |
| 🔊 **Volume Control** | ✅ | Thumb + Pinky distance |
| ✏️ **Virtual Drawing** | ✅ | Ring finger only to draw |
| 🗑️ **Clear Canvas** | ✅ | Open palm (5 fingers) |

---

## 📁 Project Structure

```
HandMouse/
├── main.py              # 🚀 Main application entry point
├── hand_tracker.py      # 🖐️ MediaPipe hand detection & tracking
├── gesture_controller.py # 🎮 Gesture recognition logic
├── mouse_controller.py  # 🖱️ PyAutoGUI mouse control
├── volume_controller.py # 🔊 Windows volume control (pycaw)
├── utils.py             # 🛠️ Utility functions & helpers
├── requirements.txt     # 📦 Python dependencies
└── README.md            # 📖 This file
```

---

## 🚀 Quick Start

### Prerequisites
- ✅ Python 3.8 or higher
- ✅ Webcam
- ✅ Windows OS (for volume control via pycaw)

### Installation

```bash
# 1. Navigate to project directory
cd d:\Project\HandMouse

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the application
python main.py
```

---

## 🎮 Gesture Guide

### Hand Landmarks Used
```
Thumb Tip  → ID 4
Index Tip  → ID 8
Middle Tip → ID 12
Ring Tip   → ID 16
Pinky Tip  → ID 20
```

### Gesture Detection Table

| Gesture | Fingers Status | Action |
|---------|----------------|--------|
| ☝️ Index only up | `[_, ↑, _, _, _]` | Move cursor |
| 👌 Index + Thumb pinch | Distance < 35px | Left click |
| 🤏 Middle + Thumb pinch | Distance < 35px | Right click |
| ✌️ Index + Middle together | Distance < 35px | Double click |
| ✊ Fist (all down) | `[_, _, _, _, _]` | Start drag |
| 🖐️ Open palm (all up) | `[↑, ↑, ↑, ↑, ↑]` | Release drag / Clear |
| ✌️ Two fingers (V) | `[_, ↑, ↑, _, _]` | Scroll mode |
| 🤙 Thumb + Pinky | `[↑, _, _, _, ↑]` | Volume mode |
| 🤟 Three fingers | `[_, ↑, ↑, ↑, _]` | Screenshot |
| 💍 Ring only | `[_, _, _, ↑, _]` | Drawing mode |

---

## ⌨️ Keyboard Controls

| Key | Action |
|-----|--------|
| `Q` | Quit application |
| `+` / `=` | Increase cursor smoothing |
| `-` | Decrease cursor smoothing |
| `S` | Take manual screenshot |
| `C` | Clear drawing canvas |
| `R` | Reset all filters |

---

## ⚙️ Configuration

### Camera Settings (in `main.py`)
```python
CAMERA_ID = 0          # Camera index (try 0, 1, 2)
FRAME_WIDTH = 640      # Camera resolution width
FRAME_HEIGHT = 480     # Camera resolution height
```

### Mouse Smoothing (in `main.py`)
```python
smoothing_factor=0.4,      # Lower = smoother cursor (0.1-0.9)
boundary_reduction=0.15,   # Edge margin to avoid jitter (0.05-0.3)
```

### Gesture Sensitivity (in `gesture_controller.py`)
```python
click_threshold=35.0,      # Distance threshold for clicks (pixels)
scroll_sensitivity=1.0,    # Scroll speed multiplier
```

---

## 🧠 Technical Details

### Technology Stack
- **OpenCV** - Video capture & image processing
- **MediaPipe** - Hand landmark detection (21 points)
- **PyAutoGUI** - Mouse & keyboard control
- **NumPy** - Mathematical operations
- **pycaw** - Windows audio control

### Performance Optimizations
- ✅ **Threaded video capture** for improved FPS
- ✅ **Exponential smoothing** for cursor movement
- ✅ **Moving average filter** for stability
- ✅ **Jitter damping** to prevent shaky cursor
- ✅ **Click debouncing** to prevent repeated triggers
- ✅ **Boundary reduction** to avoid edge shakiness

### Distance Formula (Gesture Detection)
```python
distance = sqrt((x2 - x1)² + (y2 - y1)²)

if distance < 35:  # threshold
    trigger_click()
```

### Coordinate Mapping
```python
Screen_X = interp(Hand_X, [left_bound, right_bound], [0, screen_width])
Screen_Y = interp(Hand_Y, [top_bound, bottom_bound], [0, screen_height])
```

---

## 📊 Performance Tips

| Tip | Description |
|-----|-------------|
| 💡 **Good Lighting** | Ensure even, bright lighting on your hand |
| 🎨 **Plain Background** | Solid colors help detection accuracy |
| 📏 **Optimal Distance** | Keep hand 1-2 feet from camera |
| 🐌 **Smooth Movements** | Move hand slowly for precise control |
| 🖐️ **Clear Gestures** | Make distinct finger positions |

---

## 🐛 Troubleshooting

| Issue | Solution |
|-------|----------|
| Camera not detected | Try different `CAMERA_ID` (0, 1, 2) |
| Laggy cursor | Increase `smoothing_factor` or reduce resolution |
| False clicks | Increase `click_threshold` value |
| Volume not working | Run: `pip install pycaw comtypes` |
| MediaPipe error | Run: `pip install mediapipe --upgrade` |
| Hand not detected | Improve lighting, use plain background |

---

## 📦 Dependencies

```txt
opencv-python>=4.8.0
mediapipe>=0.10.0
pyautogui>=0.9.54
numpy>=1.24.0
pycaw>=20230407
comtypes>=1.2.0
screeninfo>=0.8.1
```

---

## 🔮 Future Enhancements

- [ ] Multi-monitor support
- [ ] Custom gesture mapping
- [ ] AI-based gesture classification (TensorFlow)
- [ ] Cross-platform volume control
- [ ] GUI settings panel
- [ ] Gesture training mode
- [ ] Presentation mode (slide navigation)
- [ ] Air typing keyboard

---

## 👨‍💻 Author

**Saison** - AI Hand Gesture Mouse Control System

---

## 📄 License

This project is licensed under the MIT License - feel free to use and modify!

---

## 🙏 Acknowledgments

- [MediaPipe](https://mediapipe.dev/) - Hand tracking solution
- [OpenCV](https://opencv.org/) - Computer vision library
- [PyAutoGUI](https://pyautogui.readthedocs.io/) - GUI automation

---

Made with ❤️ using Python, OpenCV, and MediaPipe
