@echo off
title Eva AI - Background Mode
call venv\Scripts\activate.bat 2>nul
start /min python eva.py
