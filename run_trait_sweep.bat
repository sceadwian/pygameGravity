@echo off
setlocal
rem Stage 4c trait sweep: plays random-draft matches with no window, personality on and off, and writes a report to sweep_results\.
rem About 8 minutes for the full 200 seeds (400 matches); add --quick for 40 seeds (about 2 minutes). It never touches saved teams, tournaments or telemetry.
set "ARENA_ROOT=%~dp0"
if not exist "%ARENA_ROOT%.venv\Scripts\python.exe" goto missing_environment
pushd "%ARENA_ROOT%"
"%ARENA_ROOT%.venv\Scripts\python.exe" "%ARENA_ROOT%trait_sweep.py" %*
set "SWEEP_EXIT=%ERRORLEVEL%"
popd
echo.
pause
exit /b %SWEEP_EXIT%

:missing_environment
echo The project Python environment was not found:
echo "%ARENA_ROOT%.venv\Scripts\python.exe"
echo See README.md for the environment setup commands.
pause
exit /b 1
