FOCUSBOARD V2 — WINDOWS INSTALLER PACKAGE
==========================================

What this package contains
- FocusBoard.py: your uploaded FocusBoard V2 app source.
- assets/FocusBoard.ico: custom app and installer icon.
- FocusBoard.iss: Inno Setup installer definition.
- .github/workflows/build-installer.yml: cloud Windows build workflow.
- build_windows.bat: optional local Windows EXE build helper.

IMPORTANT
I cannot compile or test a Windows .exe from this Linux environment.
This package builds the actual Windows installer on GitHub Actions.

BUILD THE INSTALLER ON GITHUB
1. Create a new GitHub repository.
2. Upload ALL files and folders from this package to the repository.
   Keep the .github/workflows/build-installer.yml path exactly as shown.
3. Open the repository's Actions tab.
4. Select "Build FocusBoard Windows installer".
5. Click "Run workflow".
6. Wait for the workflow to finish successfully.
7. Open its completed run and download the artifact named
   "FocusBoard-Windows-Installer".
8. Inside the downloaded artifact is FocusBoard-Setup.exe.

INSTALL
Double-click FocusBoard-Setup.exe, choose Install, and FocusBoard can launch
at the end. The installed app does not require Python.

DATA
FocusBoard stores its database at:
%LOCALAPPDATA%\FocusBoard\usage.db
The installer does not delete that folder when the app is uninstalled.

NOTES
- The app tracks the foreground Windows application, not individual browser tabs.
- The app is Windows 10/11 only.
- This is a personal, unsigned installer; Windows may show a reputation warning.
