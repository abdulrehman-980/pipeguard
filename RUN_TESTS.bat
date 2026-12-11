@echo off
rem PIPEGUARD - double-click to run all automatic tests and the validation.
cd /d "%~dp0"
call START_PIPEGUARD.bat test
