"""
Volume Controller Module - Windows volume control using pycaw
"""

import numpy as np
from typing import Tuple
from ctypes import cast, POINTER


class VolumeController:
    """System volume controller for Windows using pycaw"""
    
    def __init__(self):
        self.volume = None
        self.current_volume = 50
        self.is_muted = False
        self._initialized = False
        self._init_pycaw()
    
    def _init_pycaw(self):
        try:
            from comtypes import CLSCTX_ALL
            from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
            
            devices = AudioUtilities.GetSpeakers()
            interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
            self.volume = cast(interface, POINTER(IAudioEndpointVolume))
            self.current_volume = self._get_current_volume_percent()
            self._initialized = True
            print("[Volume] pycaw initialized successfully")
        except Exception as e:
            print(f"[Volume] pycaw not available, using keyboard fallback: {e}")
            self._initialized = False
    
    def _get_current_volume_percent(self) -> int:
        if not self._initialized or not self.volume:
            return self.current_volume
        try:
            return int(self.volume.GetMasterVolumeLevelScalar() * 100)
        except:
            return self.current_volume
    
    def set_volume(self, percent: int) -> int:
        percent = int(np.clip(percent, 0, 100))
        if self._initialized and self.volume:
            try:
                self.volume.SetMasterVolumeLevelScalar(percent / 100.0, None)
                self.current_volume = percent
            except Exception as e:
                print(f"[Volume] Error: {e}")
        else:
            self._set_volume_keyboard(percent)
        return self.current_volume
    
    def _set_volume_keyboard(self, target: int):
        try:
            import pyautogui
            diff = target - self.current_volume
            steps = abs(diff) // 2
            key = 'volumeup' if diff > 0 else 'volumedown'
            for _ in range(steps):
                pyautogui.press(key, _pause=False)
            self.current_volume = target
        except:
            pass
    
    def get_volume(self) -> int:
        if self._initialized:
            self.current_volume = self._get_current_volume_percent()
        return self.current_volume
    
    def set_volume_from_distance(self, distance: float, min_d: float = 30, max_d: float = 200) -> int:
        vol = int(np.clip(np.interp(distance, [min_d, max_d], [0, 100]), 0, 100))
        return self.set_volume(vol)
    
    def is_available(self) -> bool:
        return self._initialized


class VolumeVisualizer:
    """Volume bar visualization"""
    
    def __init__(self, position=(50, 400), bar_width=200, bar_height=30):
        self.position = position
        self.bar_width = bar_width
        self.bar_height = bar_height
    
    def draw(self, frame, volume_percent: int):
        import cv2
        x, y = self.position
        
        cv2.rectangle(frame, (x, y), (x + self.bar_width, y + self.bar_height), (50, 50, 50), -1)
        
        fill = int((volume_percent / 100) * self.bar_width)
        if fill > 0:
            cv2.rectangle(frame, (x, y), (x + fill, y + self.bar_height), (255, 0, 255), -1)
        
        cv2.rectangle(frame, (x, y), (x + self.bar_width, y + self.bar_height), (100, 100, 100), 2)
        cv2.putText(frame, f"{volume_percent}%", (x + self.bar_width + 10, y + 22), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        cv2.putText(frame, "VOL", (x - 45, y + 22), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 255), 1)
        return frame
