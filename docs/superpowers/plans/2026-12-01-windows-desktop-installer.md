# Windows Desktop Installer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a per-user Windows installer `.exe` for a self-contained local MP3 downloader with a persistent native folder picker.

**Architecture:** Compile the React app and serve its static files and existing FastAPI endpoints from one local process bound only to `127.0.0.1`. Package Python and runtime assets with PyInstaller, then wrap the app directory in an Inno Setup installer; keep the GitHub Pages/Render build on its existing remote API configuration.

**Tech Stack:** React 19, Vite 7, Python 3.12+, FastAPI, yt-dlp with EJS, Uvicorn, PyInstaller, Inno Setup, FFmpeg, Deno, Windows PowerShell.

**Spec:** [2026-12-01-windows-desktop-installer-design.md](../specs/2026-12-01-windows-desktop-installer-design.md)

## Global Constraints

- Target 64-bit Windows 10 or later; install per-user without requiring Python, Node.js, or FFmpeg at runtime.
- Bind the desktop server only to `127.0.0.1`; select an available port and serve the frontend and API on one origin.
- Default output directory: `%USERPROFILE%\Downloads\Baixador de MP3`; persist the selected directory in versioned JSON under `%LOCALAPPDATA%`.
- Sanitize output names and never overwrite an existing MP3; saved user files survive app cleanup and uninstall.
- Keep temporary job-file expiration at the existing 30 minutes.
- Bundle the Python application/dependencies, React build, `ffmpeg.exe`, and `deno.exe`; do not require Node.js on the target PC.
- Enable filesystem APIs and the folder picker only in the desktop build/runtime; preserve the hosted Pages/Render API URL behavior.
- Do not add cookies, service authentication, DRM/paywall bypasses, or remote access; use only media the user is authorized to download.

## Review Focus

- Missing, malformed, or unsupported-version settings JSON must produce a visible warning and safely fall back to the default folder; pin this in Task 1.
- Canceling the folder dialog must leave the current folder unchanged; pin this in Tasks 1–2.
- Windows-reserved characters/device names, long titles, and existing filenames must not cause invalid paths or overwrites; pin this in Task 1.
- A selected folder that disappears or becomes unwritable after selection must preserve the temporary result and support retry/fallback; pin this in Task 2.
- An occupied loopback port or packaged resource path containing spaces must not start a falsely “ready” app; pin this in Tasks 4–5.

---

### Task 1: Add persistent download-directory and safe-file helpers

**Files:**
- Create: `backend/desktop_settings.py`
- Test: `backend/tests/test_desktop_settings.py`

**Interfaces:**
- Produces `DownloadDirectorySettings(settings_path: Path, default_directory: Path)`.
- `DownloadDirectorySettings.get_directory() -> Path` returns the validated persisted directory or the default.
- `DownloadDirectorySettings.set_directory(candidate: Path) -> Path` validates and atomically persists the selected directory.
- `choose_download_directory(initial_directory: Path) -> Path | None` invokes the native Windows directory dialog; `None` means cancel.
- `sanitize_filename(title: str) -> str` returns a Windows-safe base name, handling reserved device names, invalid characters, trailing dots/spaces, and bounded length.
- `save_audio_copy(source: Path, directory: Path, title: str) -> Path` creates a unique `.mp3` destination without overwriting existing files.
- Corrupt settings fall back with a log warning, but the damaged file is not silently overwritten.
- Consumes: standard library `json`, `pathlib`, `tkinter`, `shutil`, and the approved default folder/settings locations.

- [ ] **Step 1: Write failing settings tests** named `test_missing_settings_uses_default_directory`, `test_selected_directory_persists_across_instances`, `test_corrupt_or_unknown_settings_version_warns_and_uses_default`, `test_rejects_nonexistent_or_non_directory_selection`, and `test_cancelled_picker_returns_none`.
- [ ] **Step 2: Run the tests and verify the intended failures.**

Run: `backend\.venv\Scripts\python.exe -m unittest discover -s backend\tests -p test_desktop_settings.py -v`

Expected: FAIL because the settings module and behavior do not exist yet.

- [ ] **Step 3: Implement `DownloadDirectorySettings` and `choose_download_directory`** in `backend/desktop_settings.py`. Store schema version `1` under `%LOCALAPPDATA%\BaixadorMP3\settings.json`; create the default folder when needed. On invalid JSON/version, log a warning and use the default without silently overwriting the damaged settings file.
- [ ] **Step 4: Run the settings tests and verify they pass.**

Run: `backend\.venv\Scripts\python.exe -m unittest discover -s backend\tests -p test_desktop_settings.py -v`

