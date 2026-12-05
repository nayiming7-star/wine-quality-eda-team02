@echo off
setlocal
cd /d "%~dp0"
py -3.12 -m venv .venv
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
".venv\Scripts\python.exe" wp2_analysis.py
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m unittest test_analysis.py -v
if errorlevel 1 goto failed
echo Analysis and checks completed. The PPTX is an editable delivered file, not regenerated here.
pause
exit /b 0
:failed
echo Run failed. Install Python 3.12 and check the error above. See README.md for manual commands.
pause
exit /b 1
