@echo off
setlocal
rem Stage 6f class-vs-class sweep: ten builds (each with a Tank and a Healer) play a round-robin with no window, in Elimination and Core, and write a report to sweep_results\.
rem About 70 minutes for the full 12 seeds (2160 matches); add --quick for 4 seeds. It never touches saved teams, tournaments or telemetry.
set "ARENA_ROOT=%~dp0"
if not exist "%ARENA_ROOT%.venv\Scripts\python.exe" goto missing_environment
pushd "%ARENA_ROOT%"
"%ARENA_ROOT%.venv\Scripts\python.exe" "%ARENA_ROOT%class_sweep.py" %*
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
