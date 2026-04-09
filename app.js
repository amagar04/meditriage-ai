/* ============================================================
   MediTriage AI — Frontend Application
   ============================================================ */

const API = {
  patients: () => fetch('/api/patients').then(r => r.json()),
  addPatient: (data) => fetch('/api/patients', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data)
  }).then(r => r.json()),
  admit: (id) => fetch(`/api/patients/${id}/admit`, { method: 'POST' }).then(r => r.json()),
  escalate: (id) => fetch(`/api/patients/${id}/escalate`, { method: 'POST' }).then(r => r.json()),
  stats: () => fetch('/api/stats').then(r => r.json()),
};

let selectedId = null;
let patientsCache = [];

// ── Clock ──────────────────────────────────────────────
function updateClock() {
  const now = new Date();
  document.getElementById('clock').textContent = now.toLocaleTimeString('en-IN', {
    hour: '2-digit', minute: '2-digit', second: '2-digit'
  });
  document.getElementById('dateline').textContent = now.toLocaleDateString('en-IN', {
    weekday: 'short', day: 'numeric', month: 'short', year: 'numeric'
  });
}
setInterval(updateClock, 1000);
updateClock();

// ── Alert ──────────────────────────────────────────────
function showAlert(msg, type = 'success') {
  const el = document.getElementById('alert-banner');
  el.textContent = '▸ ' + msg;
  el.className = `alert-banner ${type}`;
  setTimeout(() => { el.className = 'alert-banner hidden'; }, 4000);
}

// ── Stats ──────────────────────────────────────────────
async function refreshStats() {
  const s = await API.stats();
  document.getElementById('stat-waiting').textContent = s.waiting;
  document.getElementById('stat-critical').textContent = s.critical;
  document.getElementById('stat-avg').textContent = s.avg_wait_minutes + 'm';
  document.getElementById('stat-admitted').textContent = s.admitted;
}

// ── Queue ──────────────────────────────────────────────
async function refreshQueue() {
  const patients = await API.patients();
  patientsCache = patients;
  document.getElementById('queue-count').textContent = `${patients.length} patient${patients.length !== 1 ? 's' : ''}`;

  const list = document.getElementById('queue-list');
  if (patients.length === 0) {
    list.innerHTML = '<div class="queue-skeleton">No patients waiting</div>';
    return;
  }

  list.innerHTML = patients.map(p => {
    const pc = Math.min(4, p.priority);
    const isActive = p.id === selectedId ? 'active' : '';
    return `
      <div class="patient-row p${pc} ${isActive}" onclick="selectPatient('${p.id}')">
        <div class="priority-badge">${p.priority_label}</div>
        <div class="pt-info">
          <div class="pt-name">${escHtml(p.name)}</div>
          <div class="pt-complaint">${escHtml(p.chief_complaint)}</div>
        </div>
        <div class="pt-time">${p.arrival_minutes_ago}m</div>
      </div>`;
  }).join('');
}

// ── Patient Detail ─────────────────────────────────────
function selectPatient(id) {
  selectedId = id;
  // Refresh active state in queue
  document.querySelectorAll('.patient-row').forEach(r => {
    r.classList.toggle('active', r.onclick?.toString().includes(id));
  });
  const p = patientsCache.find(x => x.id === id);
  if (!p) return;
  renderDetail(p);
}

