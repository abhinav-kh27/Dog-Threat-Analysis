@echo off
title DOG THREAT SYSTEM - AUTO MODE

cd /d %~dp0

echo ===============================
echo STARTING DOG THREAT SYSTEM
echo ===============================

echo Starting Flask Server...
start cmd /k "cd /d %cd% && venv\Scripts\activate && python twilio_server.py"

timeout /t 3 /nobreak >nul

echo Starting ngrok...
start cmd /k "cd /d %cd% && venv\Scripts\activate && ngrok http 5000"

timeout /t 5 /nobreak >nul

echo Starting AI Detection...
start cmd /k "cd /d %cd% && venv\Scripts\activate && python dog_threat_detection.py"

echo.
echo SYSTEM FULLY STARTED
pause