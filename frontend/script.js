/**
 * NexusRAG - Unified Intelligence Interface
 */

const API_BASE = '/v1';

// DOM Selectors
const ui = {
    fileInput: document.getElementById('fileInput'),
    uploadArea: document.getElementById('uploadArea'),
    uploadStatus: document.getElementById('uploadStatus'),
    documentsList: document.getElementById('documentsList'),
    chatContainer: document.getElementById('chatContainer'),
    queryInput: document.getElementById('queryInput'),
    queryButton: document.getElementById('queryButton'),
    streamToggle: document.getElementById('streamToggle')
};

// --- Initialization ---
document.addEventListener('DOMContentLoaded', () => {
    setupUpload();
    setupChat();
    refreshDocs();
    
    if (window.marked) {
        marked.setOptions({ breaks: true, gfm: true });
    }
});

// --- Document Management ---
function setupUpload() {
    ui.uploadArea.onclick = () => ui.fileInput.click();
    ui.fileInput.onchange = (e) => startUpload(e.target.files[0]);
    
    // Smooth drag handlers
    ui.uploadArea.ondragover = (e) => { e.preventDefault(); ui.uploadArea.style.borderColor = 'var(--primary)'; };
    ui.uploadArea.ondragleave = () => { ui.uploadArea.style.borderColor = ''; };
    ui.uploadArea.ondrop = (e) => {
        e.preventDefault();
        ui.uploadArea.style.borderColor = '';
        if (e.dataTransfer.files[0]) startUpload(e.dataTransfer.files[0]);
    };
}

async function startUpload(file) {
    if (!file) return;
    ui.uploadStatus.innerHTML = `<span style="color:var(--primary-bright)">• Indexing: ${file.name}...</span>`;
    
    const fd = new FormData();
    fd.append('file', file);
    
    try {
        const res = await fetch(`${API_BASE}/documents`, { method: 'POST', body: fd });
        if (res.ok) {
            ui.uploadStatus.innerHTML = `<span style="color:var(--success)">✓ Successfully indexed</span>`;
            setTimeout(() => ui.uploadStatus.innerHTML = '', 3000);
            refreshDocs();
        } else {
            const data = await res.json();
            ui.uploadStatus.innerHTML = `<span style="color:var(--error)">× ${data.detail || 'Failed'}</span>`;
        }
    } catch (err) {
        ui.uploadStatus.innerHTML = `<span style="color:var(--error)">× Connection failed</span>`;
    }
}

async function refreshDocs() {
    const res = await fetch(`${API_BASE}/documents`);
    const data = await res.json();
    if (data.success) {
        renderDocs(data.documents);
    }
}

function renderDocs(docs) {
    if (!docs.length) {
        ui.documentsList.innerHTML = '<div style="color:var(--text-dim); font-size:0.8rem; text-align:center; padding:1rem;">Empty Library</div>';
        return;
    }
    ui.documentsList.innerHTML = docs.map(doc => `
        <div class="doc-item">
            <div class="doc-info">
                <div class="doc-name" title="${doc.filename}">${esc(doc.filename)}</div>
                <div class="doc-meta">${doc.chunk_count} chunks</div>
            </div>
            <button class="btn-remove" onclick="removeDoc('${doc.document_id}')">×</button>
        </div>
    `).join('');
}

async function removeDoc(id) {
    if (confirm('Permanently remove this knowledge source?')) {
        await fetch(`${API_BASE}/documents/${id}`, { method: 'DELETE' });
        refreshDocs();
    }
}

// --- Chat Core ---
function setupChat() {
    ui.queryInput.onkeydown = (e) => { if (e.key === 'Enter') execQuery(); };
    ui.queryButton.onclick = execQuery;
}

async function execQuery() {
    const q = ui.queryInput.value.trim();
    if (!q || ui.queryButton.disabled) return;
    
    ui.queryInput.value = '';
    createMsg('user', q);
    
    ui.queryButton.disabled = true;
    const streamMode = ui.streamToggle.checked;
    
    try {
        if (streamMode) {
            await streamQuery(q);
        } else {
            await normalQuery(q);
        }
    } catch (e) {
        createMsg('assistant', "System error. Please check your connection.");
    } finally {
        ui.queryButton.disabled = false;
    }
}

async function normalQuery(q) {
    const mid = createMsg('assistant', 'Consulting knowledge base...');
    const res = await fetch(`${API_BASE}/query`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: q, stream: false })
    });
    const d = await res.json();
    updateMsg(mid, d.answer, d.sources, d.confidence);
}

async function streamQuery(q) {
    const mid = createMsg('assistant', 'Thinking...');
    let text = "";
    
    const res = await fetch(`${API_BASE}/query`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: q, stream: true })
    });

    const reader = res.body.getReader();
    const decoder = new TextDecoder();

    while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        
        const chunk = decoder.decode(value);
        const lines = chunk.split('\n');
        
        for (const line of lines) {
            if (line.startsWith('data: ')) {
                const data = JSON.parse(line.substring(6));
                if (data.answer_chunk) {
                    text += data.answer_chunk;
                    updateMsg(mid, text);
                }
                if (data.sources) {
                    updateMsgMeta(mid, data.sources, data.confidence);
                }
            }
        }
    }
}

// --- UI Helpers ---
function createMsg(type, content) {
    const mid = 'msg-' + Date.now();
    const row = document.createElement('div');
    row.className = 'message-width';
    row.innerHTML = `
        <div class="message ${type}" id="${mid}">
            <div class="message-header">${type === 'user' ? 'You' : 'Nexus Assistant'}</div>
            <div class="bubble markdown-content">${renderMd(content)}</div>
            <div class="meta-section"></div>
        </div>
    `;
    ui.chatContainer.appendChild(row);
    scroll();
    return mid;
}

function updateMsg(mid, content, sources, confidence) {
    const el = document.getElementById(mid);
    if (!el) return;
    el.querySelector('.bubble').innerHTML = renderMd(content);
    if (sources) updateMsgMeta(mid, sources, confidence);
    scroll();
}

function updateMsgMeta(mid, sources, confidence) {
    const el = document.getElementById(mid);
    const meta = el.querySelector('.meta-section');
    if (!sources || !sources.length) return;
    
    meta.innerHTML = `
        <div class="sources-container">
            ${sources.map(s => `<div class="source-item">📄 ${esc(s.document_name)}</div>`).join('')}
            ${confidence ? `<div class="confidence-metrics">● Grounding Confidence: ${Math.round(confidence*100)}%</div>` : ''}
        </div>
    `;
}

function renderMd(t) { return marked.parse(t); }
function scroll() { ui.chatContainer.scrollTop = ui.chatContainer.scrollHeight; }
function esc(t) { const d = document.createElement('div'); d.textContent = t; return d.innerHTML; }
