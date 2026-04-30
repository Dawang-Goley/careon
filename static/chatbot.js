/* ============================================================
   HMS CHATBOT WIDGET — with Emergency Block
   ============================================================ */

let chatOpen = false;
let chatHistory = [];
let isWaiting = false;

/* ─── Toggle Chat ─────────────────────────────────────────── */
function toggleChat() {
  chatOpen = !chatOpen;
  const win   = document.getElementById('chat-window');
  const badge = document.getElementById('chat-badge');
  if (chatOpen) {
    win.style.display = 'flex';
    badge.style.display = 'none';
    setTimeout(() => document.getElementById('chat-input').focus(), 100);
  } else {
    win.style.display = 'none';
  }
}

/* ─── Quick Suggestions ───────────────────────────────────── */
function sendQuick(text) {
  document.getElementById('chat-input').value = text;
  document.getElementById('chat-suggestions').style.display = 'none';
  sendMessage();
}

/* ─── Append Message Bubble ───────────────────────────────── */
function appendMessage(role, text) {
  const container = document.getElementById('chat-messages');
  const wrapper   = document.createElement('div');
  wrapper.className = 'chat-msg ' + role;
  const bubble = document.createElement('div');
  bubble.className = 'msg-bubble';
  if (role === 'bot') {
    bubble.innerHTML = text.replace(/\n/g, '<br>');
  } else {
    bubble.textContent = text;
  }
  wrapper.appendChild(bubble);
  container.appendChild(wrapper);
  container.scrollTop = container.scrollHeight;
  return wrapper;
}

/* ─── Typing Indicator ────────────────────────────────────── */
function showTyping() {
  const container = document.getElementById('chat-messages');
  const wrapper   = document.createElement('div');
  wrapper.className = 'chat-msg bot typing-indicator';
  wrapper.id = 'typing-indicator';
  wrapper.innerHTML = '<div class="msg-bubble"><div class="typing-dots"><span></span><span></span><span></span></div></div>';
  container.appendChild(wrapper);
  container.scrollTop = container.scrollHeight;
}
function removeTyping() {
  const el = document.getElementById('typing-indicator');
  if (el) el.remove();
}

/* ─── Show Emergency Banner inside Chat ───────────────────── */
function showEmergencyBanner() {
  const container = document.getElementById('chat-messages');
  const wrapper   = document.createElement('div');
  wrapper.className = 'chat-msg bot';
  wrapper.innerHTML = `
    <div class="msg-bubble emrg-chat-bubble">
      <div class="emrg-bubble-header">🚨 EMERGENCY DETECTED</div>
      <p>This sounds like a <strong>critical medical situation</strong>. Please act immediately:</p>
      <button class="emrg-chat-btn" onclick="openEmergencyModal()">
        <i class="fa-solid fa-bell"></i> Send Emergency Alert Now
      </button>
      <div class="emrg-chat-alts">
        <span>📞 Call hospital: <strong>7029790774</strong></span>
        <span>🚑 Ambulance: <strong>108</strong></span>
      </div>
    </div>`;
  container.appendChild(wrapper);
  container.scrollTop = container.scrollHeight;
}

/* ─── Main Send Function ──────────────────────────────────── */
async function sendMessage() {
  if (isWaiting) return;

  const input   = document.getElementById('chat-input');
  const sendBtn = document.getElementById('chat-send-btn');
  const message = input.value.trim();
  if (!message) return;

  document.getElementById('chat-suggestions').style.display = 'none';
  appendMessage('user', message);
  input.value = '';

  isWaiting = true;
  sendBtn.disabled = true;
  input.disabled   = true;
  showTyping();

  chatHistory.push({ role: 'user', content: message });

  try {
    const response = await fetch('/chatbot/send', {
      method:  'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message, history: chatHistory.slice(-10) })
    });

    const data = await response.json();
    removeTyping();

    if (data.is_emergency) {
      showEmergencyBanner();
      chatHistory.push({ role: 'assistant', content: '(Emergency guidance shown)' });
    } else if (data.reply) {
      appendMessage('bot', data.reply);
      chatHistory.push({ role: 'assistant', content: data.reply });
    } else {
      appendMessage('bot', '⚠️ Sorry, I encountered an error. Please contact us at kristuclinic@gmail.com');
    }
  } catch (err) {
    removeTyping();
    appendMessage('bot', '⚠️ Connection error. Please check your internet and try again.');
    console.error('Chatbot error:', err);
  } finally {
    isWaiting = false;
    sendBtn.disabled = false;
    input.disabled   = false;
    input.focus();
  }
}

/* ═══════════════════════════════════════════════════════════
   EMERGENCY MODAL
   ═══════════════════════════════════════════════════════════ */

function openEmergencyModal() {
  document.getElementById('emrg-modal-overlay').style.display = 'flex';
  document.getElementById('emrg-form-area').style.display     = 'block';
  document.getElementById('emrg-success-area').style.display  = 'none';
  document.getElementById('emrg-error').style.display         = 'none';
  document.getElementById('emrg-name').focus();
}

function closeEmergencyModal() {
  document.getElementById('emrg-modal-overlay').style.display = 'none';
  // reset form
  document.getElementById('emrg-name').value     = '';
  document.getElementById('emrg-age').value      = '';
  document.getElementById('emrg-gender').value   = '';
  document.getElementById('emrg-phone').value    = '';
  document.getElementById('emrg-address').value  = '';
  document.getElementById('emrg-symptoms').value = '';
  document.getElementById('emrg-severity').value = 'Critical';
  document.getElementById('emrg-submit-btn').disabled = false;
  document.getElementById('emrg-submit-btn').innerHTML = '<i class="fa-solid fa-bell"></i> Send Emergency Alert';
}

async function submitEmergency() {
  const name     = document.getElementById('emrg-name').value.trim();
  const age      = document.getElementById('emrg-age').value.trim();
  const gender   = document.getElementById('emrg-gender').value;
  const phone    = document.getElementById('emrg-phone').value.trim();
  const address  = document.getElementById('emrg-address').value.trim();
  const symptoms = document.getElementById('emrg-symptoms').value.trim();
  const severity = document.getElementById('emrg-severity').value;
  const errEl    = document.getElementById('emrg-error');

  if (!name) {
    errEl.textContent = 'Please enter your name.';
    errEl.style.display = 'block';
    document.getElementById('emrg-name').focus();
    return;
  }
  if (!symptoms) {
    errEl.textContent = 'Please describe the emergency.';
    errEl.style.display = 'block';
    document.getElementById('emrg-symptoms').focus();
    return;
  }

  errEl.style.display = 'none';
  const btn = document.getElementById('emrg-submit-btn');
  btn.disabled  = true;
  btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Sending…';

  try {
    const res  = await fetch('/chatbot/emergency', {
      method:  'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ patient_name: name, patient_age: age, patient_gender: gender, patient_phone: phone, patient_address: address, symptoms, severity })
    });
    const data = await res.json();

    if (data.success) {
      document.getElementById('emrg-form-area').style.display    = 'none';
      document.getElementById('emrg-success-area').style.display = 'block';
    } else {
      errEl.textContent   = data.message || 'Failed to send. Please call 7029790774.';
      errEl.style.display = 'block';
      btn.disabled  = false;
      btn.innerHTML = '<i class="fa-solid fa-bell"></i> Send Emergency Alert';
    }
  } catch (e) {
    errEl.textContent   = 'Network error. Please call 7029790774 or 108 directly.';
    errEl.style.display = 'block';
    btn.disabled  = false;
    btn.innerHTML = '<i class="fa-solid fa-bell"></i> Send Emergency Alert';
  }
}
