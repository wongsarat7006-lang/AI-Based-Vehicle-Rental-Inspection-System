@echo off
chcp 65001 >nul
title VRIS - Test Server
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start_test.ps1"
