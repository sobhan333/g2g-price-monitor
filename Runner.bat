@echo off
REM Change to the directory where your Python script is located
cd /d "%~dp0"

REM Run your Python script using the Python executable
REM Replace 'python.exe' with the full path to your Python executable if it's not in your system's PATH
REM Example: "C:\Users\YourUser\AppData\Local\Programs\Python\Python39\python.exe" g2g_scraper.py
"%~dp0venv\Scripts\python.exe" Main.py

REM Optional: Pause to see output if running manually, remove for background operation
REM pause