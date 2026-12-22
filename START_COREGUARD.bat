@echo off
title CoreGuard SAP Launcher (:8002 Backend + :3002 Frontend)
cd /d "%~dp0"

echo [1/3] Ensuring ML model artifacts exist...
if not exist "ml\artifacts\risk_model.joblib" (
  ".venv\Scripts\python.exe" ml\train_models.py
)

echo [2/3] Launching CoreGuard SAP Backend on http://127.0.0.1:8002 ...
start "CoreGuard Backend :8002" cmd /k "cd /d z:\SAP && .venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8002"

echo [3/3] Launching CoreGuard SAP Frontend on http://127.0.0.1:3002 ...
start "CoreGuard Frontend :3002" cmd /k "cd /d z:\SAP\frontend && npm run dev"

echo.
echo CoreGuard SAP is starting!
echo   Frontend UI : http://127.0.0.1:3002
echo   Backend API : http://127.0.0.1:8002/docs
echo.
