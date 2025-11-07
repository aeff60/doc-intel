# 📄 DocumentFlow - ระบบจัดการเอกสารอัจฉริยะ

ระบบวิเคราะห์เอกสารด้วย AI ที่สามารถดึงชื่อสินค้าจากเอกสาร แก้ไข และลบได้อย่างง่ายดาย

## 🚀 การติดตั้งและใช้งาน

### ขั้นตอนที่ 1: สร้าง Virtual Environment

```bash
# สร้าง virtual environment ใหม่
python -m venv env

# เปิดใช้งาน virtual environment
# บน Windows:
.\env\Scripts\Activate.ps1
# หรือ
.\env\Scripts\activate.bat

# บน macOS/Linux:
source env/bin/activate
```

### ขั้นตอนที่ 2: ติดตั้ง Dependencies

```bash
# ติดตั้งไลบรารี่ที่จำเป็นทั้งหมด
pip install -r requirements.txt
```

### ขั้นตอนที่ 3: สร้างไฟล์ Configuration

สร้างไฟล์ `.env` ในโฟลเดอร์โปรเจกต์ แล้วใส่ข้อมูล Azure API:

```env
# Azure Document Intelligence
DOCUMENTINTELLIGENCE_ENDPOINT=https://your-endpoint.cognitiveservices.azure.com/
DOCUMENTINTELLIGENCE_API_KEY=your-document-intelligence-api-key

# Azure Language Service (สำหรับ NER - ดึงชื่อสินค้า)
LANGUAGE_SERVICE_ENDPOINT=https://your-language-endpoint.cognitiveservices.azure.com/
LANGUAGE_SERVICE_KEY=your-language-service-api-key
```

