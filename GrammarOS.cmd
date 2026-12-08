@echo off
rem Bấm đúp để mở GrammarOS: bật database, cập nhật dữ liệu, chạy API + web, rồi mở trình duyệt.
chcp 65001 >nul
cd /d "%~dp0"

docker info >nul 2>&1 && goto dockerok
echo Dang mo Docker Desktop...
start "" "C:\Program Files\Docker\Docker\Docker Desktop.exe"
:waitdocker
timeout /t 3 /nobreak >nul
docker info >nul 2>&1 || goto waitdocker
:dockerok
docker compose up -d db || goto fail

echo Dang cap nhat database va noi dung...
pushd apps\api
:waitdb
uv run alembic upgrade head >nul 2>&1 || (timeout /t 2 /nobreak >nul & goto waitdb)
uv run python -m app.content_ops import || goto fail
popd

rem Sao luu database moi lan mo, giu 7 file theo thu trong tuan
if not exist backups mkdir backups
for /f %%d in ('powershell -NoProfile -c "(Get-Date).DayOfWeek"') do docker compose exec -T db pg_dump -U grammaros grammaros > "backups\local-%%d.sql"

netstat -ano | findstr /r /c:":8000 .*LISTENING" >nul || start "GrammarOS API" /min cmd /c "cd /d %~dp0apps\api && uv run uvicorn app.main:app --port 8000"

netstat -ano | findstr /r /c:":3000 .*LISTENING" >nul
if errorlevel 1 (
  pushd apps\web
  if not exist .next\BUILD_ID (echo Dang build web lan dau, mat vai phut... & call pnpm build || goto fail)
  start "GrammarOS Web" /min cmd /c "pnpm start -p 3000"
  popd
)

echo Dang cho web san sang...
:waitweb
timeout /t 2 /nobreak >nul
curl -s -o nul http://localhost:3000/login || goto waitweb
start "" http://localhost:3000
exit /b 0

:fail
echo Khong khoi dong duoc GrammarOS. Xem loi o tren.
pause
exit /b 1
