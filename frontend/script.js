/**
 * Company Knowledge RAG - Frontend Logic
 */

// API Base URL
const API_BASE = '/v1';

// State
let documents = [];

// DOM Elements
const fileInput = document.getElementById('fileInput');
const uploadArea = document.getElementById('uploadArea');
const uploadStatus = document.getElementById('uploadStatus');
const documentsList = document.getElementById('documentsList');
const chatContainer = document.getElementById('chatContainer');
const queryInput = document.getElementById('queryInput');
const queryButton = document.getElementById('queryButton');
const streamToggle = document.getElementById('streamToggle');

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    initUploadArea();
    initQueryInput();
    loadDocuments();
    
    // Configure marked options
    if (window.marked) {
        marked.setOptions({
            breaks: true,
            gfm: true
        });
    }
});

// Upload Area
function initUploadArea() {
    uploadArea.addEventListener('click', () => fileInput.click());
    fileInput.addEventListener('change', handleFileSelect);
    
    uploadArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadArea.classList.add('dragover');
    });
    
    uploadArea.addEventListener('dragleave', () => {
        uploadArea.classList.remove('dragover');
    });
    
    uploadArea.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadArea.classList.remove('dragover');
        if (e.dataTransfer.files.length > 0) {
            handleFileUpload(e.dataTransfer.files[0]);
        }
    });
}

function handleFileSelect(e) {
    const file = e.target.files[0];
    if (file) handleFileUpload(file);
}

async function handleFileUpload(file) {
    const allowedTypes = ['.pdf', '.txt', '.text', '.docx', '.md'];
    const fileType = file.name.substring(file.name.lastIndexOf('.')).toLowerCase();
    
    if (!allowedTypes.includes(fileType)) {
        showUploadStatus(`File type ${fileType} not supported`, 'error');
        return;
    }
    
    if (file.size > 50 * 1024 * 1024) {
        showUploadStatus('File too large (Max 50MB)', 'error');
        return;
    }
    
    const formData = new FormData();
    formData.append('file', file);
    
    showUploadStatus('Uploading & Indexing...', 'info');
    
    try {
        const response = await fetch(`${API_BASE}/documents`, {
            method: 'POST',
            body: formData
        });
        
        const data = await response.json();
        
        if (response.ok) {
            showUploadStatus(`Directly indexed: ${file.name}`, 'success');
            loadDocuments();
        } else {
            showUploadStatus(data.detail || 'Upload failed', 'error');
        }
    } catch (error) {
        showUploadStatus('Network error during upload', 'error');
    }
}

function showUploadStatus(message, type) {
    uploadStatus.textContent = message;
    uploadStatus.className = 'upload-status ' + type;
    setTimeout(() => {
        if (type !== 'info') uploadStatus.style.display = 'none';
    }, 5000);
}

// Documents List
async function loadDocuments() {
    try {
        const response = await fetch(`${API_BASE}/documents`);
        const data = await response.json();
        if (data.success) {
            documents = data.documents || [];
            renderDocuments();
        }
    } catch (error) {
        console.error('Error loading documents:', error);
    }
}

function renderDocuments() {
    if (documents.length === 0) {
        documentsList.innerHTML = '<p class="no-documents">No documents found</p>';
        return;
    }
    
    documentsList.innerHTML = documents.map(doc => `
        <div class="document-item">
            <div class="document-info">
                <div class="document-name">${escapeHtml(doc.filename)}</div>
                <div class="document-meta">${doc.chunk_count} chunks • ${formatFileSize(doc.file_size)}</div>
            </div>
            <button class="document-delete" onclick="deleteDocument('${doc.document_id}')">×</button>
        </div>
    `).join('');
}

async function deleteDocument(id) {
    if (!confirm('Permanently delete this document from the knowledge base?')) return;
    try {
        const response = await fetch(`${API_BASE}/documents/${id}`, { method: 'DELETE' });
        if (response.ok) loadDocuments();
    } catch (error) {
        alert('Failed to delete document');
    }
}

// Query Input
function initQueryInput() {
    queryInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            handleQuery();
        }
    });
    queryButton.addEventListener('click', handleQuery);
}

async function handleQuery() {
    const question = queryInput.value.trim();
    if (!question) return;
    
    if (documents.length === 0) {
        addMessage('system', 'Please upload some documents first.');
        return;
    }
    
    addMessage('user', question);
    queryInput.value = '';
    queryButton.disabled = true;
    
    const stream = streamToggle.checked;
    
    if (stream) {
        await handleStreamingQuery(question);
    } else {
        await handleNormalQuery(question);
    }
    
    queryButton.disabled = false;
}