Expected: PASS.

- [ ] **Step 5: Write failing filename and collision tests** named `test_sanitize_windows_reserved_names_and_invalid_characters`, `test_truncate_long_filename_without_losing_extension`, `test_save_audio_copy_uses_unique_name_on_collision`, and `test_save_audio_copy_reports_permission_error`.
- [ ] **Step 6: Run the filename tests and verify the intended failures.**

Run: `backend\.venv\Scripts\python.exe -m unittest discover -s backend\tests -p test_desktop_settings.py -v`

Expected: FAIL because safe filename/copy functions do not exist yet.

- [ ] **Step 7: Implement `sanitize_filename` and `save_audio_copy`** with an exclusive-create/atomic strategy so concurrent or repeated saves never overwrite an existing MP3.
- [ ] **Step 8: Run the full backend suite.**

Run: `backend\.venv\Scripts\python.exe -m unittest discover -s backend\tests -v`

Expected: PASS, including all existing backend tests.

- [ ] **Step 9: Commit the settings helpers and tests.**

### Task 2: Add desktop-only folder APIs and save/retry lifecycle

**Files:**
- Create: `backend/desktop_api.py`
- Modify: `backend/app.py`
- Modify: `backend/tests/test_app.py`
- Test: `backend/tests/test_desktop_api.py`

**Interfaces:**
- Produces `create_desktop_router(settings: DownloadDirectorySettings) -> APIRouter`.
- Produces `configure_desktop_mode(settings: DownloadDirectorySettings) -> None` so video and playlist workers use the same validated settings instance as the desktop API.
- Produces `DownloadedAudio(path: Path, title: str)` from `download_audio(...)`; video titles come from yt-dlp metadata, and playlist titles come from the already extracted item metadata.
- Desktop endpoints:
  - `GET /api/desktop/config` returns the selected directory and desktop capability.
  - `POST /api/desktop/download-folder/select` opens the native picker and returns `{cancelled, directory}`; cancel preserves the existing setting.
  - `POST /api/desktop/download-folder/open` opens the selected directory in Explorer.
  - `POST /api/desktop/downloads/{job_id}/save` retries saving a converted video.
  - `POST /api/desktop/downloads/{job_id}/items/{item_index}/save` retries saving one converted playlist item.
- Desktop job responses expose conversion status separately from save status and include a saved filename or a retryable save error; do not expose an arbitrary path input.
- Desktop workers save converted outputs to the directory selected for that job. Playlist tracks use the same directory snapshot. `DownloadJob` and `PlaylistItem` retain saved filename/error state so retrying a successful save is idempotent.
- Consumes: Task 1 settings and file-copy helpers; existing `JobStore`, worker results, and `FileResponse` fallback.

- [ ] **Step 1: Write failing route-gating tests** named `test_desktop_routes_are_not_available_in_standard_app`, `test_desktop_router_reports_current_folder`, and `test_cancelled_picker_keeps_existing_setting`.
- [ ] **Step 2: Run the route tests and verify they fail for the missing desktop router.**

Run: `backend\.venv\Scripts\python.exe -m unittest discover -s backend\tests -p test_desktop_api.py -v`

Expected: FAIL because desktop routes do not exist.

- [ ] **Step 3: Implement the desktop router factory** in `backend/desktop_api.py`; register it only from the desktop launcher, never from the standard Render app.
- [ ] **Step 4: Run route tests and verify they pass.**

Run: `backend\.venv\Scripts\python.exe -m unittest discover -s backend\tests -p test_desktop_api.py -v`

Expected: PASS; standard app still returns 404 for desktop-only paths.

- [ ] **Step 5: Write failing worker tests** named `test_video_worker_saves_completed_audio_to_selected_directory`, `test_playlist_worker_saves_each_track_without_overwrite`, `test_removed_directory_preserves_temporary_file_and_exposes_retry`, `test_save_failure_keeps_conversion_completed`, and `test_retry_saves_existing_video_or_playlist_item`.
- [ ] **Step 6: Run the worker tests and verify the expected failures.**

Run: `backend\.venv\Scripts\python.exe -m unittest discover -s backend\tests -p "test_app.py" -v`; then `backend\.venv\Scripts\python.exe -m unittest discover -s backend\tests -p "test_desktop_api.py" -v`

Expected: FAIL because workers do not persist or retry output copies.

- [ ] **Step 7: Integrate desktop save state into `DownloadJob` and `PlaylistItem`** in `backend/app.py`. Return `DownloadedAudio` from `download_audio`, save a copy after conversion, keep the temporary result if the copy fails, report conversion as completed with a distinct save error, and make retry idempotent.
- [ ] **Step 8: Run the full backend suite.**

