@echo off
setlocal
cd /d "%~dp0"
echo Starting M.O.N.I.C.A. with Python UTF-8 mode enabled...
python -X utf8 -m pymonica
if errorlevel 1 (
  echo.
  echo M.O.N.I.C.A. exited with an error. Review the messages above.
  pause
)
endlocal
