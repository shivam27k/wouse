from __future__ import annotations

import argparse
import logging
import queue
import tkinter as tk
import webbrowser
from tkinter import messagebox, ttk

from PIL import Image, ImageDraw
import pystray

from wifi_mouse_server.config import ServerConfig
from wifi_mouse_server.logging_config import configure_logging
from wifi_mouse_server.server import ServerRunner
from wifi_mouse_server.startup_manager import StartupManager

logger = logging.getLogger(__name__)


class QueueLogHandler(logging.Handler):
    def __init__(self, log_queue: queue.Queue[str]) -> None:
        super().__init__()
        self._log_queue = log_queue

    def emit(self, record: logging.LogRecord) -> None:
        self._log_queue.put(self.format(record))


class WifiMouseDesktopApp:
    def __init__(self, root: tk.Tk, start_minimized: bool = False) -> None:
        self.root = root
        self.root.title("WiFi Mouse Server")
        self.root.geometry("520x360")
        self.root.minsize(460, 320)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.log_queue: queue.Queue[str] = queue.Queue()
        self.runner = ServerRunner(ServerConfig.from_env())
        self.startup_manager = StartupManager()

        self.url_var = tk.StringVar(value=self.runner.url)
        self.status_var = tk.StringVar(value="Starting server...")
        self.startup_var = tk.BooleanVar(value=self.startup_manager.is_enabled())
        self.tray_icon: pystray.Icon | None = None
        self.is_exiting = False

        self._configure_styles()
        self._build_ui()
        self._configure_app_logging()
        self._start_tray_icon()
        self.start_server()
        self._drain_logs()

        if start_minimized:
            self.hide_to_tray()

    def _configure_styles(self) -> None:
        self.root.configure(bg="#f6f8fb")
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background="#f6f8fb")
        style.configure("TLabel", background="#f6f8fb", foreground="#17202a")
        style.configure("Title.TLabel", font=("Segoe UI", 18, "bold"))
        style.configure("Url.TLabel", font=("Segoe UI", 14, "bold"), foreground="#0f5e9c")
        style.configure("Status.TLabel", foreground="#32612d")
        style.configure("TButton", padding=(12, 7))

    def _build_ui(self) -> None:
        container = ttk.Frame(self.root, padding=22)
        container.pack(fill=tk.BOTH, expand=True)

        ttk.Label(container, text="WiFi Mouse Server", style="Title.TLabel").pack(anchor=tk.W)
        ttk.Label(
            container,
            text="Open this URL on your phone while both devices are on the same WiFi. Closing this window keeps the server running in the system tray.",
            wraplength=460,
        ).pack(anchor=tk.W, pady=(8, 16))

        ttk.Label(container, textvariable=self.url_var, style="Url.TLabel").pack(anchor=tk.W)
        ttk.Label(container, textvariable=self.status_var, style="Status.TLabel").pack(anchor=tk.W, pady=(8, 18))

        buttons = ttk.Frame(container)
        buttons.pack(anchor=tk.W, pady=(0, 18))

        ttk.Button(buttons, text="Copy URL", command=self.copy_url).pack(side=tk.LEFT, padx=(0, 8))
        ttk.Button(buttons, text="Open on laptop", command=self.open_local_url).pack(side=tk.LEFT, padx=(0, 8))
        ttk.Button(buttons, text="Restart server", command=self.restart_server).pack(side=tk.LEFT)

        self.startup_check = ttk.Checkbutton(
            container,
            text="Start WiFi Mouse Server when I sign in to Windows",
            variable=self.startup_var,
            command=self.toggle_startup,
        )
        self.startup_check.pack(anchor=tk.W, pady=(0, 18))
        if not self.startup_manager.is_supported:
            self.startup_check.configure(state=tk.DISABLED)

        ttk.Label(container, text="Log").pack(anchor=tk.W)
        self.log_text = tk.Text(
            container,
            height=8,
            wrap=tk.WORD,
            borderwidth=1,
            relief=tk.SOLID,
            bg="#ffffff",
            fg="#17202a",
            font=("Consolas", 9),
        )
        self.log_text.pack(fill=tk.BOTH, expand=True, pady=(6, 0))
        self.log_text.configure(state=tk.DISABLED)

    def _configure_app_logging(self) -> None:
        handler = QueueLogHandler(self.log_queue)
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s", "%H:%M:%S"))
        logging.getLogger().addHandler(handler)

    def start_server(self) -> None:
        try:
            self.runner.start()
            self.status_var.set("Server running")
            self.url_var.set(self.runner.url)
        except Exception as exc:
            logger.exception("Failed to start server")
            self.status_var.set("Server failed to start")
            messagebox.showerror(
                "WiFi Mouse Server",
                f"Could not start the server.\n\n{exc}\n\nTry a different WIFI_MOUSE_PORT or close the app using this port.",
            )

    def restart_server(self) -> None:
        self.status_var.set("Restarting server...")
        self.runner.stop()
        self.start_server()

    def copy_url(self) -> None:
        self.root.clipboard_clear()
        self.root.clipboard_append(self.runner.url)
        self.status_var.set("URL copied")

    def open_local_url(self) -> None:
        webbrowser.open(self.runner.local_url)

    def _start_tray_icon(self) -> None:
        image = self._create_tray_image()
        self.tray_icon = pystray.Icon(
            "WifiMouseServer",
            image,
            "WiFi Mouse Server",
            menu=pystray.Menu(
                pystray.MenuItem("Show", self._tray_show, default=True),
                pystray.MenuItem("Copy phone URL", self._tray_copy_url),
                pystray.MenuItem("Open on laptop", self._tray_open_local_url),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem("Stop server and exit", self._tray_exit),
            ),
        )
        self.tray_icon.run_detached()

    def _create_tray_image(self) -> Image.Image:
        image = Image.new("RGBA", (64, 64), (16, 24, 32, 255))
        draw = ImageDraw.Draw(image)
        draw.rounded_rectangle((10, 8, 54, 56), radius=12, fill=(45, 156, 219, 255))
        draw.ellipse((25, 16, 39, 30), fill=(244, 247, 251, 255))
        draw.line((32, 30, 32, 47), fill=(244, 247, 251, 255), width=5)
        return image

    def hide_to_tray(self) -> None:
        self.root.withdraw()

    def show_window(self) -> None:
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def _run_on_ui_thread(self, callback) -> None:
        self.root.after(0, callback)

    def _tray_show(self, _: pystray.Icon, __: pystray.MenuItem) -> None:
        self._run_on_ui_thread(self.show_window)

    def _tray_copy_url(self, _: pystray.Icon, __: pystray.MenuItem) -> None:
        self._run_on_ui_thread(self.copy_url)

    def _tray_open_local_url(self, _: pystray.Icon, __: pystray.MenuItem) -> None:
        self._run_on_ui_thread(self.open_local_url)

    def _tray_exit(self, _: pystray.Icon, __: pystray.MenuItem) -> None:
        self._run_on_ui_thread(self.exit_app)

    def toggle_startup(self) -> None:
        try:
            if self.startup_var.get():
                self.startup_manager.enable()
                self.status_var.set("Startup enabled")
            else:
                self.startup_manager.disable()
                self.status_var.set("Startup disabled")
        except Exception as exc:
            logger.exception("Failed to update Windows startup setting")
            self.startup_var.set(self.startup_manager.is_enabled())
            messagebox.showerror("WiFi Mouse Server", f"Could not update startup setting.\n\n{exc}")

    def _drain_logs(self) -> None:
        while True:
            try:
                line = self.log_queue.get_nowait()
            except queue.Empty:
                break
            self.log_text.configure(state=tk.NORMAL)
            self.log_text.insert(tk.END, line + "\n")
            self.log_text.see(tk.END)
            self.log_text.configure(state=tk.DISABLED)

        self.root.after(200, self._drain_logs)

    def on_close(self) -> None:
        if not self.is_exiting:
            self.hide_to_tray()
            return

        self.exit_app()

    def exit_app(self) -> None:
        self.is_exiting = True
        self.runner.stop()
        if self.tray_icon is not None:
            self.tray_icon.stop()
        self.root.destroy()


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="WiFi Mouse Server desktop app")
    parser.add_argument("--minimized", action="store_true", help="Start hidden in the system tray")
    args = parser.parse_args(argv)

    config = ServerConfig.from_env()
    configure_logging(debug=config.debug)
    root = tk.Tk()
    WifiMouseDesktopApp(root, start_minimized=args.minimized)
    root.mainloop()


if __name__ == "__main__":
    main()
