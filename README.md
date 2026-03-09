# 👻 ActivePiP (Windows Interactive PiP)

[English](./README.md) | [中文文档](./README_ZH.md)

ActivePiP is a powerful Picture-in-Picture (PiP) tool for Windows. Unlike traditional PiP tools that only let you *watch* a window, ActivePiP allows you to **fully interact** with it using your mouse and keyboard, even while the original window is completely hidden from your desktop!

Whether you want to monitor a background task, keep a chat window open, or play a casual game in a tiny corner of your screen, ActivePiP makes it seamless and distraction-free.

---

## ✨ Key Features

- **🖱️ Full Interaction:** Forward mouse clicks, movements, and scrolling directly to the target window.
- **⌨️ Keyboard Support:** Type and send keystrokes to the PiP window seamlessly.
- **🥷 Stealth Mode:** The original target window is made completely transparent (hidden) and un-clickable on your main desktop, preventing accidental interference.
- **📌 Always on Top:** The PiP window stays above other applications.
- **⚙️ Hardware Accelerated:** Uses Windows DWM (Desktop Window Manager) for zero-lag, real-time thumbnail rendering.

---

## 🚀 Getting Started

### Prerequisites
Ensure you have Python 3.8+ installed on your Windows machine. You will need the following dependencies:

```bash
pip install pywin32 uiautomation keyboard
```

### Running the App
1. Clone the repository and navigate to the folder.
2. Run the script:
   ```bash
   python ActivePiP.py
   ```
3. Bring the window you want to capture to the foreground.
4. Press `Ctrl + Shift + P` to toggle the PiP window.

---

## 🎮 Controls & Hotkeys

Here is a quick overview of how to control your PiP window:

| **Action** | **Input / Trigger** | **Description** |
| :--- | :--- | :--- |
| **Toggle PiP** | `Ctrl + Shift + P` | Captures the current active window and turns it into a PiP. Press again to restore. |
| **Move PiP** | `Middle Mouse Button` | Click and drag the middle mouse button to move the PiP window around. |
| **Resize PiP** | `Bottom-Right Grip` | Drag the ◢ icon in the bottom right corner to resize. |
| **Interact** | `Left/Right Click, Scroll` | Interacts directly with the app inside the PiP window. |
| **Type** | `Keyboard` | Click the PiP window to focus, then type normally. |

---

## 🛠️ How It Works (Technical Insight)
ActivePiP leverages the `ctypes.windll.dwmapi` to register a live DWM thumbnail of the target window. To achieve the "stealth" effect, it modifies the target window's Extended Style (`GWL_EXSTYLE`) to include `WS_EX_LAYERED` and `WS_EX_TRANSPARENT`, setting its opacity to 0. Inputs are then mathematically mapped from the PiP window's relative coordinates to the target window's client area and forwarded using `win32api.PostMessage`.
