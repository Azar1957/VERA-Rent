@echo off
chcp 65001 >nul
echo ============================================
echo   VERA-Rent Portal - Запуск всех сервисов
echo ============================================
echo.

cd /d "e:\Портал\Портал сдача в аренду строительнойтехники"

echo [0/4] Остановка старых процессов...
taskkill /f /im python.exe >nul 2>&1
taskkill /f /im cloudflared.exe >nul 2>&1
timeout /t 2 /nobreak >nul

echo [1/4] Запуск Backend (Flask API на порту 5000)...
start "VERA-Backend" /min cmd /k "cd /d e:\Портал\Портал сдача в аренду строительнойтехники && python app.py"
timeout /t 4 /nobreak >nul

echo [2/4] Загрузка тестовых данных (seed)...
python seed_showcase.py
echo.

echo [3/4] Запуск Frontend (Vite на порту 3000)...
start "VERA-Frontend" /min cmd /k "cd /d e:\Портал\Портал сдача в аренду строительнойтехники\frontend && npm run dev"
timeout /t 5 /nobreak >nul

echo [4/4] Запуск Cloudflare Tunnel (глобальный доступ)...
start "VERA-Tunnel" cmd /k "cd /d e:\Портал\Портал сдача в аренду строительнойтехники && .\cloudflared.exe tunnel --url http://localhost:3000"

echo.
echo ============================================
echo   Все сервисы запущены!
echo ============================================
echo.
echo   Локальный доступ:  http://localhost:3000
echo   Сеть (LAN):        http://192.168.18.43:3000
echo.
echo   Глобальная ссылка появится в окне "VERA-Tunnel"
echo   через 10-15 секунд (вида https://xxx.trycloudflare.com)
echo.
echo   Тестовый вход:
echo     Email:    admin@vera-rent.com
echo     Пароль:   admin123
echo.
echo ============================================
pause
