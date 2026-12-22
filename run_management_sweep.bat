@echo off
setlocal
rem Stage 5e management sweep: plays single-round matches with no window, in Elimination and Core, and writes a report to sweep_results\.
rem About 65 minutes for the full 12 seeds (2064 matches with the Sniper, Grenadier, Melee, Shock and Slinger builds); add --quick for 4 seeds. It never touches saved teams, tournaments or telemetry.
set "ARENA_ROOT=%~dp0"
if not exist "%ARENA_ROOT%.venv\Scripts\python.exe" goto missing_environment
pushd "%ARENA_ROOT%"
"%ARENA_ROOT%.venv\Scripts\python.exe" "%ARENA_ROOT%management_sweep.py" %*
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
