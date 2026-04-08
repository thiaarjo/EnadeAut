// ==========================================
//  ENADE Extractor Pro - Frontend Logic
// ==========================================

const API_BASE = '';

// State
let provaFiles = [];
let padraoFiles = [];

// DOM refs
const inputProvas = document.getElementById('input-provas');
const inputPadroes = document.getElementById('input-padroes');
const dropzoneProvas = document.getElementById('dropzone-provas');
const dropzonePadroes = document.getElementById('dropzone-padroes');
const listProvas = document.getElementById('list-provas');
const listPadroes = document.getElementById('list-padroes');
const btnProcessar = document.getElementById('btn-processar');
const consoleBody = document.getElementById('console-body');
const dbTbody = document.getElementById('db-tbody');

// ---- Upload Zones ----
function setupDropzone(dropzone, inputEl, fileList, listEl, type) {
    dropzone.addEventListener('click', () => inputEl.click());

    dropzone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropzone.classList.add('drag-over');
    });

    dropzone.addEventListener('dragleave', () => {
        dropzone.classList.remove('drag-over');
    });

    dropzone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropzone.classList.remove('drag-over');
        const files = Array.from(e.dataTransfer.files).filter(f => f.type === 'application/pdf');
        if (type === 'provas') {
            provaFiles = [...provaFiles, ...files];
            renderFileList(provaFiles, listEl, 'provas');
        } else {
            padraoFiles = [...padraoFiles, ...files];
            renderFileList(padraoFiles, listEl, 'padroes');
        }
        updateDropzoneState(dropzone, type === 'provas' ? provaFiles : padraoFiles);
        updateButtonState();
    });

    inputEl.addEventListener('change', () => {
        const files = Array.from(inputEl.files);
        if (type === 'provas') {
            provaFiles = [...provaFiles, ...files];
            renderFileList(provaFiles, listEl, 'provas');
        } else {
            padraoFiles = [...padraoFiles, ...files];
            renderFileList(padraoFiles, listEl, 'padroes');
        }
        updateDropzoneState(dropzone, type === 'provas' ? provaFiles : padraoFiles);
        updateButtonState();
    });
}

function renderFileList(files, listEl, type) {
    listEl.innerHTML = '';
    files.forEach((f, i) => {
        const item = document.createElement('div');
        item.className = 'file-item';
        item.innerHTML = `
            <span class="file-name" title="${f.name}">${f.name}</span>
            <button class="file-remove" data-idx="${i}" data-type="${type}">&times;</button>
        `;
        listEl.appendChild(item);
    });

    // Remove buttons
    listEl.querySelectorAll('.file-remove').forEach(btn => {
        btn.addEventListener('click', (e) => {
            e.stopPropagation();
            const idx = parseInt(btn.dataset.idx);
            const t = btn.dataset.type;
            if (t === 'provas') {
                provaFiles.splice(idx, 1);
                renderFileList(provaFiles, listProvas, 'provas');
                updateDropzoneState(dropzoneProvas, provaFiles);
            } else {
                padraoFiles.splice(idx, 1);
                renderFileList(padraoFiles, listPadroes, 'padroes');
                updateDropzoneState(dropzonePadroes, padraoFiles);
            }
            updateButtonState();
        });
    });
}

function updateDropzoneState(dropzone, files) {
    if (files.length > 0) {
        dropzone.classList.add('has-files');
    } else {
        dropzone.classList.remove('has-files');
    }
}

function updateButtonState() {
    btnProcessar.disabled = provaFiles.length === 0 && padraoFiles.length === 0;
}

// ---- Console ----
function logMessage(text, level = '') {
    const ts = new Date().toLocaleTimeString('pt-BR');
    const p = document.createElement('p');
    p.className = `log-line ${level}`;
    p.textContent = `[${ts}] ${text}`;
    consoleBody.appendChild(p);
    consoleBody.scrollTop = consoleBody.scrollHeight;
}

// ---- Modal ----
const modalOverlay = document.getElementById('modal-overlay');
const modalCancel = document.getElementById('modal-cancel');
const modalConfirm = document.getElementById('modal-confirm');

function showModal() {
    const curso = document.getElementById('select-curso').value;
    const ano = document.getElementById('input-ano').value;

    document.getElementById('modal-curso').textContent = curso;
    document.getElementById('modal-ano').textContent = ano;
    document.getElementById('modal-provas').textContent = provaFiles.length > 0
        ? provaFiles.map(f => f.name).join(', ')
        : 'Nenhuma';
    document.getElementById('modal-gabaritos').textContent = padraoFiles.length > 0
        ? padraoFiles.map(f => f.name).join(', ')
        : 'Nenhum';

    modalOverlay.classList.remove('hidden');
}

function hideModal() {
    modalOverlay.classList.add('hidden');
}

// Botão principal → abre o modal
btnProcessar.addEventListener('click', () => {
    showModal();
});

modalCancel.addEventListener('click', () => {
    hideModal();
});

modalOverlay.addEventListener('click', (e) => {
    if (e.target === modalOverlay) hideModal();
});

