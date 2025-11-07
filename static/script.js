// DOM Elements
const tabButtons = document.querySelectorAll('.tab-btn');
const tabContents = document.querySelectorAll('.tab-content');
const loading = document.getElementById('loading');
const results = document.getElementById('results');
const error = document.getElementById('error');
const resultsContent = document.getElementById('results-content');
const errorMessage = document.getElementById('error-message');

// API Base URL
const API_BASE = window.location.origin;

// -----------------------------
// Tab switching
// -----------------------------
function switchTab(targetTab) {
    tabButtons.forEach(btn => {
        btn.classList.toggle('active', btn.dataset.tab === targetTab);
    });
    tabContents.forEach(content => {
        content.classList.toggle('active', content.id === `tab-${targetTab}`);
    });
    hideResults();
    hideError();
}

// -----------------------------
// UI Handling
// -----------------------------
function showLoading() {
    loading.classList.remove('hidden');
    hideResults();
    hideError();
}

function hideLoading() {
    loading.classList.add('hidden');
}

function showResults(data) {
    hideLoading();
    hideError();
    results.classList.remove('hidden');
    displayResults(data);
}

function showError(msg) {
    hideLoading();
    hideResults();
    error.classList.remove('hidden');
    errorMessage.textContent = msg;
}

function hideResults() {
    results.classList.add('hidden');
}

function hideError() {
    error.classList.add('hidden');
}

