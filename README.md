# Wouse

Turn your phone into a wireless trackpad for your laptop over the same WiFi network.

Wouse runs on your computer and serves a fullscreen trackpad interface in your phone browser. Move your finger on the phone to move the laptop mouse, tap to click, and use two fingers for right click.

The project includes:

- A Windows desktop app that can be packaged as an `.exe`
- System tray support so the server keeps running after the window is closed
- Optional startup on Windows sign-in
- A Python server entry point for Linux and other desktop platforms

## Features

- Fullscreen phone trackpad
- Fullscreen button for supported phone browsers
- One-finger movement controls the laptop mouse
- Faster pointer movement tuned for phone use
- Two-finger scrolling
- Single tap sends a left click
- Double tap sends a double click
- Two-finger tap sends a right click
- Dedicated left and right mouse buttons
- Hold the left button while moving to drag or select
- Shows the laptop LAN URL clearly
- Runs on the local network
- No account, pairing, or authentication required
- Windows system tray support
- Optional auto-start when signing in to Windows
- Linux-compatible Python server path

## How It Works

1. Start Wouse on your laptop.
2. The app shows a local network URL, for example:

   ```text
   http://192.168.1.25:8765
   ```

3. Open that URL on your phone while connected to the same WiFi.
4. Use the phone screen as your laptop trackpad.

## Windows App

The Windows version can be built into a standalone `.exe` using PyInstaller.

### Build The EXE

Run these commands from the project folder:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-build.txt
pyinstaller WifiMouseServer.spec
```

After the build finishes, the app will be available at:

```text
dist\Wouse.exe
```

Open `dist\Wouse.exe` to start the server.

### Keep It Running In The Background

Closing the app window does not stop the server. It hides the app to the Windows system tray.

Use the tray icon menu to:

- Show the app window
- Copy the phone URL
- Open the local page on the laptop
- Stop the server and exit

To fully close the app, use:

```text
Stop server and exit
```

from the system tray menu.

### Start Automatically With Windows

Open the app and enable:

```text
Start Wouse when I sign in to Windows
```

When enabled, the app creates a per-user startup launcher in the Windows Startup folder. On your next sign-in, Wouse starts hidden in the system tray.

Turn the checkbox off to remove the startup launcher.

## Linux / Python Usage

Linux users can run the Python server directly.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python run.py
```

Then open the printed LAN URL on your phone.

### Linux Notes

- The Python server needs access to a desktop session.
- Mouse control depends on PyAutoGUI.
- X11/Xorg is more likely to work reliably.
- Wayland may block or limit mouse automation depending on your desktop environment.

## Configuration

You can configure the host, port, and debug logging with environment variables.

### Windows PowerShell

```powershell
$env:WIFI_MOUSE_PORT = "8765"
$env:WIFI_MOUSE_DEBUG = "false"
python run.py
```

### Linux / macOS Shell

```bash
export WIFI_MOUSE_PORT=8765
export WIFI_MOUSE_DEBUG=false
python run.py
```

Available variables:

| Variable | Default | Description |
| --- | --- | --- |
| `WIFI_MOUSE_HOST` | `0.0.0.0` | Address the server binds to |
| `WIFI_MOUSE_PORT` | `8765` | Port used by the server |
| `WIFI_MOUSE_DEBUG` | `false` | Enables debug logging when set to `true` |

## Project Structure

```text
.
|-- run.py
|-- windows_app.py
|-- requirements.txt
|-- requirements-build.txt
|-- WifiMouseServer.spec
`-- wifi_mouse_server/
    |-- config.py
    |-- desktop_app.py
    |-- logging_config.py
    |-- mouse_service.py
    |-- routes.py
    |-- server.py
    |-- startup_manager.py
    |-- static/
    |   |-- styles.css
    |   `-- trackpad.js
    `-- templates/
        `-- index.html
```

## Sharing The App

For GitHub, commit the source code and upload built binaries through GitHub Releases.

Recommended release asset:

```text
Wouse.exe
```

Do not commit build folders such as:

```text
dist/
build/
.venv/
```

For a more polished public release, create an installer such as:

```text
WouseSetup.exe
```

using a Windows installer tool like Inno Setup, then upload the installer to GitHub Releases.

## Security Notes

This app is designed for trusted local networks.

There is no authentication. Anyone on the same WiFi who can open the server URL may be able to control the mouse.

Use it only on networks you trust. If you plan to share this publicly, consider adding a pairing code or PIN before wider distribution.

## Troubleshooting

### Phone Cannot Open The URL

- Make sure the phone and laptop are on the same WiFi network.
- Allow the app through Windows Firewall when prompted.
- Try opening the laptop URL first:

  ```text
  http://127.0.0.1:8765
  ```

- Check that no other app is already using port `8765`.

### Mouse Does Not Move

- Make sure the server is still running.
- On Linux, try using an X11 session instead of Wayland.
- PyAutoGUI has a failsafe: moving the pointer to the top-left corner of the laptop screen can interrupt mouse actions.

### Windows Shows A SmartScreen Warning

The generated `.exe` is unsigned. Windows may warn before running it.

For personal use, you can choose to run it anyway. For public distribution, code signing is recommended.

## License

Add your chosen license here before publishing the project publicly.