function renderDetail(p) {
  const sevClass = `sev-${Math.min(4, p.priority)}`;
  const vf = p.vital_flags || {};

  const vitals = [
    { key: 'hr',   label: 'Heart Rate',   unit: 'bpm' },
    { key: 'bp',   label: 'Blood Press.', unit: 'mmHg' },
    { key: 'spo2', label: 'SpO2',         unit: '%' },
    { key: 'temp', label: 'Temperature',  unit: '°C' },
    { key: 'rr',   label: 'Resp. Rate',   unit: '/min' },
    { key: 'gcs',  label: 'GCS',          unit: '/15' },
  ];

  const confColor = p.confidence >= 85 ? '#10b981' : p.confidence >= 70 ? '#d97706' : '#e53e3e';

  const tagHtml = (p.tags || []).map(t => {
    const isCrit = ['Critical', 'IMMEDIATE', 'Time-critical', 'Sepsis'].some(k => t.includes(k));
    const isUrg  = ['Urgent', 'Protocol', 'Priority'].some(k => t.includes(k));
    const cls = isCrit ? 'critical' : isUrg ? 'urgent' : '';
    return `<span class="tag ${cls}">${escHtml(t)}</span>`;
  }).join('');

  document.getElementById('detail-panel').innerHTML = `
    <div class="detail-content">
      <div class="detail-header">
        <div>
          <div class="detail-name">${escHtml(p.name)}</div>
          <div class="detail-meta">${p.age}y ${p.gender === 'M' ? 'Male' : p.gender === 'F' ? 'Female' : 'Patient'} · Arrived ${p.arrival_minutes_ago} min ago</div>
          <div class="detail-pid">ID: ${p.id} · ${p.priority_label} — ${p.severity}</div>
        </div>
        <span class="severity-pill ${sevClass}">${p.severity.toUpperCase()}</span>
      </div>

      <div class="complaint-box">
        <div class="box-label">Chief Complaint</div>
        <div class="complaint-text">${escHtml(p.chief_complaint)}</div>
      </div>

      <div class="score-row">
        <div class="score-chip">
          <div class="score-val">${p.vital_score}</div>
          <div class="score-name">Vital Score</div>
        </div>
        <div class="score-chip">
          <div class="score-val">${p.symptom_score}</div>
          <div class="score-name">Symptom Score</div>
        </div>
        <div class="score-chip">
          <div class="score-val">${p.total_score}</div>
          <div class="score-name">Total Score</div>
        </div>
      </div>

      <div class="vitals-label">Vital Signs</div>
      <div class="vitals-grid">
        ${vitals.map(v => {
          const info = vf[v.key] || {};
          const val = info.value ?? p[v.key === 'hr' ? 'heart_rate' : v.key === 'bp' ? 'systolic_bp' : v.key === 'temp' ? 'temperature' : v.key === 'rr' ? 'resp_rate' : v.key] ?? '—';
          const status = info.status || 'normal';
          return `
            <div class="vital-card ${status}">
              <div class="vital-status-dot"></div>
              <div class="vital-val">${typeof val === 'number' ? val.toFixed(val % 1 === 0 ? 0 : 1) : val}</div>
              <div class="vital-name">${v.label}</div>
              <div class="vital-unit">${v.unit}</div>
            </div>`;
        }).join('')}
      </div>

      <div class="ai-box">
        <div class="ai-header">
          <div class="ai-dot"></div>
          <span class="ai-label-text">AI Clinical Assessment</span>
        </div>
        <div class="ai-dx">${escHtml(p.diagnosis)}</div>
        <div class="confidence-row">
          <span class="conf-label">Confidence</span>
          <div class="conf-bar-wrap">
            <div class="conf-bar" style="width:${p.confidence}%;background:${confColor}"></div>
          </div>
          <span class="conf-pct">${p.confidence}%</span>
        </div>-
        <div class="ai-reasoning">${escHtml(p.reasoning)}</div>
      </div>

      <div class="tags-row">${tagHtml}</div>

      <div class="action-row">
        <button class="btn-admit" onclick="admitPatient('${p.id}')">Admit to Bay</button>
        <button class="btn-escalate" onclick="escalatePatient('${p.id}')">Escalate Priority</button>
      </div>
    </div>`;
}

// ── Actions ────────────────────────────────────────────
async function admitPatient(id) {
  const p = patientsCache.find(x => x.id === id);
  await API.admit(id);
  selectedId = null;
  document.getElementById('detail-panel').innerHTML = `
    <div class="empty-state">
      <div class="empty-icon">✓</div>
      <div class="empty-title">${p?.name || 'Patient'} admitted</div>
      <div class="empty-sub">Moved to treatment bay</div>
    </div>`;
  showAlert(`${p?.name || id} admitted to treatment bay`, 'success');
  await refreshQueue();
  await refreshStats();
}

