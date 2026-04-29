@echo off
title Eva AI - Your Personal Assistant
call venv\Scripts\activate.bat 2>nul
python eva.py %*
pause
