import os
import io
from datetime import datetime
from typing import Any, Dict, List, Optional

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from werkzeug.utils import secure_filename
from dotenv import load_dotenv

from azure.core.credentials import AzureKeyCredential
from azure.ai.documentintelligence import DocumentIntelligenceClient
from azure.ai.documentintelligence.models import (
    AnalyzeResult,
    DocumentAnalysisFeature
)
from azure.ai.textanalytics import TextAnalyticsClient

# -----------------------------
# Load environment variables
# -----------------------------
load_dotenv()

DOCUMENTINTELLIGENCE_ENDPOINT = os.getenv("DOCUMENTINTELLIGENCE_ENDPOINT")
DOCUMENTINTELLIGENCE_API_KEY = os.getenv("DOCUMENTINTELLIGENCE_API_KEY")
LANGUAGE_SERVICE_ENDPOINT = os.getenv("LANGUAGE_SERVICE_ENDPOINT")
LANGUAGE_SERVICE_KEY = os.getenv("LANGUAGE_SERVICE_KEY")

if not DOCUMENTINTELLIGENCE_ENDPOINT or not DOCUMENTINTELLIGENCE_API_KEY:
    raise RuntimeError("Missing Azure Document Intelligence endpoint or API key for DocumentFlow")

if not LANGUAGE_SERVICE_ENDPOINT or not LANGUAGE_SERVICE_KEY:
    raise RuntimeError("Missing Azure Language Service endpoint or key for NER")

# -----------------------------
# Flask App Setup
# -----------------------------
app = Flask(__name__, static_folder='static', static_url_path='/static')
CORS(app)

_client: Optional[DocumentIntelligenceClient] = None
_text_client: Optional[TextAnalyticsClient] = None

def get_client() -> DocumentIntelligenceClient:
    global _client
    if _client is None:
        _client = DocumentIntelligenceClient(
            endpoint=DOCUMENTINTELLIGENCE_ENDPOINT,
            credential=AzureKeyCredential(DOCUMENTINTELLIGENCE_API_KEY)
        )
    return _client


def get_text_client() -> TextAnalyticsClient:
    global _text_client
    if _text_client is None:
        _text_client = TextAnalyticsClient(
            endpoint=LANGUAGE_SERVICE_ENDPOINT,
            credential=AzureKeyCredential(LANGUAGE_SERVICE_KEY)
        )
    return _text_client


# -----------------------------
# Utility functions
# -----------------------------
def doc_field_to_python(value: Any) -> Any:
    val = getattr(value, "value", value)

    if isinstance(val, list):
        return [doc_field_to_python(v) for v in val]

    if isinstance(val, dict):
        out = {}
        for k, v in val.items():
            out[k] = doc_field_to_python(v)
        return out

    if hasattr(value, "value") or hasattr(value, "content"):
        base = getattr(value, "value", None)
        if base is None:
            base = getattr(value, "content", None)
        return base

    return val


def extract_documents_struct(result: AnalyzeResult) -> List[Dict[str, Any]]:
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
    tables_out: List[Dict[str, Any]] = []
    for t in (result.tables or []):
        rows = [[] for _ in range(t.row_count or 0)]
        for cell in (t.cells or []):
            r = getattr(cell, "row_index", None)
            c = getattr(cell, "column_index", None)
            content = getattr(cell, "content", "")
            if r is not None and 0 <= r < len(rows):
                while len(rows[r]) <= c:
                    rows[r].append("")
                rows[r][c] = content

        table_data = {
            "row_count": t.row_count,
            "column_count": t.column_count,
            "rows": rows
        }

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
    paragraphs_out: List[Dict[str, Any]] = []
    for para in (result.paragraphs or []):
        para_data = {
            "content": getattr(para, "content", ""),
            "role": getattr(para, "role", None)
        }

        if hasattr(para, 'bounding_regions') and para.bounding_regions:
            para_data["bounding_regions"] = [
                {
                    "page_number": br.page_number,
                    "polygon": br.polygon
                } for br in para.bounding_regions
            ]

        if hasattr(para, 'spans') and para.spans:
            para_data["spans"] = [
                {"offset": span.offset, "length": span.length}
                for span in para.spans
            ]

        paragraphs_out.append(para_data)
    return paragraphs_out


