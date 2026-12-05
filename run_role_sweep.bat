@echo off
setlocal
rem Stage 3d role sweep: plays matches with no window and writes a report to sweep_results\.
rem About 70 minutes for the full 40 seeds; add --quick for 10 seeds (about 20 minutes). It never touches saved teams, tournaments or telemetry.
set "ARENA_ROOT=%~dp0"
if not exist "%ARENA_ROOT%.venv\Scripts\python.exe" goto missing_environment
pushd "%ARENA_ROOT%"
"%ARENA_ROOT%.venv\Scripts\python.exe" "%ARENA_ROOT%role_sweep.py" %*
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
