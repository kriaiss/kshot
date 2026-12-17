<div align="center">
    <pre>
    ____  __.  _________ ___ ___ ___________________
    |    |/ _| /   _____//   |   \\_____  \__    ___/
    |      <   \_____  \/    ~    \/   |   \|    |   
    |    |  \  /        \    Y    /    |    \    |   
    |____|__ \/_______  /\___|_  /\_______  /____|   
            \/        \/       \/         \/         
    </pre>
</div>
<p align="center">
    Minimalistic clipboard and folder region screenshot utility for ktools.
</p>
<p align="center">
    <img src="https://img.shields.io/badge/python-3.9+-blue?style=flat-square" alt="Python">
    <img src="https://img.shields.io/badge/platform-macOS-lightgrey?style=flat-square" alt="Platform">
    <img src="https://img.shields.io/badge/ktools-2.0.0+-brightgreen?style=flat-square" alt="ktools">
</p>

⠀

## What is kshot?
kshot is a minimalist region screenshot tool for ktools that copies any selected area straight to your clipboard and optionally saves PNG files to a dedicated folder.

## Screenshots section

<div align="center">
<table>
  <tr>
    <td align="center"><b>Light Mode</b><br><img src="kshot_light.png" alt="Light Mode" width="420"></td>
    <td align="center"><b>Dark Mode</b><br><img src="kshot_dark.png" alt="Dark Mode" width="420"></td>
  </tr>
</table>
</div>

## Features
- **Instant Clipboard Capture:** Copies the selected region straight to your macOS clipboard without requiring extra confirmation steps.
- **Optional PNG Auto-Saving:** Saves timestamped screenshots (`shot_yyyyMMdd_HHmmss.png`) into `~/Pictures/kshots` by default, or toggle disk saving off anytime for clipboard-only captures.
- **Custom Folder & Global Hotkey:** Choose any output directory from settings and capture via the global ``⌥⌘` `` (``opt+cmd+` ``) hotkey or the tray menu item.

## How to Use (For Users)
1. Install `kshot` from Plugin Manager (or drop `kshot` into your ktools `plugins` directory) and grant macOS Screen Recording permission when prompted.
2. Press ``⌥⌘` `` (``opt+cmd+` ``) anywhere, or open the ktools tray menu and click ``take screenshot (⌥⌘`)``.
3. Drag over any screen region to copy it to your clipboard (and save it to disk if enabled).
4. Open Plugin Manager -> `kshot` to use `toggle saving` or `select screenshots folder`, or rebind the hotkey in ktools Settings -> `hotkeys`.

---

## For Developers

### 1. Architecture & Implementation
`kshot` runs headlessly with no plugin window and wraps macOS `screencapture` through Qt's asynchronous process API:

- **Non-Blocking Capture (`QProcess`):** `take_screenshot()` ignores re-triggers while `capture_process.state() == QProcess.ProcessState.Running`, creates a temporary path `<tempdir>/kshot_<epoch_ms>.png`, and starts `QProcess.start("screencapture", ["-i", tmp_path])`. Aborted captures (`exitCode != 0` or zero-byte file) clean up the temporary file and emit `ktools.notify("capture aborted")`.
- **Clipboard & Disk Write (`process_screenshot()`):** Reads raw PNG bytes, clears `NSPasteboard.generalPasteboard()`, and writes `NSData.dataWithBytes_length_` under `AppKit.NSPasteboardTypePNG` (fallback `"public.png"`) inside `objc.autorelease_pool()`. If `config["enabled"]` is true, creates `save_path` if needed, copies the PNG via `shutil.copy2` as `shot_yyyyMMdd_HHmmss.png`, and notifies `"screenshot saved"` (or `"screenshot copied"` when disk saving is off), removing `tmp_path` in `finally`.

### 2. Configuration, Dependencies & Hooks
- **Manifest (`inf.json`):**
  - `name`: `"kshot"`
  - `ktools_version`: `"2.0.0"`
  - `preserve`: `["kshot.json"]`
  - `dependencies`: `[]` (`screencapture`, `AppKit`, and `objc` are provided natively/by ktools core)
- **Config File (`kshot.json`):** Stored in the plugin directory with default:
  ```json
  {
      "save_path": "~/Pictures/kshots",
      "enabled": true
  }
  ```
  `save_path` is expanded via `os.path.expanduser("~")` on first initialization.
- **`settings` Callbacks:**
  - `"toggle saving"` -> `Plugin.toggle_saving()` (flips `config["enabled"]`, saves config, notifies status)
  - `"select screenshots folder"` -> `Plugin.select_screenshots_folder()` (opens `QFileDialog.getExistingDirectory`, updates `config["save_path"]`, saves config, notifies `"folder changed"`)
- **`hotkeys` & Tray Actions:** `hotkeys` binds `"take_screenshot"` (``"opt+cmd+`"``, callback `"take_screenshot"`). `get_actions()` returns `[self.action]` (``"take screenshot (⌥⌘`)"``).
- **Lifecycle & Cleanup (`unload()`):** Kills active `capture_process`, calls `deleteLater()`, and disconnects `self.action.triggered`.
