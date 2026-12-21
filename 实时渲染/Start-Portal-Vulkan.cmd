@echo off
setlocal DisableDelayedExpansion
rem Local portal compatibility launcher. This explicitly disables browser sandboxing.
rem It does not change registry associations or the user's normal browser profile.
set "PORTAL_PAGE=%~dp0portal_realtime_v3_3.html"
if not exist "%PORTAL_PAGE%" (
  echo Missing portal_realtime_v3_3.html. Extract the whole package before starting.
  pause
  exit /b 1
)
set "PORTAL_BROWSER="
for %%B in (
  "%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"
  "%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"
  "%LOCALAPPDATA%\Microsoft\Edge\Application\msedge.exe"
  "%ProgramFiles%\Google\Chrome\Application\chrome.exe"
  "%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"
  "%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"
) do if not defined PORTAL_BROWSER if exist "%%~B" set "PORTAL_BROWSER=%%~B"
if not defined PORTAL_BROWSER (
  echo Microsoft Edge or Google Chrome is required.
  pause
  exit /b 1
)
echo Opening the local portal with Vulkan and --no-sandbox.
echo Use this browser profile only for trusted local portal content.
start "" "%PORTAL_BROWSER%" --use-angle=vulkan --no-sandbox --disable-extensions --no-first-run --no-default-browser-check --user-data-dir="%LOCALAPPDATA%\PortalRealtimeVulkan" "%PORTAL_PAGE%"
exit /b 0
