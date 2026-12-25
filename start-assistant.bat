@echo off
setlocal
cd /d "%~dp0"

echo [1/3] Menjalankan backend FastAPI...
start "WPA Backend" cmd /k "cd /d "%~dp0backend" && .venv\Scripts\activate && python main.py"

timeout /t 4 >nul

echo [2/3] Menjalankan frontend Web App...
start "WPA Frontend" cmd /k "cd /d "%~dp0frontend" && npm run dev"

timeout /t 6 >nul

echo [3/3] Membuka browser...
start http://localhost:5173

echo.
echo Web Personal Assistant berjalan:
echo   - Backend API : http://127.0.0.1:8000/docs
echo   - Web App     : http://localhost:5173
echo Tutup kedua jendela command prompt untuk mematikan layanan.
endlocal