> 💡 **หมายเหตุ:** หากไม่มี Azure API Key สามารถสมัครฟรีได้ที่ [Azure Portal](https://portal.azure.com)

### ขั้นตอนที่ 4: รันแอปพลิเคชัน

#### วิธีที่ 1: ใช้ Startup Script (แนะนำ)
```bash
# บน Windows (PowerShell):
.\start.ps1

# บน Windows (Command Prompt):
start.bat
```

#### วิธีที่ 2: รันแบบ Manual
```bash
# เปิดใช้งาน virtual environment
.\env\Scripts\Activate.ps1

# รัน Flask server
python main.py
```

### ขั้นตอนที่ 5: เข้าใช้งาน

เปิดเบราว์เซอร์ไปที่: **http://localhost:5000**

> 💡 **Tips**: Startup Script จะช่วยตรวจสอบและติดตั้งทุกอย่างให้อัตโนมัติ!

---

## 🎯 วิธีใช้งาน

### 1. 📤 อัปโหลดเอกสาร
- ลากไฟล์มาวางในพื้นที่อัปโหลด
- หรือคลิก "Click or drag files to upload"
- รองรับไฟล์: **PDF, JPG, PNG, TIFF**

### 2. 👁️ ดูตัวอย่างไฟล์
- ระบบจะแสดงตัวอย่างไฟล์ทันทีหลังอัปโหลด
- สำหรับ PDF: สามารถดูได้ในเบราว์เซอร์
- สำหรับรูปภาพ: แสดงรูปขนาดเต็ม

### 3. ⚙️ เลือกการตั้งค่า
- **Analysis Model**: เลือกโมเดลวิเคราะห์ (Layout, OCR, Invoice, etc.)
- **Output Format**: เลือกรูปแบบผลลัพธ์ (Markdown, Text)

### 4. 🚀 วิเคราะห์เอกสาร
- คลิกปุ่ม "Analyze Document"
- รอระบบประมวลผล (2-10 วินาที)

### 5. 🏷️ ดึงชื่อสินค้า
- คลิกปุ่ม "Extract Products"
- ระบบจะใช้ AI หาชื่อสินค้าในเอกสารอัตโนมัติ

### 6. ✏️ แก้ไข/ลบสินค้า
- **แก้ไข**: คลิกปุ่ม "Edit" → แก้ไขชื่อ → กด "Save"
- **ลบ**: คลิกปุ่ม "Delete" → ยืนยันการลบ

---

## 🛠️ โครงสร้างไฟล์

```
documentflow/
├── app_flask.py              # แอปพลิเคชัน Flask หลัก
├── all-in-one.html           # หน้าเว็บแอปพลิเคชัน (All-in-One)
├── requirements-flask.txt    # รายการไลบรารี่สำหรับ Flask
├── .env                     # การตั้งค่า API Keys (สร้างเอง)
├── .env.example             # ตัวอย่างไฟล์ .env
├── start.ps1               # Startup Script (PowerShell)
├── start.bat               # Startup Script (Command Prompt)
├── launcher.html            # หน้าเลือก Interface
├── documentflow.html        # Interface แบบ Desktop
├── documentflow-mobile.html # Interface แบบ Mobile
└── README.md               # คู่มือการใช้งาน (ไฟล์นี้)
```

---

## 🎨 Features หลัก

### ✅ การวิเคราะห์เอกสาร
- **OCR**: อ่านข้อความจากรูปภาพ
- **Layout Analysis**: วิเคราะห์โครงสร้างเอกสาร
- **Invoice Processing**: ประมวลผลใบแจ้งหนี้
- **Receipt Analysis**: วิเคราะห์ใบเสร็จ

### ✅ การดึงชื่อสินค้า (NER)
- **AI-Powered**: ใช้ Azure Language Service
- **ความแม่นยำสูง**: แสดงคะแนนความมั่นใจ
- **แก้ไขได้**: สามารถแก้ไขชื่อสินค้าที่ตรวจพบ
- **ลบได้**: ลบสินค้าที่ไม่ต้องการ

### ✅ File Preview
- **ตัวอย่างทันที**: ดูไฟล์ก่อนประมวลผล
- **รองรับหลายประเภท**: PDF, รูปภาพ, ไฟล์ข้อความ
- **ข้อมูลไฟล์**: แสดงชื่อ, ขนาด, วันที่

### ✅ UI/UX สวยงาม
- **Responsive Design**: ใช้งานได้ทุกอุปกรณ์
- **DocumentFlow Branding**: ตัวตนองค์กรชัดเจน
- **ใช้งานง่าย**: Interface เข้าใจง่าย
- **Real-time Feedback**: แจ้งสถานะการทำงาน

---

## 🔧 การแก้ปัญหา

### ❌ ไม่สามารถติดตั้ง dependencies ได้
```bash
# อัปเดต pip ให้ใหม่ที่สุด
python -m pip install --upgrade pip

# ติดตั้งใหม่
pip install -r requirements.txt --no-cache-dir
```

### ❌ Error เกี่ยวกับ Azure API
- ตรวจสอบ `.env` file ว่ามี API Key ครบถ้วน
- ตรวจสอบ Endpoint URL ให้ถูกต้อง
- ตรวจสอบ Quota ใน Azure Portal

### ❌ ไฟล์ไม่สามารถอัปโหลดได้
- ตรวจสอบขนาดไฟล์ (ไม่เกิน 50MB)
- ตรวจสอบประเภทไฟล์ (PDF, JPG, PNG, TIFF เท่านั้น)
- ลองใช้เบราว์เซอร์อื่น

### ❌ Flask server ไม่ทำงาน
```bash
# ตรวจสอบว่า Virtual Environment เปิดอยู่
.\env\Scripts\Activate.ps1

# ตรวจสอบ Python version (แนะนำ 3.8+)
python --version

# รันใหม่
python app_flask.py
```

---

## 🌟 API Endpoints

หากต้องการเรียกใช้ API โดยตรง:

```bash
# วิเคราะห์เอกสาร
POST /analyze/document
Content-Type: multipart/form-data
Body: file, model_id, output_content_format

# วิเคราะห์ใบแจ้งหนี้
POST /analyze/invoice  
Content-Type: multipart/form-data
Body: file

# ดึงชื่อสินค้า (NER)
POST /analyze/ner
Content-Type: application/json
Body: {"text": "เนื้อหาที่ต้องการวิเคราะห์"}

# ตรวจสอบสถานะ
GET /api/health
```
