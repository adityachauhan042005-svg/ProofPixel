@echo off
REM Usage: sync.bat "commit message"   (run on YOUR feature branch, never on main)
set MSG=%~1
if "%MSG%"=="" set MSG=wip update
git pull --rebase origin main
git add .
git commit -m "%MSG%"
git push -u origin HEAD
echo.
echo Done. Ab GitHub par Pull Request kholo.
pause