def extract_pages_struct(result: AnalyzeResult) -> List[Dict[str, Any]]:
    pages_out: List[Dict[str, Any]] = []
    for page in (result.pages or []):
        page_data = {
            "page_number": getattr(page, "page_number", None),
            "width": getattr(page, "width", None),
            "height": getattr(page, "height", None),
            "unit": getattr(page, "unit", None),
            "angle": getattr(page, "angle", None)
        }

        if hasattr(page, 'lines') and page.lines:
            page_data["lines"] = [
                {
                    "content": line.content,
                    "polygon": line.polygon,
                    "spans": [{"offset": span.offset, "length": span.length} for span in (line.spans or [])]
                } for line in page.lines
            ]

        if hasattr(page, 'words') and page.words:
            page_data["words"] = [
                {
                    "content": word.content,
                    "polygon": word.polygon,
                    "confidence": getattr(word, "confidence", None),
                    "span": {"offset": word.span.offset, "length": word.span.length} if word.span else None
                } for word in page.words
            ]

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
    if not documents:
        return {}
    f = documents[0].get("fields", {})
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
# Endpoints
# -----------------------------
@app.route("/api/analyze/document", methods=["POST"])
def analyze_document():
    try:
        file = request.files["file"]
        model_id = request.form.get("model_id", "prebuilt-layout")
        output_content_format = request.form.get("output_content_format", "markdown")
        use_query_fields = request.form.get("use_query_fields", "false").lower() == "true"
        query_fields = request.form.getlist("query_fields")

        client = get_client()
        content = file.read()
        features = [DocumentAnalysisFeature.QUERY_FIELDS] if use_query_fields else None

        poller = client.begin_analyze_document(
            model_id=model_id,
            body=io.BytesIO(content),
            output_content_format=output_content_format,
            query_fields=query_fields or None,
            features=features
        )
        result: AnalyzeResult = poller.result()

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
        return jsonify(response)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/analyze/invoice", methods=["POST"])
def analyze_invoice():
    try:
        file = request.files["file"]
        client = get_client()
        content = file.read()

        poller = client.begin_analyze_document(
            model_id="prebuilt-invoice",
            body=io.BytesIO(content)
        )
        result: AnalyzeResult = poller.result()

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
        return jsonify(response)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/analyze/ner", methods=["POST"])
def analyze_ner():
    """
    Extract product names (and other entities) from text using Azure Language Service (NER).
    """
    try:
        text = None

        # รองรับทั้ง text และไฟล์ .txt
        if "file" in request.files:
            file = request.files["file"]
            text = file.read().decode("utf-8", errors="ignore")
        else:
            data = request.get_json()
            text = data.get("text", "")

        if not text:
            return jsonify({"error": "No text provided"}), 400

        client = get_text_client()
        response = client.recognize_entities([text])
        result = response[0]

        products = [
            {
                "text": e.text,
                "category": e.category,
                "confidence_score": e.confidence_score,
                "offset": e.offset,
                "length": e.length
            }
            for e in result.entities if e.category.lower() == "product"
        ]

        return jsonify({
            "product_entities": products,
            "all_entities": [
                {
                    "text": e.text,
                    "category": e.category,
                    "confidence_score": e.confidence_score
                } for e in result.entities
            ]
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/")
def index():
    return send_from_directory('.', "all-in-one.html")

@app.route("/static")
def static_index():
    return send_from_directory(app.static_folder, "index.html")

@app.route("/launcher")
def launcher():
    return send_from_directory('.', "launcher.html")


@app.route("/api/health")
def health():
    return jsonify({"ok": True, "service": "DocumentFlow API — Smart Document Management"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
