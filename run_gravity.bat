@echo off
setlocal
set "ARENA_ROOT=%~dp0"
if not exist "%ARENA_ROOT%.venv\Scripts\python.exe" goto missing_environment
pushd "%ARENA_ROOT%"
"%ARENA_ROOT%.venv\Scripts\python.exe" "%ARENA_ROOT%main.py" %*
set "ARENA_EXIT=%ERRORLEVEL%"
popd
if "%ARENA_EXIT%"=="0" exit /b 0
echo.
echo Gravity Arena could not start or stopped with an error.
echo Please copy the error text above when reporting the problem.
pause
exit /b %ARENA_EXIT%

:missing_environment
echo The project Python environment was not found:
echo "%ARENA_ROOT%.venv\Scripts\python.exe"
echo See README.md for the environment setup commands.
pause
exit /b 1
