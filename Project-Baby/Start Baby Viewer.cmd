@echo off
setlocal
pushd "%~dp0"
py -3.12 viewer.py
if errorlevel 1 pause
popd
