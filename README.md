# Titan Voice Assistant 🎤

A powerful, feature-rich voice assistant for Windows with a beautiful modern GUI.

![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)
![Platform](https://img.shields.io/badge/Platform-Windows-lightgrey.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)

## ✨ Features

### 🎯 270+ Voice Commands

- **Apps & Websites** - Open 100+ websites and 80+ applications
- **System Info** - CPU usage, RAM, disk space, IP address
- **Window Management** - Minimize all, snap left/right, fullscreen
- **Clipboard** - Copy, paste, read clipboard, clear
- **Calculations** - "What is 25 times 4?"
- **Text Operations** - Type, undo, redo, select all, save
- **Media Controls** - Play, pause, next, previous
- **Power Management** - Shutdown, restart, sleep (with admin auth)
- **Volume & Brightness** - Custom levels like "set volume to 50%"
- **WiFi & Bluetooth** - Toggle on/off

### 🎨 Modern GUI

- Beautiful dark theme with accent colors
- Animated microphone button with visual feedback
- System tray integration
- Compact mode support

### ⚡ Optimized Performance

- Fast speech recognition with optimized settings
- Smart wake word detection with fuzzy matching
- Efficient command processing

## 📋 Requirements

- Windows 10/11
- Python 3.9+
- Working microphone

## 🚀 Installation

1. **Clone the repository**

   ```bash
   git clone https://github.com/yourusername/titan-voice-assistant.git
   cd titan-voice-assistant
   ```

2. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

3. **Run the assistant**

   ```bash
   # GUI Version (recommended)
   python app.py

   # Console Version
   python main.py
   ```

## 🎤 Usage

1. Launch the app
2. Say **"Hey Titan"** to activate
3. Give your command (e.g., "Open YouTube", "What's my CPU usage?")

### Example Commands

| Category       | Examples                                                     |
| -------------- | ------------------------------------------------------------ |
| **Apps**       | "Open Chrome", "Open VS Code", "Open Steam"                  |
| **Websites**   | "Open YouTube", "Open GitHub", "Open ChatGPT"                |
| **System**     | "CPU usage", "RAM usage", "Disk space", "What's my IP"       |
| **Windows**    | "Minimize all", "Snap left", "Switch window", "Close window" |
| **Volume**     | "Volume up", "Volume max", "Set volume to 50%"               |
| **Brightness** | "Brightness down", "Brightness max", "Set brightness to 80%" |
| **Clipboard**  | "Copy that", "Paste", "What did I copy"                      |
| **Math**       | "What is 25 plus 17", "Calculate 100 divided by 4"           |
| **Hotkeys**    | "New tab", "Close tab", "Refresh", "Zoom in"                 |

## 📁 Project Structure

```
titan-voice-assistant/
├── app.py              # GUI application (CustomTkinter)
├── main.py             # Console application
├── nlu_pipeline.py     # Natural Language Understanding
├── requirements.txt    # Dependencies
└── assets/             # Icons and images
```

## ⚙️ Configuration

Edit the following in `app.py` or `main.py`:

```python
MIC_DEVICE_INDEX = 1        # Your microphone index
WAKE_WORD = "titan"         # Wake word to activate
CONVERSATION_TIMEOUT = 300  # Seconds before going back to sleep
```

## 🛠️ Dependencies

- `SpeechRecognition` - Speech-to-text
- `pyttsx3` - Text-to-speech
- `pyaudio` - Audio input
- `customtkinter` - Modern GUI
- `pycaw` - Volume control
- `screen-brightness-control` - Brightness control
- `psutil` - System information
- `Pillow` - Image processing
- `pystray` - System tray

## 🤝 Contributing

Contributions are welcome! Feel free to:

- Report bugs
- Suggest new features
- Submit pull requests

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- Google Speech Recognition API
- CustomTkinter for the beautiful UI components