async function handleNormalQuery(question) {
    const loadingId = addLoadingMessage();
    try {
        const response = await fetch(`${API_BASE}/query`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ question, stream: false })
        });
        
        const data = await response.json();
        removeMessage(loadingId);
        
        if (response.ok) {
            addMessage('assistant', data.answer, data.sources, data.confidence);
        } else {
            addMessage('assistant', 'Error: ' + (data.detail || 'Query failed'));
        }
    } catch (error) {
        removeMessage(loadingId);
        addMessage('assistant', 'Network error');
    }
}

async function handleStreamingQuery(question) {
    const messageId = 'msg-' + Date.now();
    addEmptyAssistantMessage(messageId);
    let fullAnswer = "";
    let sourcesAdded = false;

    try {
        const response = await fetch(`${API_BASE}/query`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ question, stream: true })
        });

        const reader = response.body.getReader();
        const decoder = new TextDecoder();

        while (true) {
            const { value, done } = await reader.read();
            if (done) break;
            
            const chunk = decoder.decode(value);
            const lines = chunk.split('\n');
            
            for (const line of lines) {
                if (line.startsWith('data: ')) {
                    try {
                        const data = JSON.parse(line.substring(6));
                        
                        if (data.sources && !sourcesAdded) {
                            updateMessageSources(messageId, data.sources, data.confidence);
                            sourcesAdded = true;
                        }
                        
                        if (data.answer_chunk) {
                            fullAnswer += data.answer_chunk;
                            updateMessageContent(messageId, fullAnswer);
                        }
                        
                        if (data.done) {
                            // Final cleanup if needed
                        }
                    } catch (e) {
                        console.error('Error parsing SSE data:', e);
                    }
                }
            }
        }
    } catch (error) {
        updateMessageContent(messageId, 'Error during streaming: ' + error.message);
    }
}

// Message UI Helpers
function addMessage(type, content, sources = null, confidence = null) {
    const div = document.createElement('div');
    div.className = `chat-message ${type}`;
    
    let html = `<div class="message-content">${renderMarkdown(content)}</div>`;
    
    if (type === 'assistant' && sources) {
        html += renderSources(sources, confidence);
    }
    
    div.innerHTML = html;
    chatContainer.appendChild(div);
    chatContainer.scrollTop = chatContainer.scrollHeight;
}

function addEmptyAssistantMessage(id) {
    const div = document.createElement('div');
    div.className = 'chat-message assistant';
    div.id = id;
    div.innerHTML = `<div class="message-content">...</div><div class="sources-container"></div>`;
    chatContainer.appendChild(div);
    chatContainer.scrollTop = chatContainer.scrollHeight;
}

function updateMessageContent(id, content) {
    const msg = document.getElementById(id);
    if (msg) {
        const contentDiv = msg.querySelector('.message-content');
        contentDiv.innerHTML = renderMarkdown(content);
        chatContainer.scrollTop = chatContainer.scrollHeight;
    }
}

function updateMessageSources(id, sources, confidence) {
    const msg = document.getElementById(id);
    if (msg) {
        const sourcesDiv = msg.querySelector('.sources-container');
        sourcesDiv.innerHTML = renderSources(sources, confidence);
    }
}

function renderMarkdown(text) {
    if (window.marked) {
        return marked.parse(text);
    }
    return text.replace(/\n/g, '<br>');
}

function renderSources(sources, confidence) {
    if (!sources || sources.length === 0) return '';
    
    let html = `<div class="sources">
        <div class="sources-title">Verified Sources</div>
        ${sources.map(s => `
            <div class="source-item">
                <span>${escapeHtml(s.document_name)}</span>
                <span class="source-similarity">${Math.round(s.similarity * 100)}% Match</span>
            </div>
        `).join('')}`;
    
    if (confidence) {
        html += `<div class="confidence">Confidence Score: ${Math.round(confidence * 100)}%</div>`;
    }
    
    html += `</div>`;
    return html;
}

function addLoadingMessage() {
    const id = 'loading-' + Date.now();
    addMessage('assistant loading', '<div class="spinner"></div> Assistant is thinking...', null, null);
    const msgs = chatContainer.querySelectorAll('.chat-message');
    msgs[msgs.length - 1].id = id;
    return id;
}

function removeMessage(id) {
    const el = document.getElementById(id);
    if (el) el.remove();
}

// Utilities
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function formatFileSize(bytes) {
    if (!bytes) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
}
