@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>&1 || (echo Python launcher not found. Install Python 3.11. & exit /b 1)
where npm.cmd >nul 2>&1 || (echo Node.js/npm not found. Install Node.js. & exit /b 1)
if not exist "backend\.venv\Scripts\python.exe" (
  py -3.11 -m venv "backend\.venv" || exit /b 1
)
"backend\.venv\Scripts\python.exe" -m pip install -r "backend\requirements.txt" || exit /b 1
pushd frontend
if not exist "node_modules\.bin\next.cmd" (
  call npm.cmd ci || (popd & exit /b 1)
)
popd
start "STR Search Backend" /D "%~dp0backend" cmd /k ".venv\Scripts\python.exe -m uvicorn app.main:app --port 8000"
start "STR Search Frontend" /D "%~dp0frontend" cmd /k "npm.cmd run dev"
echo Open http://localhost:3000 when both servers are ready.
