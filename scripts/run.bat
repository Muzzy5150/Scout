@echo off
SET "ROOT_DIR=%~dp0.."

echo Starting backend...
call "%ROOT_DIR%\myenv\Scripts\activate"
cd /d "%ROOT_DIR%\admin_backend"
start cmd /k "uvicorn main:app --reload --port 8001"

echo Starting React frontend...
cd /d "%ROOT_DIR%\react_frontend"
start cmd /k "npm run dev"

echo Both backend and React frontend started.
pause
