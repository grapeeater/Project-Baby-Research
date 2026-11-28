@echo off
setlocal
pushd "%~dp0"
py -3.12 stage3_viewer.py
if errorlevel 1 pause
popd
