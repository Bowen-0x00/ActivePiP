import tkinter as tk
import ctypes
from ctypes import wintypes
import win32gui
import win32con
import win32api
import uiautomation as auto
import keyboard
import sys

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    ctypes.windll.user32.SetProcessDPIAware()

dwmapi = ctypes.windll.dwmapi

class DWM_THUMBNAIL_PROPERTIES(ctypes.Structure):
    _fields_ = [
        ("dwFlags", wintypes.DWORD),
        ("rcDestination", wintypes.RECT),
        ("rcSource", wintypes.RECT),
        ("opacity", wintypes.BYTE),
        ("fVisible", wintypes.BOOL),
        ("fSourceClientAreaOnly", wintypes.BOOL),
    ]

DWM_TNP_RECTDESTINATION = 0x00000001
DWM_TNP_OPACITY = 0x00000004
DWM_TNP_VISIBLE = 0x00000008
DWMWA_CLOAK = 13 

class ProInjectPiP:
    def __init__(self, root, target_hwnd):
        self.root = root
        self.target_hwnd = target_hwnd
        self.thumb_rect = (0, 0, 0, 0) 
        self.is_active = True

        self.placement = win32gui.GetWindowPlacement(self.target_hwnd)
        if self.placement[1] == win32con.SW_SHOWMAXIMIZED:
            win32gui.ShowWindow(self.target_hwnd, win32con.SW_RESTORE)

        self.orig_rect = win32gui.GetWindowRect(self.target_hwnd)
        
        self.orig_exstyle = win32gui.GetWindowLong(self.target_hwnd, win32con.GWL_EXSTYLE)
        
        new_exstyle = self.orig_exstyle | win32con.WS_EX_LAYERED | win32con.WS_EX_TRANSPARENT
        win32gui.SetWindowLong(self.target_hwnd, win32con.GWL_EXSTYLE, new_exstyle)
        
        win32gui.SetLayeredWindowAttributes(self.target_hwnd, 0, 0, win32con.LWA_ALPHA)


        orig_w = self.orig_rect[2] - self.orig_rect[0]
        orig_h = self.orig_rect[3] - self.orig_rect[1]
        pip_w, pip_h = max(int(orig_w * 0.4), 300), max(int(orig_h * 0.4), 200)

        self.window = tk.Toplevel(self.root)
        self.window.geometry(f"{pip_w}x{pip_h}")
        self.window.attributes("-topmost", True)
        self.window.configure(bg="black") 
        self.window.overrideredirect(True)
        
        self.window.update_idletasks()
        self.window.update()

        self.host_hwnd = ctypes.windll.user32.GetParent(self.window.winfo_id())
        self.thumb_handle = ctypes.c_void_p()

        self.window.bind("<Configure>", self.update_thumbnail)
        self.window.bind("<Key>", self.on_key_press)
        
        self.window.bind("<ButtonPress-1>", self.on_mouse_click)
        self.window.bind("<Motion>", self.on_mouse_motion)       # Fix 1: Hover effect
        self.window.bind("<MouseWheel>", self.on_mouse_wheel)    # Fix 3: Scroll wheel
        
        self.window.bind("<ButtonPress-2>", self.start_move)
        self.window.bind("<B2-Motion>", self.do_move)

        self.window.bind("<ButtonPress-3>", self.on_right_down)
        self.window.bind("<B3-Motion>", self.on_right_motion)
        self.window.bind("<ButtonRelease-3>", self.on_right_up)

        self.resize_grip = tk.Label(self.window, text="◢", fg="gray", bg="black", cursor="size_nw_se")
        self.resize_grip.place(relx=1.0, rely=1.0, anchor="se")
        self.resize_grip.bind("<ButtonPress-1>", self.start_resize)
        self.resize_grip.bind("<B1-Motion>", self.do_resize)

        self.register_thumbnail()
        auto.SetGlobalSearchTimeout(1)
        print("PiP Started. Middle click to move, Left/Right/Wheel to interact.")

    def start_move(self, event):
        self.drag_x = event.x
        self.drag_y = event.y

    def do_move(self, event):
        deltax = event.x - self.drag_x
        deltay = event.y - self.drag_y
        x = self.window.winfo_x() + deltax
        y = self.window.winfo_y() + deltay
        self.window.geometry(f"+{x}+{y}")

    def start_resize(self, event):
        self.start_x = event.x_root
        self.start_y = event.y_root
        self.start_w = self.window.winfo_width()
        self.start_h = self.window.winfo_height()

    def do_resize(self, event):
        delta_x = event.x_root - self.start_x
        delta_y = event.y_root - self.start_y
        new_w = max(150, self.start_w + delta_x)
        new_h = max(100, self.start_h + delta_y)
        self.window.geometry(f"{new_w}x{new_h}")
        self.update_thumbnail()

    def register_thumbnail(self):
        hr = dwmapi.DwmRegisterThumbnail(self.host_hwnd, self.target_hwnd, ctypes.byref(self.thumb_handle))
        if hr == 0:
            self.update_thumbnail()

    def update_thumbnail(self, event=None):
        if not self.thumb_handle: return
        pw, ph = self.window.winfo_width(), self.window.winfo_height()
        if pw < 10 or ph < 10: return

        t_rect = win32gui.GetWindowRect(self.target_hwnd)
        tw = t_rect[2] - t_rect[0]
        th = t_rect[3] - t_rect[1]
        if tw <= 0 or th <= 0: return

        target_ratio = tw / th
        pip_ratio = pw / ph

        if pip_ratio > target_ratio:
            new_h = ph
            new_w = int(ph * target_ratio)
            offset_x = (pw - new_w) // 2
            offset_y = 0
        else:
            new_w = pw
            new_h = int(pw / target_ratio)
            offset_x = 0
            offset_y = (ph - new_h) // 2

        self.thumb_rect = (offset_x, offset_y, new_w, new_h)

        props = DWM_THUMBNAIL_PROPERTIES()
        props.dwFlags = DWM_TNP_VISIBLE | DWM_TNP_RECTDESTINATION | DWM_TNP_OPACITY
        props.fVisible = True
        props.opacity = 255 
        props.rcDestination = wintypes.RECT(int(offset_x), int(offset_y), int(offset_x + new_w), int(offset_y + new_h))
        dwmapi.DwmUpdateThumbnailProperties(self.thumb_handle, ctypes.byref(props))

    def on_mouse_click(self, event):
        self.window.focus_force()

        offset_x, offset_y, new_w, new_h = self.thumb_rect
        if event.x < offset_x or event.x > offset_x + new_w or event.y < offset_y or event.y > offset_y + new_h:
            return

        rel_x = (event.x - offset_x) / new_w
        rel_y = (event.y - offset_y) / new_h

        t_rect = win32gui.GetWindowRect(self.target_hwnd)
        tw = t_rect[2] - t_rect[0]
        th = t_rect[3] - t_rect[1]
        
        target_screen_x = t_rect[0] + int(rel_x * tw)
        target_screen_y = t_rect[1] + int(rel_y * th)

        try:
            client_point = win32gui.ScreenToClient(self.target_hwnd, (target_screen_x, target_screen_y))
            lparam = win32api.MAKELONG(client_point[0], client_point[1])
            
            win32api.PostMessage(self.target_hwnd, win32con.WM_LBUTTONDOWN, win32con.MK_LBUTTON, lparam)
            win32api.PostMessage(self.target_hwnd, win32con.WM_LBUTTONUP, 0, lparam)
        except Exception as e:
            print(f"Mouse forward failed: {e}")


    def on_mouse_motion(self, event):
        pos = self.get_target_client_pos(event.x, event.y)
        if pos:
            lparam = win32api.MAKELONG(pos[0], pos[1])
            win32api.PostMessage(self.target_hwnd, win32con.WM_MOUSEMOVE, 0, lparam)

    def on_mouse_wheel(self, event):
        pos = self.get_target_client_pos(event.x, event.y)
        if pos:
            try:
                screen_pos = win32gui.ClientToScreen(self.target_hwnd, pos)
                lparam = win32api.MAKELONG(screen_pos[0], screen_pos[1])
                wparam = (event.delta << 16) & 0xFFFFFFFF
                win32api.PostMessage(self.target_hwnd, win32con.WM_MOUSEWHEEL, wparam, lparam)
            except Exception:
                pass

    def on_right_down(self, event):
        pos = self.get_target_client_pos(event.x, event.y)
        if pos:
            lparam = win32api.MAKELONG(pos[0], pos[1])
            win32api.PostMessage(self.target_hwnd, win32con.WM_RBUTTONDOWN, win32con.MK_RBUTTON, lparam)

    def on_right_motion(self, event):
        pos = self.get_target_client_pos(event.x, event.y)
        if pos:
            lparam = win32api.MAKELONG(pos[0], pos[1])
            win32api.PostMessage(self.target_hwnd, win32con.WM_MOUSEMOVE, win32con.MK_RBUTTON, lparam)

    def on_right_up(self, event):
        pos = self.get_target_client_pos(event.x, event.y)
        if pos:
            lparam = win32api.MAKELONG(pos[0], pos[1])
            win32api.PostMessage(self.target_hwnd, win32con.WM_RBUTTONUP, 0, lparam)

    def get_target_client_pos(self, event_x, event_y):
        offset_x, offset_y, new_w, new_h = self.thumb_rect
        if event_x < offset_x or event_x > offset_x + new_w or event_y < offset_y or event_y > offset_y + new_h:
            return None

        rel_x = (event_x - offset_x) / new_w
        rel_y = (event_y - offset_y) / new_h

        t_rect = win32gui.GetWindowRect(self.target_hwnd)
        tw = t_rect[2] - t_rect[0]
        th = t_rect[3] - t_rect[1]
        target_screen_x = t_rect[0] + int(rel_x * tw)
        target_screen_y = t_rect[1] + int(rel_y * th)

        try:
            client_point = win32gui.ScreenToClient(self.target_hwnd, (target_screen_x, target_screen_y))
            return client_point
        except Exception:
            return None

    def on_key_press(self, event):
        if not self.window.focus_get():
            self.window.focus_force()
            
        if event.char and len(event.char) == 1 and ord(event.char) >= 32:
            win32api.PostMessage(self.target_hwnd, win32con.WM_CHAR, ord(event.char), 0)
        else:
            vk_code = event.keycode
            win32api.PostMessage(self.target_hwnd, win32con.WM_KEYDOWN, vk_code, 0)
            win32api.PostMessage(self.target_hwnd, win32con.WM_KEYUP, vk_code, 0)


    def close(self):
        self.is_active = False
        if self.thumb_handle:
            dwmapi.DwmUnregisterThumbnail(self.thumb_handle)
        
        win32gui.SetWindowLong(self.target_hwnd, win32con.GWL_EXSTYLE, self.orig_exstyle)
        
        win32gui.SetLayeredWindowAttributes(self.target_hwnd, 0, 255, win32con.LWA_ALPHA)
        
        if self.placement[1] == win32con.SW_SHOWMAXIMIZED:
            win32gui.ShowWindow(self.target_hwnd, win32con.SW_MAXIMIZE)
            
        self.window.destroy()
        print("PiP Closed. Original window restored.")


class PiPManager:
    def __init__(self):
        self.root = tk.Tk()
        self.root.withdraw()
        self.pip_app = None
        
        keyboard.add_hotkey('ctrl+shift+p', self.trigger_toggle)
        print("Service running. Press [Ctrl + Shift + P] to toggle PiP.")

    def trigger_toggle(self):
        self.root.after(0, self.toggle_pip)

    def toggle_pip(self):
        if self.pip_app and self.pip_app.is_active:
            self.pip_app.close()
            self.pip_app = None
        else:
            hwnd = win32gui.GetForegroundWindow()
            title = win32gui.GetWindowText(hwnd)
            
            if hwnd and hwnd != self.root.winfo_id() and title:
                print(f"Captured: [{title}]")
                self.pip_app = ProInjectPiP(self.root, hwnd)

    def run(self):
        try:
            self.root.mainloop()
        except KeyboardInterrupt:
            self.cleanup()

    def cleanup(self):
        if self.pip_app and self.pip_app.is_active:
            self.pip_app.close()
        sys.exit(0)

if __name__ == "__main__":
    manager = PiPManager()
    manager.run()
