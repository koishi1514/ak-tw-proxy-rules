@echo off
cd /d "%~dp0"
python scripts\update_hosts.py
if errorlevel 1 goto :end
git add arknights-tw.yaml
git diff --cached --quiet && goto :end
git commit -m "chore: update ak-tw cdn host"
git push
:end
echo.
pause