Run: `backend\.venv\Scripts\python.exe -m unittest discover -s backend\tests -v`

Expected: PASS, including video/playlist order and unchanged standard API behavior.

- [ ] **Step 9: Commit the desktop API and save lifecycle.**

### Task 3: Add desktop folder and save status to React

**Files:**
- Create: `frontend/src/apiConfig.js`
- Create: `frontend/src/desktopDownloads.js`
- Modify: `frontend/src/App.jsx`
- Create: `frontend/tests/desktopDownloads.test.js`

**Interfaces:**
- Produces `resolveApiBaseUrl({configuredUrl, desktopBuild, development, origin}) -> string`.
- Produces desktop API helpers `getDesktopConfig()`, `selectDownloadDirectory()`, `openDownloadDirectory()`, and `retryDesktopSave(jobId, itemIndex?)`.
- `VITE_DESKTOP_MODE === "true"` enables the folder selector; desktop production uses `window.location.origin`, development still defaults to `http://localhost:8000`, and an explicit `VITE_API_BASE_URL` always wins.
- Desktop completion shows the saved filename/location and an “Abrir pasta” action; save failures show a retry action and the existing file response. Playlist tracks report save state independently.
- Consumes: Task 2 response contracts; online Pages build continues using its configured `VITE_API_BASE_URL`.

- [ ] **Step 1: Write failing API URL tests** named `test_desktop_build_uses_current_origin`, `test_development_uses_local_api_default`, and `test_explicit_api_url_wins_for_pages`.
- [ ] **Step 2: Run the tests and verify the intended failures.**

Run from `frontend`: `npm test`

Expected: FAIL because `apiConfig.js` does not exist.

- [ ] **Step 3: Implement `resolveApiBaseUrl` and use it in `App.jsx`.**
- [ ] **Step 4: Run frontend tests and verify they pass.**

Run from `frontend`: `npm test`

Expected: PASS.

- [ ] **Step 5: Write failing desktop API-helper tests** named `test_select_folder_preserves_current_choice_on_cancel`, `test_open_folder_calls_desktop_endpoint`, and `test_retry_save_uses_video_or_playlist_endpoint`.
- [ ] **Step 6: Run the helper tests and verify the intended failures.**

Run from `frontend`: `npm test`

Expected: FAIL because the desktop API helpers do not exist.

- [ ] **Step 7: Implement desktop helpers and conditional UI** in `desktopDownloads.js` and `App.jsx`. Disable folder changes while processing, display the saved location, and retain online download links outside desktop mode.
- [ ] **Step 8: Run frontend tests and build.**

Run from `frontend`: `npm test`; `npm run build`

Expected: PASS; the desktop selector is excluded unless `VITE_DESKTOP_MODE=true`.

- [ ] **Step 9: Commit the frontend behavior.**

### Task 4: Build the local launcher and same-origin web app

**Files:**
- Create: `backend/desktop_launcher.py`
- Create: `backend/tests/test_desktop_launcher.py`
- Modify: `backend/app.py`

**Interfaces:**
- Produces `build_desktop_app(frontend_dist: Path, settings: DownloadDirectorySettings) -> FastAPI`.
- Produces `run_desktop_app(frontend_dist: Path) -> None`; it sets desktop mode, creates/binds a free loopback socket, serves the SPA and APIs through Uvicorn, waits for `/api/health`, opens the default browser, and keeps the console process alive.
- `open_loopback_socket(preferred_port: int = 8000) -> socket.socket` uses the preferred local port when free and binds port `0` when it is occupied.
- Static assets resolve correctly both from the source tree and from PyInstaller's bundled resource directory.
- Consumes: Tasks 1–3; existing `/api/health` and FastAPI app.

- [ ] **Step 1: Write failing launcher tests** named `test_desktop_app_serves_spa_and_api_on_same_origin`, `test_server_socket_binds_only_to_loopback`, `test_launcher_uses_alternate_port_when_8000_is_occupied`, `test_launcher_resolves_bundled_resource_paths_with_spaces`, `test_browser_opens_only_after_health_is_ready`, and `test_browser_open_failure_prints_local_url`.
- [ ] **Step 2: Run the tests and verify the intended failures.**

Run: `backend\.venv\Scripts\python.exe -m unittest discover -s backend\tests -p test_desktop_launcher.py -v`

Expected: FAIL because desktop launcher functions do not exist.

