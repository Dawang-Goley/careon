/* HMS — Purple White Theme JS */

// Scroll reveal
const obs = new IntersectionObserver(entries => {
  entries.forEach(e => { if (e.isIntersecting) e.target.classList.add('show'); });
}, { threshold: 0.1 });
document.querySelectorAll('.animate').forEach(el => obs.observe(el));

// Eye toggle (global fallback for any page)
function toggleEye(id, btn) {
  const inp = document.getElementById(id);
  const ic  = btn.querySelector('i');
  if (!inp) return;
  inp.type = inp.type === 'password' ? 'text' : 'password';
  ic.className = inp.type === 'password' ? 'fa-solid fa-eye' : 'fa-solid fa-eye-slash';
}

// Ripple on button click
function addRipple(e) {
  const btn = e.currentTarget;
  const existing = btn.querySelector('.ripple');
  if (existing) existing.remove();
  const r = document.createElement('span');
  const d = Math.max(btn.clientWidth, btn.clientHeight);
  const rect = btn.getBoundingClientRect();
  Object.assign(r.style, {
    width: d+'px', height: d+'px',
    left: (e.clientX - rect.left - d/2)+'px',
    top:  (e.clientY - rect.top  - d/2)+'px',
    position:'absolute', borderRadius:'50%',
    background:'rgba(255,255,255,.28)',
    transform:'scale(0)', animation:'ripple .55s linear',
    pointerEvents:'none'
  });
  btn.style.position = 'relative';
  btn.style.overflow = 'hidden';
  btn.appendChild(r);
  r.addEventListener('animationend', () => r.remove());
}
// inject ripple keyframe
const style = document.createElement('style');
style.textContent = '@keyframes ripple{to{transform:scale(4);opacity:0;}}';
document.head.appendChild(style);
document.querySelectorAll('.btn-auth,.btn-primary,.login-btn,.btn-sm,.btn-outline,.btn-danger-sm,.qa-card').forEach(b => b.addEventListener('click', addRipple));

// Stat counter animation
document.querySelectorAll('.stat-card h3').forEach(el => {
  const n = parseInt(el.textContent.trim());
  if (!n) return;
  let cur = 0;
  const step = Math.max(1, Math.ceil(n / 40));
  const t = setInterval(() => {
    cur = Math.min(cur + step, n);
    el.textContent = cur;
    if (cur >= n) clearInterval(t);
  }, 20);
});

// Button loading on form submit
document.querySelectorAll('form').forEach(f => {
  f.addEventListener('submit', () => {
    const btn = f.querySelector('button[type=submit]');
    if (btn && !btn.dataset.noload) btn.style.opacity = '.75';
  });
});

// ── Specialty Filter ──
(function(){
  const cards = document.querySelectorAll('.doctor-card');
  const allBtns = document.querySelectorAll('.spec-btn');
  const othersBtn = document.getElementById('specOthersBtn');
  const dropdown  = document.getElementById('specDropdown');
  const dropItems = document.querySelectorAll('.spec-dropdown-item');

  function setFilter(value) {
    // deactivate all
    allBtns.forEach(b => b.classList.remove('active'));
    if (dropItems) dropItems.forEach(b => b.classList.remove('active'));
    if (othersBtn) othersBtn.classList.remove('has-active');

    // activate clicked
    if (value === 'all') {
      document.querySelector('.spec-btn[data-filter="all"]').classList.add('active');
    } else {
      const mainBtn = document.querySelector(`.spec-btn[data-filter="${value}"]`);
      if (mainBtn) {
        mainBtn.classList.add('active');
      } else {
        // it's in Others dropdown
        const dropBtn = document.querySelector(`.spec-dropdown-item[data-filter="${value}"]`);
        if (dropBtn) {
          dropBtn.classList.add('active');
          if (othersBtn) othersBtn.classList.add('has-active');
        }
      }
    }

    // filter cards
    cards.forEach(card => {
      const match = value === 'all' || card.dataset.speciality === value;
      card.classList.toggle('hidden', !match);
    });

    // close dropdown
    if (dropdown) { dropdown.classList.remove('open'); othersBtn && othersBtn.classList.remove('open'); }
  }

  // Main filter buttons
  allBtns.forEach(btn => {
    btn.addEventListener('click', () => setFilter(btn.dataset.filter));
  });

  // Dropdown items
  if (dropItems) {
    dropItems.forEach(item => {
      item.addEventListener('click', () => setFilter(item.dataset.filter));
    });
  }

  // Toggle Others dropdown
  if (othersBtn && dropdown) {
    othersBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      const isOpen = dropdown.classList.contains('open');
      dropdown.classList.toggle('open', !isOpen);
      othersBtn.classList.toggle('open', !isOpen);
    });
    // Close on outside click
    document.addEventListener('click', () => {
      dropdown.classList.remove('open');
      othersBtn.classList.remove('open');
    });
  }
})();

