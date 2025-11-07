# DocumentFlow Startup Script
# PowerShell version for Windows

Write-Host "========================================" -ForegroundColor Blue
Write-Host "   DocumentFlow - Smart Document AI" -ForegroundColor Blue  
Write-Host "========================================" -ForegroundColor Blue
Write-Host ""

# ตรวจสอบ Python
try {
    $pythonVersion = python --version 2>&1
    Write-Host "✅ Python: $pythonVersion" -ForegroundColor Green
}
catch {
    Write-Host "❌ Error: Python ไม่ได้ถูกติดตั้งหรือไม่อยู่ใน PATH" -ForegroundColor Red
    Write-Host "กรุณาติดตั้ง Python 3.8+ จาก https://www.python.org/downloads/" -ForegroundColor Yellow
    Read-Host "กด Enter เพื่อออก"
    exit 1
}

# ตรวจสอบ Virtual Environment
if (-not (Test-Path "env\Scripts\python.exe")) {
    Write-Host "📦 สร้าง Virtual Environment..." -ForegroundColor Yellow
    python -m venv env
    if ($LASTEXITCODE -ne 0) {
        Write-Host "❌ Error: ไม่สามารถสร้าง Virtual Environment ได้" -ForegroundColor Red
        Read-Host "กด Enter เพื่อออก"
        exit 1
    }
}

# เปิดใช้งาน Virtual Environment
Write-Host "🔧 เปิดใช้งาน Virtual Environment..." -ForegroundColor Yellow
& ".\env\Scripts\Activate.ps1"
if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Error: ไม่สามารถเปิดใช้งาน Virtual Environment ได้" -ForegroundColor Red
    Write-Host "ลอง: Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser" -ForegroundColor Yellow
    Read-Host "กด Enter เพื่อออก"
    exit 1
}

# ตรวจสอบและติดตั้ง Dependencies
if (-not (Test-Path "env\Lib\site-packages\flask")) {
    Write-Host "📥 ติดตั้ง Dependencies..." -ForegroundColor Yellow
    python -m pip install --upgrade pip
    pip install -r requirements-flask.txt
    if ($LASTEXITCODE -ne 0) {
        Write-Host "❌ Error: ไม่สามารถติดตั้ง Dependencies ได้" -ForegroundColor Red
        Write-Host "กรุณาตรวจสอบ requirements-flask.txt และเชื่อมต่อ Internet" -ForegroundColor Yellow
        Read-Host "กด Enter เพื่อออก"
        exit 1
    }
}

# ตรวจสอบไฟล์ .env
if (-not (Test-Path ".env")) {
    Write-Host "⚠️  Warning: ไม่พบไฟล์ .env" -ForegroundColor Yellow
    Write-Host "กรุณาคัดลอก .env.example เป็น .env และใส่ Azure API Keys" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "คำสั่ง: Copy-Item .env.example .env" -ForegroundColor Cyan
    Write-Host ""
    Read-Host "กด Enter เพื่อดำเนินการต่อ"
}

# รันแอปพลิเคชัน
Write-Host "🚀 เริ่มต้น DocumentFlow Server..." -ForegroundColor Green
Write-Host ""
Write-Host "✅ เข้าใช้งานได้ที่: " -NoNewline -ForegroundColor Green
Write-Host "http://localhost:5000" -ForegroundColor Cyan
Write-Host "🔄 กด Ctrl+C เพื่อหยุดการทำงาน" -ForegroundColor Yellow
Write-Host ""

try {
    python app_flask.py
}
catch {
    Write-Host "❌ Error: ไม่สามารถรันแอปพลิเคชันได้" -ForegroundColor Red
}

Write-Host ""
Write-Host "👋 DocumentFlow Server หยุดทำงานแล้ว" -ForegroundColor Blue
Read-Host "กด Enter เพื่อออก"