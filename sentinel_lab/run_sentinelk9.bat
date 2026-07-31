@echo off
cd /d "%~dp0.."
title SentinelK9
python -m sentinel_lab.main
if errorlevel 1 pause
