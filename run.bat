@echo off
cd /d "%~dp0"
echo Analysing each PDF in the input folder separately...
echo Output: output\^<filename^>_Academic_performance_analysis.xlsx / .pdf
echo.
py -3 main.py %*
if errorlevel 1 (
  echo.
  echo Finished with errors.
  pause
) else (
  echo.
  echo All reports generated in the output folder.
  pause
)
