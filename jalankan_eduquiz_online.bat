@echo off
title EduQuiz - Launcher Online (Server + Cloudflare Tunnel)
cd /d "%~dp0"

echo ==================================================
echo   EduQuiz - Menyalakan Server & Link Publik
echo ==================================================
echo.

where cloudflared >nul 2>&1
if errorlevel 1 (
    echo [1/3] cloudflared belum terpasang. Menginstall lewat winget...
    winget install --id Cloudflare.cloudflared --accept-package-agreements --accept-source-agreements
    if errorlevel 1 (
        echo Gagal menginstall otomatis. Silakan install manual: winget install --id Cloudflare.cloudflared
        pause
        exit /b 1
    )
)

echo [2/3] Menyalakan server lokal EduQuiz (http://127.0.0.1:5000)...
start "EduQuiz Server" cmd /c "python app.py"

timeout /t 3 /nobreak >nul

echo [3/3] Membuka link publik Cloudflare Tunnel...
echo Salin link https://....trycloudflare.com yang muncul di bawah ini!
echo Jangan tutup jendela ini selama web digunakan.
echo.
cloudflared tunnel --url http://127.0.0.1:5000
pause
