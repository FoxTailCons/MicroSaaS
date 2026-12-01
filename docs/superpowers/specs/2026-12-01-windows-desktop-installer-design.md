# Windows installer for Baixador de MP3

**Status:** Design approved; implementation plan and implementation pending.

## Goal

Provide a self-contained Windows installer executable for personal, local use.
After installation, the user can launch the app without separately installing
Python, Node.js, or FFmpeg. The app opens its React interface in the default
browser, runs the API on the same computer, and saves completed audio to a
user-selected folder.

Assumptions to validate during implementation: 64-bit Windows 10 or later;
per-user installation; a visible console window for startup/errors and to stop
the app; one selected output folder reused across launches. The default folder
is `%USERPROFILE%\Downloads\Baixador de MP3`.

## Approved approach

Build the React frontend as static assets and serve it from the packaged
FastAPI process. A small Python launcher starts Uvicorn on an available
loopback port (`127.0.0.1` only), waits for the health endpoint, then opens the
local URL in the default browser. Serving both UI and API from one origin avoids
desktop CORS configuration and lets the desktop build use its actual runtime
port.

Build the Python app with PyInstaller in one-folder mode, then wrap that
directory in a per-user Inno Setup installer executable. Bundle the Python
runtime and packages, React build output, `ffmpeg.exe`, and `deno.exe` for
yt-dlp's JavaScript/EJS support. No Node.js installation is required at runtime.
This produces an installer `.exe`; the installed application has its own
launcher `.exe` and support files.

The public GitHub Pages/Render deployment remains a separate build. Pages
continues to require `VITE_API_BASE_URL` and use the configured hosted API.
Desktop-only behavior is enabled through a dedicated desktop build/runtime
flag; it must not expose filesystem operations on Render.

## Folder selection and saved files

In desktop mode, the UI shows a “Pasta de downloads” control. It asks the
backend to open the native Windows directory picker; the frontend never submits
an arbitrary filesystem path. The selected path is checked for existence and
writability, and persisted in a versioned settings JSON under the user's
`%LOCALAPPDATA%` directory. If no setting exists, create/use the default
Downloads subfolder.

Canceling the picker leaves the current selection unchanged. Changing the
folder is disabled while a job is active so every track in a playlist uses one
destination. After a successful conversion, save the MP3 to that destination
using a sanitized title and a collision-safe suffix rather than overwriting an
existing file. The desktop UI reports the saved location and offers to open the
folder. Temporary job files retain their existing expiration behavior; saved
user files are never removed by the app or its uninstaller.

If the destination becomes unavailable or cannot be written, report the save
failure explicitly, retain the temporary result, and offer both a retry after
the user selects another folder and the existing file response as a fallback.
Conversion status and file-save status are distinct: a completed conversion
must not be mislabeled as a failed conversion solely because saving the copy
failed. A canceled picker leaves the setting unchanged and is not a job
failure.

## Components and interfaces

- **Frontend:** `frontend/src/App.jsx` conditionally displays the folder
  selector and desktop save status only in the desktop build. Desktop requests
  use the served page's origin; development retains the `localhost:8000`
  fallback; the Pages build keeps its configured API URL.
- **Backend:** `backend/app.py` serves the built SPA only in desktop mode and
  adds desktop-only endpoints to read the selected folder name, open the native
  picker, open Explorer, and retry saving a completed video or playlist item.
  Desktop job responses expose conversion status separately from save status.
  These endpoints are registered only when desktop mode is enabled. Existing
  YouTube job and playlist contracts remain unchanged for the online deployment.
- **Launcher and settings:** a new launcher starts the loopback server and
  browser; a small settings module handles the versioned per-user JSON,
  destination validation, and safe file naming.
- **Windows packaging:** add build scripts/configuration for PyInstaller and
  Inno Setup under a Windows packaging directory. The installer targets a
  per-user application directory and creates a Start Menu shortcut.
- **Documentation:** update the README with local development, Windows build
  prerequisites, installer output, folder behavior, and troubleshooting.

## Security and failure behavior

The desktop server must bind only to `127.0.0.1`, never `0.0.0.0`. Desktop
filesystem endpoints are unavailable unless desktop mode is explicitly
enabled. The UI cannot provide a raw output path; the native picker is the only
way to change it. Validate the selected directory before saving. Do not add
cookies, service authentication, DRM/paywall bypasses, or remote access.

Startup failures (port binding, missing bundled runtime/assets, or browser
launch failure) must be visible in the console and must not report a
success-shaped ready state. Save failures must be surfaced in the UI and logs
without exposing unrelated local paths or sensitive data.

## Verification

1. Keep the existing backend and frontend test suites passing.
2. Add focused tests for desktop-mode route gating, folder settings and
   cancellation, invalid/unwritable destinations, safe filenames and collision
   handling, saving individual videos and playlist tracks, and retrying saves
   after changing the destination.
3. Verify the packaged server serves the React entry point and assets, passes
   `/api/health`, selects a free loopback port, and opens the default browser.
4. Build and install the Windows installer; verify folder selection, save
   behavior, and uninstall preservation of user downloads/settings.
5. Re-run the existing GitHub Pages build with `VITE_API_BASE_URL` set and
   confirm the desktop flag is off and the hosted API URL remains in the
   production bundle.
6. Do not perform a real YouTube media download as a build test. A manual
   end-to-end conversion requires user-authorized content.

## Impact, release, and rollback

Expected code impact: `frontend/src/App.jsx` and focused frontend tests;
`backend/app.py`, a launcher/settings module, and backend tests; Windows
packaging scripts; and `README.md`. `frontend/dist` and PyInstaller/installer
outputs remain generated artifacts and must not be committed. The
GitHub Pages workflow and Render Dockerfile should remain functionally
unchanged.

No database or migration is introduced. Settings are local JSON with a schema
version. The installer's upgrade/uninstall path must preserve the chosen
folder, settings, and completed audio; the user can roll back by installing a
previous build. Public deployment can be rolled back independently because it
does not enable desktop mode.

## Risks and unverified items

- PyInstaller must collect yt-dlp EJS package data and Tcl/Tk files required by
  the native folder picker.
- The packaged Deno and FFmpeg binaries must work when launched from the
  installed directory, including paths with spaces.
- Inno Setup is not yet confirmed installed, and installer size is unmeasured.
- The installer will be unsigned unless the user later provides a signing
  certificate; Windows SmartScreen may show a warning.
- Clean-machine behavior, Windows-version compatibility, and third-party
  redistribution notices remain to be verified during implementation.