// -----------------------------
// Display results
// -----------------------------
function displayResults(data) {
    let html = '';

    html += `
        <div class="results-section">
            <h4>ข้อมูลทั่วไป</h4>
            <div class="stats-grid">
                <div class="stat-item"><div class="label">โมเดล</div><div class="value">${data.model_id || 'N/A'}</div></div>
                <div class="stat-item"><div class="label">จำนวนหน้า</div><div class="value">${data.pages_count || 0}</div></div>
                <div class="stat-item"><div class="label">ตาราง</div><div class="value">${data.tables ? data.tables.length : 0}</div></div>
                <div class="stat-item"><div class="label">ย่อหน้า</div><div class="value">${data.paragraphs ? data.paragraphs.length : 0}</div></div>
            </div>
        </div>
    `;

    if (data.content || data.pages) html += createDocumentPreview(data);

    if (data.invoice_summary) {
        html += `
            <div class="results-section">
                <h4>สรุปใบแจ้งหนี้</h4>
                <div class="stats-grid">
        `;
        const invoice = data.invoice_summary;
        if (invoice.VendorName) html += `<div class="stat-item"><div class="label">ผู้ขาย</div><div class="value">${invoice.VendorName}</div></div>`;
        if (invoice.CustomerName) html += `<div class="stat-item"><div class="label">ลูกค้า</div><div class="value">${invoice.CustomerName}</div></div>`;
        if (invoice.InvoiceId) html += `<div class="stat-item"><div class="label">เลขที่ใบแจ้งหนี้</div><div class="value">${invoice.InvoiceId}</div></div>`;
        if (invoice.InvoiceTotal) html += `<div class="stat-item"><div class="label">ยอดรวม</div><div class="value">${invoice.InvoiceTotal}</div></div>`;
        html += `</div></div>`;
    }

    html += `
        <div class="results-section">
            <h4>ข้อมูล JSON แบบเต็ม</h4>
            <div class="json-preview">${JSON.stringify(data, null, 2)}</div>
        </div>
    `;

    resultsContent.innerHTML = html;
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// -----------------------------
// Document Preview
// -----------------------------
function createDocumentPreview(data) {
    const previewId = `preview-${Date.now()}`;
    let html = `
        <div class="results-section">
            <div class="document-preview" id="${previewId}">
                <div class="document-preview-header">
                    <h4>📄 ตัวอย่างเอกสาร</h4>
                    <div class="preview-controls">
                        <button class="preview-mode-btn active" onclick="switchPreviewMode('${previewId}', 'formatted')">📖 Formatted</button>
                        <button class="preview-mode-btn" onclick="switchPreviewMode('${previewId}', 'raw')">🔤 Raw Text</button>
                    </div>
                </div>
                <div class="document-pages">
    `;

    if (data.pages && data.pages.length > 0) {
        data.pages.forEach((page, index) => html += createPagePreview(page, index + 1, data));
    } else if (data.content) {
        html += `
            <div class="document-page">
                <div class="page-header"><span>📄 เนื้อหาเอกสาร</span><span>${data.content_format || 'text'}</span></div>
                <div class="page-content formatted-mode">${formatContent(data.content, data.content_format)}</div>
            </div>
        `;
    }

    html += `</div></div></div>`;
    if (data.tables && data.tables.length > 0) html += createTablesSection(data.tables);
    return html;
}

function createPagePreview(page, pageNumber, data) {
    const pageContent = extractPageContent(page, data.paragraphs);
    const pageSize = page.width && page.height ? `${Math.round(page.width)} × ${Math.round(page.height)} ${page.unit || 'px'}` : 'ไม่ทราบขนาด';
    return `
        <div class="document-page">
            <div class="page-header"><span>📄 หน้า ${pageNumber}</span><span>📏 ${pageSize}</span></div>
            <div class="page-content formatted-mode">${pageContent || '<div class="no-content-message">ไม่มีเนื้อหาข้อความในหน้านี้</div>'}</div>
        </div>
    `;
}

function extractPageContent(page, allParagraphs) {
    let content = '';
    if (page.lines && page.lines.length > 0) {
        content = formatContent(page.lines.map(l => l.content).join('\n'), 'text');
    } else if (allParagraphs) {
        const paras = allParagraphs.filter(p => p.bounding_regions && p.bounding_regions.some(r => r.page_number === page.page_number));
        if (paras.length > 0) content = formatContent(paras.map(p => p.content).join('\n\n'), 'text');
    }
    return content;
}

function formatContent(content, format) {
    if (!content) return '';
    if (format === 'markdown') return formatMarkdown(content);
    if (format === 'html') return content;
    return content.split('\n').map(line => {
        line = escapeHtml(line.trim());
        if (line.length > 0) {
            if (line.match(/^[A-ZÀ-ž\s\d\.\-\(\)]{5,}$/) || line.match(/^\d+\.?\s*.+/)) return `<h3>${line}</h3>`;
            return `<p>${line}</p>`;
        }
        return '<br>';
    }).join('');
}

function formatMarkdown(markdown) {
    return markdown
        .replace(/^### (.+)/gm, '<h3>$1</h3>')
        .replace(/^## (.+)/gm, '<h2>$1</h2>')
        .replace(/^# (.+)/gm, '<h1>$1</h1>')
        .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
        .replace(/\*(.+?)\*/g, '<em>$1</em>')
        .replace(/^- (.+)/gm, '<li>$1</li>')
        .replace(/(<li>.*<\/li>)/s, '<ul>$1</ul>')
        .replace(/\n\n/g, '</p><p>')
        .replace(/^(.+)$/gm, '<p>$1</p>')
        .replace(/<p><\/p>/g, '');
}

function createTablesSection(tables) {
    if (!tables || tables.length === 0) return '';
    let html = `<div class="results-section"><h4>📊 ตารางที่พบในเอกสาร</h4><div class="page-tables">`;
    tables.forEach((t, i) => {
        html += `<div class="extracted-table"><div class="table-header">ตารางที่ ${i + 1} (${t.row_count}×${t.column_count})</div><div class="table-content"><table>`;
        if (t.rows && t.rows.length > 0) {
            t.rows.forEach((row, ri) => {
                html += '<tr>';
                row.forEach(cell => html += `<${ri === 0 ? 'th' : 'td'}>${escapeHtml(cell || '')}</${ri === 0 ? 'th' : 'td'}>`);
                html += '</tr>';
            });
        }
        html += '</table></div></div>';
    });
    html += '</div></div>';
    return html;
}

function switchPreviewMode(previewId, mode) {
    const preview = document.getElementById(previewId);
    if (!preview) return;
    const buttons = preview.querySelectorAll('.preview-mode-btn');
    buttons.forEach(btn => btn.classList.toggle('active', btn.textContent.includes(mode === 'formatted' ? 'Formatted' : 'Raw')));
    preview.querySelectorAll('.page-content').forEach(c => c.className = `page-content ${mode}-mode`);
}

// -----------------------------
// API Helper
// -----------------------------
async function callAPI(endpoint, body) {
    const response = await fetch(`${API_BASE}${endpoint}`, { method: 'POST', body });
    if (!response.ok) throw new Error(`API Error: ${response.status} ${response.statusText}`);
    return await response.json();
}

// -----------------------------
// Document Analysis
// -----------------------------
async function analyzeDocument(e) {
    e.preventDefault();
    const file = document.getElementById('file-document').files[0];
    if (!file) return showError('กรุณาเลือกไฟล์เอกสาร');

    const formData = new FormData();
    formData.append('file', file);
    formData.append('model_id', document.getElementById('model-document').value);
    formData.append('output_content_format', document.getElementById('format-document').value);

    showLoading();
    try { showResults(await callAPI('/analyze/document', formData)); }
    catch (err) { showError(err.message); }
}

// -----------------------------
// Invoice Analysis
// -----------------------------
async function analyzeInvoice(e) {
    e.preventDefault();
    const file = document.getElementById('file-invoice').files[0];
    if (!file) return showError('กรุณาเลือกไฟล์ใบแจ้งหนี้');
    const formData = new FormData(); formData.append('file', file);
    showLoading();
    try { showResults(await callAPI('/analyze/invoice', formData)); }
    catch (err) { showError(err.message); }
}

// -----------------------------
// URL Analysis
// -----------------------------
async function analyzeUrl(e) {
    e.preventDefault();
    const url = document.getElementById('url-input').value;
    if (!url) return showError('กรุณาใส่ URL ของไฟล์');
    const body = JSON.stringify({
        url: url,
        model_id: document.getElementById('model-url').value,
        output_content_format: 'markdown'
    });
    showLoading();
    try {
        const res = await fetch(`${API_BASE}/analyze/url`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body });
        if (!res.ok) throw new Error(`API Error: ${res.status}`);
        showResults(await res.json());
    } catch (err) {
        showError(err.message);
    }
}

// -----------------------------
// NER Analysis (New)
// -----------------------------
async function analyzeNER(e) {
    e.preventDefault();

    const inputType = document.getElementById('ner-input-type').value;
    const text = document.getElementById('ner-text').value.trim();
    const file = document.getElementById('ner-file').files[0];

    let body;
    let headers = {};

    if (inputType === 'text') {
        if (!text) return showError('กรุณาใส่ข้อความที่จะวิเคราะห์');
        body = JSON.stringify({ text });
        headers['Content-Type'] = 'application/json';
    } else {
        if (!file) return showError('กรุณาเลือกไฟล์ข้อความ (.txt)');
        body = new FormData(); body.append('file', file);
    }

    showLoading();
    try {
        const res = await fetch(`${API_BASE}/analyze/ner`, { method: 'POST', headers, body });
        if (!res.ok) throw new Error(`API Error: ${res.status}`);
        const result = await res.json();

        hideLoading();
        results.classList.remove('hidden');

        let html = `<div class="results-section"><h4>🎯 ชื่อสินค้าที่พบ</h4>`;
        if (result.product_entities && result.product_entities.length > 0) {
            html += `<ul>`;
            result.product_entities.forEach(p => {
                html += `<li><strong>${escapeHtml(p.text)}</strong> <small>(${(p.confidence_score * 100).toFixed(1)}%)</small></li>`;
            });
            html += `</ul>`;
        } else {
            html += `<p>ไม่พบชื่อสินค้าในข้อความนี้</p>`;
        }

        html += `</div><div class="results-section"><h4>📋 Entity ทั้งหมด</h4><pre class="json-preview">${JSON.stringify(result.all_entities, null, 2)}</pre></div>`;
        resultsContent.innerHTML = html;
    } catch (err) {
        showError(`เกิดข้อผิดพลาด: ${err.message}`);
    }
}

// -----------------------------
// Event Listeners
// -----------------------------
document.addEventListener('DOMContentLoaded', function() {
    tabButtons.forEach(btn => btn.addEventListener('click', () => switchTab(btn.dataset.tab)));
    document.getElementById('form-document').addEventListener('submit', analyzeDocument);
    document.getElementById('form-invoice').addEventListener('submit', analyzeInvoice);
    document.getElementById('form-url').addEventListener('submit', analyzeUrl);

    // 🔹 เพิ่ม event ของ NER
    const nerForm = document.getElementById('form-ner');
    if (nerForm) nerForm.addEventListener('submit', analyzeNER);

    const inputTypeSelect = document.getElementById('ner-input-type');
    if (inputTypeSelect) {
        inputTypeSelect.addEventListener('change', function() {
            const isText = this.value === 'text';
            document.getElementById('ner-text-group').classList.toggle('hidden', !isText);
            document.getElementById('ner-file-group').classList.toggle('hidden', isText);
        });
    }

    switchTab('document');
});

// -----------------------------
// File Size Validation
// -----------------------------
['file-document', 'file-invoice'].forEach(id => {
    const input = document.getElementById(id);
    if (!input) return;
    input.addEventListener('change', e => {
        const f = e.target.files[0];
        if (f && f.size > 50 * 1024 * 1024) {
            showError('ไฟล์มีขนาดใหญ่เกินไป (สูงสุด 50MB)');
            e.target.value = '';
        }
    });
});
