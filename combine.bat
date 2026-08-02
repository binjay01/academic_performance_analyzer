@echo off
cd /d "%~dp0"

if "%~1"=="" (
  set "NAME=Combined Cohort"
) else (
  set "NAME=%~1"
)

echo Creating a single combined report from all PDFs in the input folder...
echo Class: %NAME%
echo Study Area: All Courses
echo.

py -3 main.py input --merge -n "%NAME%" -o output
if errorlevel 1 (
  echo.
  echo Finished with errors.
  pause
) else (
  echo.
  echo Combined report written to the output folder.
  echo Tip: combine.bat "Year 1 All Classes"
  pause
)
