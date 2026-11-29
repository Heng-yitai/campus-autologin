@echo off
rem ===========================================================
rem  Setup-School.cmd
rem  Change the campus settings (Wi-Fi name / portal address).
rem  Keep this file in the same folder as CampusAutologin.exe.
rem
rem  Written in plain ASCII on purpose: a .cmd file saved as
rem  UTF-8 gets cut in half by cmd.exe when it contains non-ASCII
rem  bytes, which once produced a very confusing 'xist' error.
rem ===========================================================
cd /d "%~dp0"

if exist "CampusAutologin.exe" (
    start "" "CampusAutologin.exe" --setup-school
    exit /b 0
)

rem Running from the source tree?
if exist "campus_login.py" (
    where python >nul 2>nul
    if not errorlevel 1 (
        python campus_login.py --setup-school
        exit /b 0
    )
    where py >nul 2>nul
    if not errorlevel 1 (
        py campus_login.py --setup-school
        exit /b 0
    )
)

echo.
echo   CampusAutologin.exe was not found in this folder.
echo.
echo   Put Setup-School.cmd and CampusAutologin.exe in the SAME
echo   folder, then double-click Setup-School.cmd again.
echo.
pause
exit /b 1