// ══════════════════════════════
//  AI SYMPTOM CHECKER
// ══════════════════════════════
function addSymptom(s) {
  const ta = document.getElementById('sc-symptoms');
  if (!ta) return;
  const cur = ta.value.trim();
  ta.value = cur ? cur + ', ' + s : s;
  ta.focus();
}

function resetChecker() {
  document.getElementById('sc-result').style.display  = 'none';
  document.getElementById('sc-loading').style.display = 'none';
  document.getElementById('sc-error').style.display   = 'none';
  document.getElementById('sc-btn').disabled = false;
  document.getElementById('sc-symptoms').value = '';
  document.getElementById('sc-age').value = '';
  document.getElementById('sc-gender').value = '';
  document.querySelector('.sc-input-panel').style.display = 'flex';
}

function checkSymptoms() {
  const symptoms = document.getElementById('sc-symptoms').value.trim();
  const age      = document.getElementById('sc-age').value.trim();
  const gender   = document.getElementById('sc-gender').value.trim();

  if (!symptoms) {
    document.getElementById('sc-symptoms').focus();
    document.getElementById('sc-symptoms').style.borderColor = '#f87171';
    setTimeout(() => document.getElementById('sc-symptoms').style.borderColor = '', 2000);
    return;
  }

  // Show loading
  document.querySelector('.sc-input-panel').style.display = 'none';
  document.getElementById('sc-result').style.display  = 'none';
  document.getElementById('sc-error').style.display   = 'none';
  document.getElementById('sc-loading').style.display = 'flex';
  document.getElementById('sc-btn').disabled = true;

  fetch('/symptom-checker', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ symptoms, age, gender })
  })
  .then(r => r.json())
  .then(data => {
    document.getElementById('sc-loading').style.display = 'none';

    if (data.error) {
      document.getElementById('sc-error-msg').textContent = data.error;
      document.getElementById('sc-error').style.display = 'flex';
      return;
    }

    // Severity banner
    const sev = (data.severity || 'Low').toLowerCase();
    const banner = document.getElementById('sc-severity-banner');
    banner.className = 'sc-severity sev-' + sev;
    const icons = { low:'🟢', moderate:'🟡', high:'🟠', emergency:'🔴' };
    document.getElementById('sc-sev-icon').textContent  = icons[sev] || '🔵';
    document.getElementById('sc-sev-value').textContent = data.severity;

    // Urgency
    document.getElementById('sc-urgency').textContent = data.urgency_message || '';

    // Conditions
    const condEl = document.getElementById('sc-conditions');
    condEl.innerHTML = '';
    (data.possible_conditions || []).forEach((c, i) => {
      const tag = document.createElement('span');
      tag.className = 'sc-condition-tag';
      tag.style.animationDelay = (i * 0.1) + 's';
      tag.textContent = c;
      condEl.appendChild(tag);
    });

    // Advice
    document.getElementById('sc-advice').textContent = data.advice || '';

    // Speciality
    document.getElementById('sc-speciality').textContent = data.recommended_speciality || '';

    // Disclaimer
    document.getElementById('sc-disclaimer').textContent = data.disclaimer || '';

    document.getElementById('sc-result').style.display = 'flex';
  })
  .catch(err => {
    document.getElementById('sc-loading').style.display = 'none';
    document.getElementById('sc-error-msg').textContent = 'Network error. Please check your connection and try again.';
    document.getElementById('sc-error').style.display = 'flex';
  });
}
