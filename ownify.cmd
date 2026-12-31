@echo off
rem Ownify's wizard: ownify init, modules, import (installer/)
set "OWNIFY_FROM=%CD%"
pushd "%~dp0"
python -X utf8 -m installer %*
set "code=%errorlevel%"
popd
if "%code%"=="9009" echo Python 3.10 or newer is needed: https://www.python.org
exit /b %code%
