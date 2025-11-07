import os
import io
import uvicorn
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, UploadFile, File, HTTPException, Body, Depends, status
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr
from passlib.context import CryptContext
from jose import JWTError, jwt
import sqlite3
import hashlib
from pathlib import Path
from azure.core.credentials import AzureKeyCredential
from azure.ai.documentintelligence.aio import DocumentIntelligenceClient
from azure.ai.documentintelligence.models import (
    AnalyzeResult,
    DocumentAnalysisFeature
)

# -----------------------------
# Config (ใช้ env ถ้ามี, ไม่มีก็ใช้ค่าที่คุณให้มา)
# -----------------------------
DOCUMENTINTELLIGENCE_ENDPOINT = os.getenv(
    "DOCUMENTINTELLIGENCE_ENDPOINT",
    ""
)
DOCUMENTINTELLIGENCE_API_KEY = os.getenv(
    "DOCUMENTINTELLIGENCE_API_KEY",
    ""
)

if not DOCUMENTINTELLIGENCE_ENDPOINT or not DOCUMENTINTELLIGENCE_API_KEY:
    raise RuntimeError("Missing Azure Document Intelligence endpoint or API key for DocumentFlow")

# -----------------------------
# App & DI Client (singleton)
# -----------------------------
app = FastAPI(title="DocumentFlow API")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

_client: Optional[DocumentIntelligenceClient] = None

async def get_client() -> DocumentIntelligenceClient:
    global _client
    if _client is None:
        _client = DocumentIntelligenceClient(
            endpoint=DOCUMENTINTELLIGENCE_ENDPOINT,
            credential=AzureKeyCredential(DOCUMENTINTELLIGENCE_API_KEY)
        )
    return _client

# -----------------------------
# Utilities: Safe serializations
# -----------------------------
def doc_field_to_python(value: Any) -> Any:
    """
    แปลง DocumentField (หรือโครงสร้างซ้อน) ให้เป็นค่า Python ที่ JSON ได้ง่าย
    """
    # ถ้ามี .value ให้พยายามดึงออกมาก่อน
    val = getattr(value, "value", value)

    # list ของ DocumentField
    if isinstance(val, list):
        return [doc_field_to_python(v) for v in val]

    # dict ของชื่อฟิลด์ -> DocumentField
    if isinstance(val, dict):
        out = {}
        for k, v in val.items():
            out[k] = doc_field_to_python(v)
        return out

    # ถ้าเป็นอ็อบเจ็กต์ฟิลด์ (มี content/value/confidence)
    # พยายามคืนค่า value ก่อน ถ้าไม่มีก็ content
    if hasattr(value, "value") or hasattr(value, "content"):
        base = getattr(value, "value", None)
        if base is None:
            base = getattr(value, "content", None)
        return base

    return val

def extract_documents_struct(result: AnalyzeResult) -> List[Dict[str, Any]]:
    """
    ดึง documents[].fields ออกมาเป็น dict เรียบ ๆ
    """
    out: List[Dict[str, Any]] = []
    for doc in (result.documents or []):
        fields = {}
        if doc.fields:
            for name, field in doc.fields.items():
                fields[name] = doc_field_to_python(field)
        out.append({
            "doc_type": getattr(doc, "doc_type", None),
            "confidence": getattr(doc, "confidence", None),
            "fields": fields
        })
    return out

def extract_tables_struct(result: AnalyzeResult) -> List[Dict[str, Any]]:
    """
    แปลงตารางให้เป็นรูปแบบ rows: List[List[str]] พร้อม metadata
    """
    tables_out: List[Dict[str, Any]] = []
    for t in (result.tables or []):
        rows = [[] for _ in range(t.row_count or 0)]
        for cell in (t.cells or []):
            r = getattr(cell, "row_index", None)
            c = getattr(cell, "column_index", None)
            content = getattr(cell, "content", "")
            if r is not None and 0 <= r < len(rows):
                # ensure fill upto c
                while len(rows[r]) <= c:
                    rows[r].append("")
                rows[r][c] = content
        
        table_data = {
            "row_count": t.row_count,
            "column_count": t.column_count,
            "rows": rows
        }
        
        # เพิ่ม bounding region ถ้ามี
        if hasattr(t, 'bounding_regions') and t.bounding_regions:
            table_data["bounding_regions"] = [
                {
                    "page_number": br.page_number,
                    "polygon": br.polygon
                } for br in t.bounding_regions
            ]
        
        tables_out.append(table_data)
    return tables_out

