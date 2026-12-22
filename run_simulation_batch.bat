@echo off
setlocal
rem v1.6 simulation pool: plays matches with no window and adds the results to telemetry_runs\simulation_pool.sqlite3, for the statistics screens.
rem Runs for one hour; add --minutes 480 for a night. It can be stopped at any time and never touches watched-match records, saved teams, tournaments or careers.
set "ARENA_ROOT=%~dp0"
if not exist "%ARENA_ROOT%.venv\Scripts\python.exe" goto missing_environment
pushd "%ARENA_ROOT%"
"%ARENA_ROOT%.venv\Scripts\python.exe" "%ARENA_ROOT%simulation_batch.py" %*
set "BATCH_EXIT=%ERRORLEVEL%"
popd
echo.
pause
exit /b %BATCH_EXIT%

:missing_environment
echo The project Python environment was not found:
echo "%ARENA_ROOT%.venv\Scripts\python.exe"
echo See README.md for the environment setup commands.
pause
exit /b 1