async function escalatePatient(id) {
  const updated = await API.escalate(id);
  if (updated.error) { showAlert(updated.error, 'error'); return; }
  const idx = patientsCache.findIndex(x => x.id === id);
  if (idx >= 0) patientsCache[idx] = updated;
  patientsCache.sort((a, b) => a.priority - b.priority || a.arrival_minutes_ago - b.arrival_minutes_ago);
  renderDetail(updated);
  await refreshQueue();
  showAlert(`${updated.name} escalated to ${updated.priority_label}`, 'warning');
}

// ── Register Form ──────────────────────────────────────
async function submitPatient() {
  const name = document.getElementById('f-name').value.trim();
  const age = parseInt(document.getElementById('f-age').value);
  const gender = document.getElementById('f-gender').value;
  const complaint = document.getElementById('f-complaint').value.trim();
  const hr = parseFloat(document.getElementById('f-hr').value);
  const bp = parseFloat(document.getElementById('f-bp').value);
  const spo2 = parseFloat(document.getElementById('f-spo2').value);
  const temp = parseFloat(document.getElementById('f-temp').value);
  const rr = parseFloat(document.getElementById('f-rr').value) || 16;
  const gcs = parseInt(document.getElementById('f-gcs').value) || 15;

  if (!name || !complaint || isNaN(hr) || isNaN(bp) || isNaN(spo2) || isNaN(temp)) {
    showAlert('Please fill in all required fields', 'error');
    return;
  }

  const btn = document.getElementById('triage-btn');
  btn.classList.add('loading');
  btn.textContent = 'Processing...';

  // Show animated bar
  const preview = document.getElementById('confidence-preview');
  const bar = document.getElementById('preview-bar');
  preview.classList.remove('hidden');
  bar.style.width = '0%';
  setTimeout(() => { bar.style.width = '60%'; }, 50);
  setTimeout(() => { bar.style.width = '85%'; }, 400);

  try {
    const patient = await API.addPatient({ name, age, gender, chief_complaint: complaint, heart_rate: hr, systolic_bp: bp, spo2, temperature: temp, resp_rate: rr, gcs });

    bar.style.width = '100%';
    setTimeout(() => { preview.classList.add('hidden'); bar.style.width = '0%'; }, 800);

    if (patient.error) {
      showAlert(patient.error, 'error');
      return;
    }

    // Clear form
    ['f-name','f-age','f-complaint','f-hr','f-bp','f-spo2','f-temp','f-rr','f-gcs'].forEach(id => {
      document.getElementById(id).value = '';
    });

    await refreshQueue();
    await refreshStats();
    selectedId = patient.id;

    // Add to cache and show detail
    patientsCache.unshift(patient);
    renderDetail(patient);

    const sevLabel = patient.severity.toUpperCase();
    showAlert(`${name} triaged → ${patient.priority_label} (${sevLabel}) · ${patient.diagnosis}`,
      patient.priority <= 2 ? 'warning' : 'success');

  } catch (e) {
    showAlert('Error connecting to triage engine', 'error');
  } finally {
    btn.classList.remove('loading');
    btn.innerHTML = '<span class="btn-icon">⬡</span> Run AI Triage';
  }
}

// ── Utilities ──────────────────────────────────────────
function escHtml(str) {
  if (!str) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

// ── Init ───────────────────────────────────────────────
async function init() {
  await Promise.all([refreshQueue(), refreshStats()]);
  // Simulate wait times ticking
  setInterval(async () => {
    patientsCache.forEach(p => p.arrival_minutes_ago++);
    if (selectedId) {
      const p = patientsCache.find(x => x.id === selectedId);
      if (p) renderDetail(p);
    }
    await refreshQueue();
  }, 60000);
}

init();