def extract_paragraphs_struct(result: AnalyzeResult) -> List[Dict[str, Any]]:
    """
    ดึงข้อมูล paragraphs พร้อม bounding regions และ spans
    """
    paragraphs_out: List[Dict[str, Any]] = []
    for para in (result.paragraphs or []):
        para_data = {
            "content": getattr(para, "content", ""),
            "role": getattr(para, "role", None)
        }
        
        # เพิ่ม bounding regions
        if hasattr(para, 'bounding_regions') and para.bounding_regions:
            para_data["bounding_regions"] = [
                {
                    "page_number": br.page_number,
                    "polygon": br.polygon
                } for br in para.bounding_regions
            ]
        
        # เพิ่ม spans
        if hasattr(para, 'spans') and para.spans:
            para_data["spans"] = [
                {
                    "offset": span.offset,
                    "length": span.length
                } for span in para.spans
            ]
        
        paragraphs_out.append(para_data)
    return paragraphs_out

def extract_pages_struct(result: AnalyzeResult) -> List[Dict[str, Any]]:
    """
    ดึงข้อมูลแต่ละหน้าพร้อม lines, words, และ selection marks
    """
    pages_out: List[Dict[str, Any]] = []
    for page in (result.pages or []):
        page_data = {
            "page_number": getattr(page, "page_number", None),
            "width": getattr(page, "width", None),
            "height": getattr(page, "height", None),
            "unit": getattr(page, "unit", None),
            "angle": getattr(page, "angle", None)
        }
        
        # Lines
        if hasattr(page, 'lines') and page.lines:
            page_data["lines"] = [
                {
                    "content": line.content,
                    "polygon": line.polygon,
                    "spans": [{"offset": span.offset, "length": span.length} for span in (line.spans or [])]
                } for line in page.lines
            ]
        
        # Words
        if hasattr(page, 'words') and page.words:
            page_data["words"] = [
                {
                    "content": word.content,
                    "polygon": word.polygon,
                    "confidence": getattr(word, "confidence", None),
                    "span": {"offset": word.span.offset, "length": word.span.length} if word.span else None
                } for word in page.words
            ]
        
        # Selection marks
        if hasattr(page, 'selection_marks') and page.selection_marks:
            page_data["selection_marks"] = [
                {
                    "state": mark.state,
                    "polygon": mark.polygon,
                    "confidence": getattr(mark, "confidence", None),
                    "span": {"offset": mark.span.offset, "length": mark.span.length} if mark.span else None
                } for mark in page.selection_marks
            ]
        
        pages_out.append(page_data)
    return pages_out

