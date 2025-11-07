@echo off
echo ========================================
echo   DocumentFlow - Smart Document AI
echo ========================================
echo.

REM ตรวจสอบว่ามี Python หรือไม่
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Error: Python ไม่ได้ถูกติดตั้งหรือไม่อยู่ใน PATH
    echo กรุณาติดตั้ง Python 3.8+ จาก https://www.python.org/downloads/
    pause
    exit /b 1
)

REM ตรวจสอบ Virtual Environment
if not exist "env\Scripts\python.exe" (
    echo 📦 สร้าง Virtual Environment...
    python -m venv env
    if %errorlevel% neq 0 (
        echo ❌ Error: ไม่สามารถสร้าง Virtual Environment ได้
        pause
        exit /b 1
    )
)

REM เปิดใช้งาน Virtual Environment
echo 🔧 เปิดใช้งาน Virtual Environment...
call env\Scripts\activate.bat
if %errorlevel% neq 0 (
    echo ❌ Error: ไม่สามารถเปิดใช้งาน Virtual Environment ได้
    pause
    exit /b 1
)

REM ตรวจสอบและติดตั้ง Dependencies
if not exist "env\Lib\site-packages\flask" (
    echo 📥 ติดตั้ง Dependencies...
    pip install --upgrade pip
    pip install -r requirements-flask.txt
    if %errorlevel% neq 0 (
        echo ❌ Error: ไม่สามารถติดตั้ง Dependencies ได้
        echo กรุณาตรวจสอบ requirements-flask.txt และเชื่อมต่อ Internet
        pause
        exit /b 1
    )
)

REM ตรวจสอบไฟล์ .env
if not exist ".env" (
    echo ⚠️  Warning: ไม่พบไฟล์ .env
    echo กรุณาคัดลอก .env.example เป็น .env และใส่ Azure API Keys
    echo.
    echo คำสั่ง: copy .env.example .env
    echo.
    pause
)

REM รันแอปพลิเคชัน
echo 🚀 เริ่มต้น DocumentFlow Server...
echo.
echo ✅ เข้าใช้งานได้ที่: http://localhost:5000
echo 🔄 กด Ctrl+C เพื่อหยุดการทำงาน
echo.
python app_flask.py

echo.
echo 👋 DocumentFlow Server หยุดทำงานแล้ว
pause