@echo off
cd /d "c:\Users\shara\Desktop\warehouse-ai-copilot\backend"
c:/python314/python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