// Confirmar no modal → processa de verdade
modalConfirm.addEventListener('click', async () => {
    hideModal();

    btnProcessar.disabled = true;
    btnProcessar.classList.add('processing');
    btnProcessar.innerHTML = '<span class="btn-icon"><svg class="spinner" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="12" y1="2" x2="12" y2="6"></line><line x1="12" y1="18" x2="12" y2="22"></line><line x1="4.93" y1="4.93" x2="7.76" y2="7.76"></line><line x1="16.24" y1="16.24" x2="19.07" y2="19.07"></line><line x1="2" y1="12" x2="6" y2="12"></line><line x1="18" y1="12" x2="22" y2="12"></line><line x1="4.93" y1="19.07" x2="7.76" y2="16.24"></line><line x1="16.24" y1="7.76" x2="19.07" y2="4.93"></line></svg></span> Processando...';

    const curso = document.getElementById('select-curso').value;
    const ano = document.getElementById('input-ano').value;

    logMessage(`Iniciando extração — Curso: ${curso}, Ano: ${ano}`, 'info');

    const formData = new FormData();
    provaFiles.forEach(f => formData.append('provas', f));
    padraoFiles.forEach(f => formData.append('padroes', f));
    formData.append('curso', curso);
    formData.append('ano', ano);

    try {
        const res = await fetch(`${API_BASE}/api/processar`, {
            method: 'POST',
            body: formData
        });

        const data = await res.json();

        if (res.ok) {
            logMessage(`Sucesso! ${data.total_questoes} questões objetivas extraídas e salvas!`, 'success');
            if (data.logs) {
                data.logs.forEach(l => logMessage(l.text, l.level));
            }
        } else {
            logMessage(`Erro: ${data.detail || 'Falha desconhecida'}`, 'error');
        }
    } catch (err) {
        logMessage(`Erro de conexão: ${err.message}`, 'error');
    }

    btnProcessar.classList.remove('processing');
    btnProcessar.innerHTML = '<span class="btn-icon"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"></circle><polygon points="10 8 16 12 10 16 10 8"></polygon></svg></span> Iniciar Extração e Cruzamento';
    btnProcessar.disabled = false;
    updateButtonState();

    // Refresh stats and table
    loadStats();
    loadTable();
});

// ---- Stats ----
async function loadStats() {
    try {
        const res = await fetch(`${API_BASE}/api/stats`);
        const d = await res.json();
        animateNumber('stat-total', d.total || 0);
        animateNumber('stat-pendentes', d.pendentes || 0);
        animateNumber('stat-processadas', d.processadas || 0);
        animateNumber('stat-sem-gabarito', d.sem_gabarito || 0);
    } catch { /* silent */ }
}

function animateNumber(elId, target) {
    const el = document.getElementById(elId);
    const current = parseInt(el.textContent) || 0;
    if (current === target) return;
    const step = target > current ? 1 : -1;
    let val = current;
    const interval = setInterval(() => {
        val += step;
        el.textContent = val;
        if (val === target) clearInterval(interval);
    }, 40);
}

// ---- Table ----
let currentFilter = 'all';

async function loadTable() {
    try {
        const res = await fetch(`${API_BASE}/api/questoes`);
        const data = await res.json();
        renderTable(data.questoes || []);
    } catch { /* silent */ }
}

function renderTable(questoes) {
    dbTbody.innerHTML = '';

    let filtered = questoes;
    if (currentFilter === 'sem_gabarito') {
        filtered = questoes.filter(q => q.status === 'Pendente para IA' && (!q.gabarito_oficial || q.gabarito_oficial === ''));
    } else if (currentFilter !== 'all') {
        filtered = questoes.filter(q => q.status === currentFilter);
    }

    if (filtered.length === 0) {
        dbTbody.innerHTML = '<tr class="empty-row"><td colspan="7">Nenhuma questão encontrada.</td></tr>';
        return;
    }

    filtered.forEach(q => {
        const tr = document.createElement('tr');
        let statusClass = 'pendente';
        if (q.status === 'Processada') statusClass = 'processada';
        if (q.status && q.status.includes('Invalid')) statusClass = 'invalida';

        const enunciado = (q.texto_enunciado || '').substring(0, 120);
        const gabarito = (q.gabarito_oficial || '—').substring(0, 80);

        tr.innerHTML = `
            <td>${q.id}</td>
            <td>${q.curso}</td>
            <td>${q.ano_prova}</td>
            <td>${q.numero_questao || '-'}</td>
            <td class="cell-enunciado" title="${(q.texto_enunciado || '').replace(/"/g, '&quot;')}">${enunciado}…</td>
            <td class="cell-gabarito" title="${(q.gabarito_oficial || '').replace(/"/g, '&quot;')}">${gabarito}</td>
            <td><span class="status-badge ${statusClass}">${q.status}</span></td>
        `;
        dbTbody.appendChild(tr);
    });
}

// Filters
document.querySelectorAll('.filter-btn').forEach(btn => {
    btn.addEventListener('click', () => {
        document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        currentFilter = btn.dataset.filter;
        loadTable();
    });
});

// ---- Init ----
setupDropzone(dropzoneProvas, inputProvas, provaFiles, listProvas, 'provas');
setupDropzone(dropzonePadroes, inputPadroes, padraoFiles, listPadroes, 'padroes');
loadStats();
loadTable();