- [ ] **Step 3: Implement `build_desktop_app` and `run_desktop_app`** using a bound loopback socket passed to Uvicorn; mount `StaticFiles(html=True)` after API routes so `/api/*` keeps its existing handlers.
- [ ] **Step 4: Run launcher tests and verify they pass.**

Run: `backend\.venv\Scripts\python.exe -m unittest discover -s backend\tests -p test_desktop_launcher.py -v`

Expected: PASS, including SPA fallback and port selection.

- [ ] **Step 5: Run all backend and frontend tests and builds.**

Run: `backend\.venv\Scripts\python.exe -m unittest discover -s backend\tests -v`; from `frontend`, `npm test` and `npm run build`.

Expected: PASS; the normal API remains without desktop routes and the Pages API configuration is unchanged.

- [ ] **Step 6: Commit the desktop launcher and static serving.**

### Task 5: Package and document the Windows installer

**Files:**
- Create: `backend/requirements-desktop.txt`
- Create: `backend/desktop_app.spec`
- Create: `packaging/windows/build.ps1`
- Create: `packaging/windows/installer.iss`
- Create: `packaging/windows/tests/test_package_layout.ps1`
- Modify: `README.md`
- Modify: `.gitignore`

**Interfaces:**
- `packaging/windows/build.ps1` runs frontend tests/build, installs the desktop Python build requirements, validates required FFmpeg/Deno executables, invokes PyInstaller, then invokes Inno Setup Compiler.
- Installer output: `dist\BaixadorMP3-Setup.exe`; installed app: per-user `%LOCALAPPDATA%\Programs\BaixadorMP3\BaixadorMP3.exe`.
- The installer creates a Start Menu shortcut and uninstall entry; it does not delete settings or downloaded MP3s.
- `backend/desktop_app.spec` collects `yt_dlp_ejs` data plus the frontend build, Tcl/Tk resources, FFmpeg, and Deno.
- Consumes: Tasks 1–4.

- [ ] **Step 1: Write failing package-layout checks** named `test_build_requires_ffmpeg_and_deno`, `test_build_rejects_missing_frontend_assets`, and `test_installer_preserves_user_data`.
- [ ] **Step 2: Run the checks and verify they fail before packaging configuration exists.**

Run: `powershell -NoProfile -File packaging\windows\tests\test_package_layout.ps1`

Expected: FAIL because the Windows packaging files do not exist.

- [ ] **Step 3: Add desktop build requirements and PyInstaller configuration** with explicit data/binary collection for EJS, UI, Tk, FFmpeg, and Deno.
- [ ] **Step 4: Add the PowerShell build script and Inno Setup definition** for a per-user installer and Start Menu shortcut; preserve `%LOCALAPPDATA%\BaixadorMP3` and user-selected outputs on uninstall.
- [ ] **Step 5: Add build outputs to `.gitignore` and document local development, build prerequisites, installer location, folder selection, and troubleshooting in `README.md`.**
- [ ] **Step 6: Run package-layout checks and the complete frontend/backend suites.**

Run: `powershell -NoProfile -File packaging\windows\tests\test_package_layout.ps1`; backend unittest discovery; frontend `npm test` and `npm run build`.

Expected: PASS.

- [ ] **Step 7: Build and install the Windows installer; smoke-test UI, `/api/health`, folder selection, one mocked video save, one mocked playlist save, retry, and uninstall preservation.**

Expected: app starts from a path containing spaces, binds only to loopback, and does not require Python/Node/FFmpeg installed on the target runtime. Do not fetch/download YouTube media for this smoke test.

- [ ] **Step 8: Re-run the existing GitHub Pages build with `VITE_API_BASE_URL` set and verify the production bundle still targets the hosted API and contains no desktop folder controls.**
- [ ] **Step 9: Run `git diff --check`, review the complete diff against the spec, and commit packaging/documentation changes.**

### Task 6: Final impact alignment and delivery

**Files:**
- Review: all files changed by Tasks 1–5
- Update only if needed: `docs/superpowers/specs/2026-12-01-windows-desktop-installer-design.md`

**Interfaces:**
- Consumes all prior task deliverables and the approved spec.
- Produces a report comparing actual changes and verification evidence with the spec, including any unverified clean-machine or SmartScreen behavior.

- [ ] **Step 1: Confirm every spec requirement maps to code/tests and no desktop filesystem endpoint is active in the public Render build.**
- [ ] **Step 2: Run final backend tests, frontend tests/build, installer smoke test, and `git diff --check`.**
- [ ] **Step 3: Report installer path, installation behavior, test results, and remaining risks; do not claim clean-machine or real YouTube success without evidence.**
