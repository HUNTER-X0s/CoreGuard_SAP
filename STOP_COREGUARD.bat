@echo off
echo Stopping CoreGuard SAP processes on ports 8002 and 3002...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8002 " ^| findstr "LISTENING"') do (
  taskkill /F /PID %%a >nul 2>&1
)
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":3002 " ^| findstr "LISTENING"') do (
  taskkill /F /PID %%a >nul 2>&1
)
echo CoreGuard SAP stopped cleanly (ports 3000 and 8001 untouched).
