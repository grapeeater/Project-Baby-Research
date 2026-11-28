@echo off
setlocal
pushd "%~dp0"
py -3.12 -m stage2.replay
if errorlevel 1 pause
popd
