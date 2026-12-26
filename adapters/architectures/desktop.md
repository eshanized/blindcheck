# Architecture Adapter: Desktop Applications

- **Support status:** `partially_supported`
- **Signals:** Electron, Tauri, Qt, GTK, WPF, WinUI, SwiftUI/AppKit.
- **Primary risk focus:**
  - **Security:** Electron `nodeIntegration`/`contextIsolation`/`sandbox` settings, IPC handler authorization & input validation, custom URL scheme/deep-link injection, auto-updater signature verification, local credential storage (OS keyring vs. plaintext).
  - **Functional:** file dialogs, drag-and-drop untrusted inputs, multi-window state sync, locale/DPI/high-contrast edge cases.
  - **Reliability:** UI-thread blocking, background worker cleanup on window close, crash/unsaved-state recovery, corrupted local config handling.
  - **Architectural:** privilege boundary between renderer/UI and privileged host IPC layer, packaging/signing/bundling consistency.
