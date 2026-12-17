import subprocess
import os
import shutil
import tempfile
import json
import objc
from AppKit import NSPasteboard, NSData, NSEvent, NSKeyDownMask
import AppKit
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import QFileDialog
from PyQt6.QtCore import QDateTime, QProcess

class Plugin:
    def __init__(self, ktools):
        self.ktools = ktools
        self.name = "kshot"
        self.config_path = os.path.join(os.path.dirname(__file__), "kshot.json")
        self.config = {}
        self.capture_process = None
        self.tmp_path = None

        self._load_config()
        self.worker = None

        self.action = QAction("take screenshot (⌥⌘`)", self.ktools.manager)
        self.action.triggered.connect(self.take_screenshot)

    def get_actions(self):
        return [self.action]

    def update_theme(self):
        pass
    
    def unload(self):
        if hasattr(self, 'capture_process') and self.capture_process:
            self.capture_process.kill()
            self.capture_process.deleteLater()
            self.capture_process = None

        try:
            self.action.triggered.disconnect()
        except Exception: 
            pass

    def _load_config(self):
        default_path = os.path.join(os.path.expanduser("~"), "Pictures", "kshots")
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    self.config = json.load(f)
            except Exception:
                self.config = {"save_path": default_path, "enabled": True}
        else:
            self.config = {"save_path": default_path, "enabled": True}
            self._save_config()

        if self.config.get("enabled", True) and not os.path.exists(self.config.get("save_path", default_path)):
            os.makedirs(self.config["save_path"], exist_ok=True)

    def _save_config(self):
        try:
            with open(self.config_path, "w", encoding="utf-8") as f:
                json.dump(self.config, f, indent=4)
        except Exception as e:
            print(f"kshot: failed to save config {e}")

    def take_screenshot(self):
        if hasattr(self, 'capture_process') and self.capture_process and self.capture_process.state() == QProcess.ProcessState.Running:
            return

        if hasattr(self, 'capture_process') and self.capture_process:
            self.capture_process.deleteLater()
            self.capture_process = None

        self.tmp_path = os.path.join(tempfile.gettempdir(), f"kshot_{QDateTime.currentDateTime().toMSecsSinceEpoch()}.png")
        
        self.capture_process = QProcess()
        self.capture_process.finished.connect(self._on_capture_finished)
        self.capture_process.errorOccurred.connect(self._on_capture_error)

        self.capture_process.start("screencapture", ["-i", self.tmp_path])

    def _on_capture_error(self, err):
        self.ktools.notify(f"error: {err}")
        if self.capture_process and self.capture_process.state() == QProcess.ProcessState.NotRunning:
            self.capture_process.deleteLater()
            self.capture_process = None

    def _on_capture_finished(self, exitCode, exitStatus):
        tmp_path = self.tmp_path
        self.tmp_path = None
        if self.capture_process:
            self.capture_process.deleteLater()
            self.capture_process = None

        if tmp_path and exitCode == 0 and os.path.exists(tmp_path) and os.path.getsize(tmp_path) > 0:
            self.process_screenshot(tmp_path)
        else:
            if tmp_path and os.path.exists(tmp_path):
                os.remove(tmp_path)
            self.ktools.notify("capture aborted")

    def process_screenshot(self, tmp_path):
        try:
            with open(tmp_path, "rb") as f:
                png_bytes = f.read()
            if not png_bytes:
                return

            with objc.autorelease_pool():
                pb = NSPasteboard.generalPasteboard()
                pb.clearContents()
                png_type = getattr(AppKit, "NSPasteboardTypePNG", "public.png")
                ns_data = NSData.dataWithBytes_length_(png_bytes, len(png_bytes))
                pb.setData_forType_(ns_data, png_type)

            if self.config.get("enabled"):
                if not os.path.exists(self.config["save_path"]):
                    os.makedirs(self.config["save_path"], exist_ok=True)
                
                filename = f"shot_{QDateTime.currentDateTime().toString('yyyyMMdd_HHmmss')}.png"
                save_full_path = os.path.join(self.config["save_path"], filename)
                shutil.copy2(tmp_path, save_full_path)
                
                self.ktools.notify("screenshot saved")
            else:
                self.ktools.notify("screenshot copied")
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)

    def select_screenshots_folder(self):
        folder = QFileDialog.getExistingDirectory(None, "select screenshots folder", self.config["save_path"])
        if folder:
            self.config["save_path"] = folder
            self._save_config()
            self.ktools.notify("folder changed")

    def toggle_saving(self):
        self.config["enabled"] = not self.config.get("enabled", True)
        self._save_config()
        status = "enabled" if self.config["enabled"] else "disabled"
        self.ktools.notify(f"saving to disk: {status}")