def summarize_invoice_fields(documents: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    ดึงฟิลด์ยอดนิยมของ prebuilt-invoice ออกมาแบบอ่านง่าย
    """
    if not documents:
        return {}

    f = documents[0].get("fields", {})
    # ฟิลด์ที่มักมีใน invoice
    return {
        "VendorName": f.get("VendorName"),
        "CustomerName": f.get("CustomerName"),
        "InvoiceId": f.get("InvoiceId"),
        "InvoiceDate": f.get("InvoiceDate"),
        "DueDate": f.get("DueDate"),
        "BillingAddress": f.get("BillingAddress"),
        "ShippingAddress": f.get("ShippingAddress"),
        "PurchaseOrder": f.get("PurchaseOrder"),
        "SubTotal": f.get("SubTotal"),
        "TotalTax": f.get("TotalTax"),
        "InvoiceTotal": f.get("InvoiceTotal"),
        "Items": f.get("Items"),
    }

# -----------------------------
# Schemas
# -----------------------------
class AnalyzeUrlRequest(BaseModel):
    url: str
    model_id: str = "prebuilt-read"
    output_content_format: Optional[str] = "markdown"
    query_fields: Optional[List[str]] = None  # ใช้กับ prebuilt-document/layout เมื่ออยาก query ฟิลด์เฉพาะ

# -----------------------------
# Endpoints
# -----------------------------
@app.post("/analyze/document")
async def analyze_document(
    file: UploadFile = File(...),
    model_id: str = "prebuilt-layout",
    output_content_format: Optional[str] = "markdown",
    use_query_fields: bool = False,
    query_fields: Optional[List[str]] = None
):
    """
    วิเคราะห์เอกสารทั่วไปด้วย prebuilt ต่าง ๆ (ค่าเริ่มต้น prebuilt-layout)
    
    Available models:
    - prebuilt-layout: Full layout analysis with polygons, bounding boxes, tables, paragraphs
    - prebuilt-read: Basic OCR and text extraction only
    - prebuilt-invoice: Invoice analysis
    - prebuilt-receipt: Receipt analysis
    - prebuilt-businessCard: Business card analysis
    - prebuilt-idDocument: ID document analysis
    """
    try:
        client = await get_client()
        content = await file.read()
        features = [DocumentAnalysisFeature.QUERY_FIELDS] if use_query_fields else None

        poller = await client.begin_analyze_document(
            model_id=model_id,
            body=io.BytesIO(content),
            output_content_format=output_content_format,
            query_fields=query_fields,
            features=features
        )
        result: AnalyzeResult = await poller.result()

        response = {
            "model_id": model_id,
            "content_format": output_content_format,
            "content": getattr(result, "content", None),
            "documents": extract_documents_struct(result),
            "tables": extract_tables_struct(result),
            "paragraphs": extract_paragraphs_struct(result),
            "pages": extract_pages_struct(result),
            "pages_count": len(result.pages or []),
        }
        return JSONResponse(response)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/analyze/invoice")
async def analyze_invoice(
    file: UploadFile = File(...)
):
    """
    วิเคราะห์ใบแจ้งหนี้ด้วย prebuilt-invoice และสรุปฟิลด์สำคัญ
    """
    try:
        client = await get_client()
        content = await file.read()

        poller = await client.begin_analyze_document(
            model_id="prebuilt-invoice",
            body=io.BytesIO(content)
        )
        result: AnalyzeResult = await poller.result()

        docs = extract_documents_struct(result)
        summary = summarize_invoice_fields(docs)

        response = {
            "model_id": "prebuilt-invoice",
            "documents": docs,
            "invoice_summary": summary,
            "tables": extract_tables_struct(result),
            "paragraphs": extract_paragraphs_struct(result),
            "pages": extract_pages_struct(result),
            "pages_count": len(result.pages or []),
        }
        return JSONResponse(response)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/analyze/url")
async def analyze_from_url(req: AnalyzeUrlRequest):
    """
    วิเคราะห์เอกสารจาก URL (สาธารณะ)
    """
    try:
        client = await get_client()
        features = [DocumentAnalysisFeature.QUERY_FIELDS] if req.query_fields else None

        poller = await client.begin_analyze_document(
            model_id=req.model_id,
            body={"urlSource": req.url},
            output_content_format=req.output_content_format,
            query_fields=req.query_fields,
            features=features
        )
        result: AnalyzeResult = await poller.result()

        response = {
            "model_id": req.model_id,
            "content_format": req.output_content_format,
            "content": getattr(result, "content", None),
            "documents": extract_documents_struct(result),
            "tables": extract_tables_struct(result),
            "paragraphs": extract_paragraphs_struct(result),
            "pages": extract_pages_struct(result),
            "pages_count": len(result.pages or []),
        }
        return JSONResponse(response)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/")
async def root():
    return FileResponse('static/index.html')

@app.get("/api/health")
async def health():
    return {"ok": True, "service": "DocumentFlow API — Smart Document Management"}


if __name__ == "__main__":
    # uvicorn main:app --reload --host 0.0.0.0 --port 8001
    uvicorn.run("main:app", host="0.0.0.0", port=5000, reload=True)
