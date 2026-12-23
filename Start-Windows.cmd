@echo off
setlocal
cd /d "%~dp0"
if not exist ".env" copy /y ".env.example" ".env" >nul
if not exist "frontend\.env.local" copy /y "frontend\.env.example" "frontend\.env.local" >nul
if exist ".venv\Scripts\python.exe" goto dependencies
where py >nul 2>&1
if errorlevel 1 (
  python -m venv .venv || goto error
) else (
  py -3 -m venv .venv || goto error
)
:dependencies
".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto error
call npm.cmd --prefix frontend ci || goto error
call npm.cmd --prefix frontend run build || goto error
start "PathFinder API" ".venv\Scripts\python.exe" -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
echo Open http://127.0.0.1:5173 after both servers are ready.
call npm.cmd --prefix frontend run dev -- --host 127.0.0.1
if errorlevel 1 goto error
exit /b
:error
echo Setup failed. Check the error above and README.md.
pause
exit /b 1
