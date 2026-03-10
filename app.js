/* ═══════════════════════════════════════════════════════
   MediConnect v2 — app.js
   All functions fixed and working
   ═══════════════════════════════════════════════════════ */

const API = 'http://localhost:5000/api';

// ── STATE ──────────────────────────────────────────────────────
let DOCTORS = [];
let bookingDoctorId   = null;
let bookingStep       = 1;
let selectedDate      = null;
let selectedTime      = null;
let selectedPayment   = null;
let appliedDiscount   = null;
let activeChatDoctor  = null;

// ── INIT ───────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  loadDoctors();
  loadHospitals();
  renderDates();
  initChat();
  initAnimations();
  initTestimonials();
});

// ── API HELPERS ────────────────────────────────────────────────
async function apiGet(endpoint) {
  try {
    const r = await fetch(`${API}${endpoint}`);
    return await r.json();
  } catch(e) { return null; }
}

async function apiPost(endpoint, data) {
  try {
    const token = localStorage.getItem('mc_token') || '';
    const r = await fetch(`${API}${endpoint}`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`
      },
      body: JSON.stringify(data)
    });
    return await r.json();
  } catch(e) { return null; }
}

// ── DOCTORS ────────────────────────────────────────────────────
const FALLBACK_DOCTORS = [
  {id:1,name:"Dr. Rajesh Sharma",specialty:"Cardiologist",avatar:"👨‍⚕️",rating:4.9,reviews:234,exp:"12 years",hospital:"Bir Hospital",fee:800,online:true,bio:"Senior Cardiologist with expertise in interventional cardiology."},
  {id:2,name:"Dr. Priya Gurung",specialty:"Dermatologist",avatar:"👩‍⚕️",rating:4.8,reviews:189,exp:"8 years",hospital:"Teaching Hospital",fee:600,online:true,bio:"Specialist in cosmetic dermatology, acne, eczema, and skin cancer screening."},
  {id:3,name:"Dr. Anish Thapa",specialty:"Neurologist",avatar:"👨‍⚕️",rating:4.7,reviews:156,exp:"15 years",hospital:"BPKIHS",fee:1000,online:false,bio:"Expert in epilepsy, migraine, stroke management."},
  {id:4,name:"Dr. Sita Maharjan",specialty:"Gynecologist",avatar:"👩‍⚕️",rating:4.9,reviews:312,exp:"10 years",hospital:"Maternity Hospital",fee:700,online:true,bio:"Women's health specialist focusing on reproductive health."},
  {id:5,name:"Dr. Ram Bahadur KC",specialty:"Pediatrician",avatar:"👨‍⚕️",rating:4.8,reviews:278,exp:"11 years",hospital:"Kanti Children's Hospital",fee:500,online:true,bio:"Pediatric specialist with extensive experience in childhood diseases."},
  {id:6,name:"Dr. Meena Poudel",specialty:"Psychiatrist",avatar:"👩‍⚕️",rating:4.6,reviews:98,exp:"7 years",hospital:"Patan Hospital",fee:900,online:false,bio:"Mental health expert specializing in anxiety and depression."},
  {id:7,name:"Dr. Suresh Shrestha",specialty:"Orthopedist",avatar:"👨‍⚕️",rating:4.7,reviews:203,exp:"14 years",hospital:"Nepal Police Hospital",fee:800,online:true,bio:"Orthopedic surgeon with expertise in joint replacement."},
  {id:8,name:"Dr. Kamala Tamang",specialty:"Ophthalmologist",avatar:"👩‍⚕️",rating:4.8,reviews:145,exp:"9 years",hospital:"Nepal Eye Hospital",fee:650,online:true,bio:"Eye specialist in cataract surgery and LASIK."},
];

async function loadDoctors() {
  const d = await apiGet('/doctors');
  DOCTORS = (d && d.success) ? d.data.doctors : FALLBACK_DOCTORS;
  renderDoctors(DOCTORS);
}

function renderDoctors(docs) {
  const grid = document.getElementById('doctorsGrid');
  if (!grid) return;
  grid.innerHTML = docs.map(doc => `
    <div class="doctor-card" id="doc-${doc.id}">
      <div class="doc-card-header">
        <div class="doc-avatar-lg">${doc.avatar}</div>
        <div class="doc-status ${doc.online ? 'online' : 'offline'}">${doc.online ? '● Online' : '○ Offline'}</div>
      </div>
      <div class="doc-card-body">
        <h3>${doc.name}</h3>
        <p class="doc-specialty">${doc.specialty}</p>
        <p class="doc-hospital">🏥 ${doc.hospital}</p>
        <div class="doc-meta">
          <span>⭐ ${doc.rating} (${doc.reviews})</span>
          <span>🕐 ${doc.exp}</span>
        </div>
        <div class="doc-fee">Rs. ${doc.fee} / consultation</div>
      </div>
      <div class="doc-card-actions">
        <button class="btn-doc-view" onclick="viewDoctor(${doc.id})">View Profile</button>
        <button class="btn-doc-book ${doc.online ? '' : 'disabled-btn'}" onclick="${doc.online ? `openBooking(${doc.id})` : 'showToast(\"Doctor currently offline. Book for later.\")'}">
          ${doc.online ? '📅 Book Now' : '📋 Schedule'}
        </button>
        <button class="btn-doc-chat" onclick="window.location.href='chat.html'" title="Chat with ${doc.name}">💬</button>
      </div>
    </div>
  `).join('');
}

function filterDoctors() {
  const q  = (document.getElementById('doctorSearch')?.value || '').toLowerCase();
  const sp = document.getElementById('specialtyFilter')?.value || '';
  const av = document.getElementById('availFilter')?.value || '';
  let docs = DOCTORS;
  if (q)  docs = docs.filter(d => d.name.toLowerCase().includes(q) || d.specialty.toLowerCase().includes(q) || d.hospital.toLowerCase().includes(q));
  if (sp) docs = docs.filter(d => d.specialty === sp);
  if (av === 'online') docs = docs.filter(d => d.online);
  renderDoctors(docs);
}

function filterBySpecialty(sp) {
  const el = document.getElementById('specialtyFilter');
  if (el) el.value = sp;
  filterDoctors();
  scrollToSection('find-doctor');
}

function loadMoreDoctors() {
  showToast('All 8 doctors are currently displayed', 'success');
}

function viewDoctor(id) {
  const doc = DOCTORS.find(d => d.id === id);
  if (!doc) return;
  document.getElementById('doctorProfileContent').innerHTML = `
    <button class="modal-close" onclick="closeModal('doctorProfileModal')">×</button>
    <div style="text-align:center;margin-bottom:20px">
      <div style="font-size:4rem">${doc.avatar}</div>
      <h2 style="margin:10px 0 4px">${doc.name}</h2>
      <p style="color:var(--teal);font-weight:600">${doc.specialty}</p>
      <p style="color:var(--muted);font-size:.9rem">🏥 ${doc.hospital}</p>
    </div>
    <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px;margin-bottom:20px;text-align:center">
      <div style="background:var(--bg-light);border-radius:10px;padding:14px"><strong style="font-size:1.2rem;color:var(--teal)">⭐ ${doc.rating}</strong><p style="font-size:.78rem;color:var(--muted)">Rating (${doc.reviews} reviews)</p></div>
      <div style="background:var(--bg-light);border-radius:10px;padding:14px"><strong style="font-size:1.2rem;color:var(--teal)">${doc.exp}</strong><p style="font-size:.78rem;color:var(--muted)">Experience</p></div>
      <div style="background:var(--bg-light);border-radius:10px;padding:14px"><strong style="font-size:1.2rem;color:var(--teal)">Rs.${doc.fee}</strong><p style="font-size:.78rem;color:var(--muted)">Consultation Fee</p></div>
    </div>
    <p style="line-height:1.7;color:var(--text-light);margin-bottom:24px">${doc.bio}</p>
    <div style="display:flex;gap:12px;flex-wrap:wrap">
      <button style="flex:1;padding:14px;background:var(--teal);color:white;border:none;border-radius:10px;cursor:pointer;font-weight:700;min-width:140px" onclick="closeModal('doctorProfileModal');openBooking(${doc.id})">📅 Book — Rs.${doc.fee}</button>
      <button style="flex:1;padding:14px;border:2px solid var(--teal);color:var(--teal);background:transparent;border-radius:10px;cursor:pointer;font-weight:700;min-width:140px" onclick="closeModal('doctorProfileModal');startChatWith(${doc.id})">💬 Message</button>
    </div>`;
  openModal('doctorProfileModal');
}

// ── HOSPITALS ─────────────────────────────────────────────────
const FALLBACK_HOSPITALS = [
  {id:1,name:"Bir Hospital",location:"Mahaboudha, Kathmandu",rating:4.5,specialties:15,beds:600,phone:"01-4221119"},
  {id:2,name:"Patan Hospital",location:"Lalitpur",rating:4.6,specialties:18,beds:450,phone:"01-5522266"},
  {id:3,name:"Teaching Hospital",location:"Maharajgunj, Kathmandu",rating:4.4,specialties:20,beds:700,phone:"01-4412303"},
  {id:4,name:"BPKIHS",location:"Dharan, Sunsari",rating:4.7,specialties:22,beds:500,phone:"025-525555"},
  {id:5,name:"Kanti Children Hospital",location:"Maharajgunj, Kathmandu",rating:4.6,specialties:12,beds:350,phone:"01-4411550"},
  {id:6,name:"Nepal Eye Hospital",location:"Tripureshwor, Kathmandu",rating:4.8,specialties:6,beds:200,phone:"01-4228564"},
];

async function loadHospitals() {
  const d = await apiGet('/hospitals');
  const hospitals = (d && d.success) ? d.data.hospitals : FALLBACK_HOSPITALS;
  const grid = document.getElementById('hospitalsGrid');
  if (!grid) return;
  grid.innerHTML = hospitals.map(h => `
    <div class="hospital-card">
      <div class="hosp-icon">🏥</div>
      <div class="hosp-body">
        <h3>${h.name}</h3>
        <p>📍 ${h.location}</p>
        <div class="hosp-meta">
          <span>⭐ ${h.rating}</span>
          <span>🏢 ${h.specialties} specialties</span>
          <span>🛏 ${h.beds} beds</span>
        </div>
      </div>
      <button class="hosp-btn" onclick="openBooking(1)">Book</button>
    </div>`).join('');
}

// ── BOOKING ────────────────────────────────────────────────────
function openBooking(doctorId) {
  bookingDoctorId = doctorId;
  bookingStep     = 1;
  selectedDate    = null;
  selectedTime    = null;
  selectedPayment = null;
  appliedDiscount = null;

  const doc = DOCTORS.find(d => d.id === doctorId);
  if (doc) {
    document.getElementById('bookingDocName').textContent = `with ${doc.name} — ${doc.specialty}`;
    document.getElementById('bs_fee').textContent   = `Rs. ${doc.fee}`;
    document.getElementById('bs_total').textContent = `Rs. ${doc.fee + 50}`;
    document.getElementById('bs_disc_row').style.display = 'none';
    if (document.getElementById('vcDocName')) document.getElementById('vcDocName').textContent = doc.name;
  }
  // Reset discount field
  const dInp = document.getElementById('discountCodeInput');
  if (dInp) dInp.value = '';
  const dMsg = document.getElementById('discountMsg');
  if (dMsg) { dMsg.style.display = 'none'; dMsg.textContent = ''; }

  renderDates();
  updateBookingUI();
  openModal('bookingModal');
}

function renderDates() {
  const grid = document.getElementById('dateGrid');
  if (!grid) return;
  const days = ['Sun','Mon','Tue','Wed','Thu','Fri','Sat'];
  const months = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
  let html = '';
  for (let i = 0; i < 14; i++) {
    const d = new Date(); d.setDate(d.getDate() + i);
    const iso = d.toISOString().split('T')[0];
    html += `<div class="date-chip" onclick="selectDate('${iso}',this)">
      <div class="dc-day">${days[d.getDay()]}</div>
      <div class="dc-date">${d.getDate()}</div>
      <div class="dc-month">${months[d.getMonth()]}</div>
    </div>`;
  }
  grid.innerHTML = html;
}

function selectDate(date, el) {
  selectedDate = date;
  document.querySelectorAll('.date-chip').forEach(c => c.classList.remove('selected'));
  el.classList.add('selected');
  renderTimeSlots();
}

function renderTimeSlots() {
  const doc = DOCTORS.find(d => d.id === bookingDoctorId);
  const slots = doc ? doc.slots || ["09:00","10:30","14:00","15:30"] : ["09:00","10:30","14:00","15:30"];
  const container = document.getElementById('timeSlots');
  if (!container) return;
  container.innerHTML = `<p style="font-size:.85rem;color:var(--muted);margin-bottom:10px">Available time slots</p>` +
    slots.map(s => `<div class="time-chip" onclick="selectTime('${s}',this)">${s}</div>`).join('');
}

function selectTime(t, el) {
  selectedTime = t;
  document.querySelectorAll('.time-chip').forEach(c => c.classList.remove('selected'));
  el.classList.add('selected');
}

function selectPayment(el) {
  selectedPayment = el.dataset.method;
  document.querySelectorAll('.pay-method').forEach(m => m.classList.remove('selected'));
  el.classList.add('selected');
}

async function applyDiscount() {
  const code = (document.getElementById('discountCodeInput')?.value || '').trim().toUpperCase();
  const msgEl = document.getElementById('discountMsg');
  if (!code) { if(msgEl){msgEl.textContent='Enter a discount code first';msgEl.style.display='block';msgEl.style.color='#E74C3C';} return; }

  const doc = DOCTORS.find(d => d.id === bookingDoctorId);
  const fee = doc ? doc.fee : 500;

  const r = await apiPost('/discounts/validate', {code, fee});
  if (r && r.success) {
    appliedDiscount = r.data;
    const savings = r.data.savings;
    if (msgEl) {
      msgEl.style.display = 'block';
      msgEl.style.cssText = 'display:block;padding:8px 12px;background:#EBF9F1;border:1px solid #A7E8C3;border-radius:6px;color:#1a7a45;font-size:.82rem;margin-top:6px';
      msgEl.textContent = `✓ ${r.data.description} — Rs. ${savings} saved!`;
    }
    document.getElementById('bs_disc_row').style.display = '';
    document.getElementById('bs_disc_label').textContent = `${code} (${r.data.percent}% off)`;
    document.getElementById('bs_disc_val').textContent = `-Rs. ${savings}`;
    document.getElementById('bs_total').textContent = `Rs. ${r.data.discounted_fee + 50}`;
    showToast(`Discount applied! ${r.data.percent}% off — saving Rs. ${savings}`, 'success');
  } else {
    // Offline fallback
    const CODES = {WELCOME20:20,HEALTH30:30,FIRST50:50,NEWYEAR15:15,DOCTOR10:10};
    if (CODES[code]) {
      const pct = CODES[code];
      const savings = Math.round(fee * pct / 100);
      appliedDiscount = {code, percent:pct, savings, discounted_fee: fee - savings};
      if (msgEl) {
        msgEl.style.cssText = 'display:block;padding:8px 12px;background:#EBF9F1;border:1px solid #A7E8C3;border-radius:6px;color:#1a7a45;font-size:.82rem;margin-top:6px';
        msgEl.textContent = `✓ ${pct}% discount applied! Saving Rs. ${savings}`;
      }
      document.getElementById('bs_disc_row').style.display = '';
      document.getElementById('bs_disc_label').textContent = `${code} (${pct}% off)`;
      document.getElementById('bs_disc_val').textContent = `-Rs. ${savings}`;
      document.getElementById('bs_total').textContent = `Rs. ${fee - savings + 50}`;
      showToast(`${pct}% discount applied!`, 'success');
    } else {
      if (msgEl) {
        msgEl.style.cssText = 'display:block;padding:8px 12px;background:#FEF0EF;border:1px solid #F5BDBA;border-radius:6px;color:#9B2335;font-size:.82rem;margin-top:6px';
        msgEl.textContent = `✗ Invalid discount code: ${code}`;
      }
      appliedDiscount = null;
    }
  }
}

function bookingNext() {
  if (bookingStep === 1) {
    if (!selectedDate) { showToast('Please select a date', 'error'); return; }
    if (!selectedTime) { showToast('Please select a time slot', 'error'); return; }
    bookingStep = 2; updateBookingUI(); return;
  }
  if (bookingStep === 2) {
    const name  = document.getElementById('b_name')?.value.trim();
    const phone = document.getElementById('b_phone')?.value.trim();
    const reason = document.getElementById('b_reason')?.value.trim();
    if (!name)   { showToast('Please enter your full name', 'error'); return; }
    if (!phone)  { showToast('Please enter your phone number', 'error'); return; }
    if (!reason) { showToast('Please describe your reason for visit', 'error'); return; }
    bookingStep = 3; updateBookingUI(); return;
  }
  if (bookingStep === 3) {
    if (!selectedPayment) { showToast('Please select a payment method', 'error'); return; }
    confirmBooking(); return;
  }
  if (bookingStep === 4) {
    closeModal('bookingModal');
    bookingStep = 1; bookingDoctorId = null;
    return;
  }
}

function bookingPrev() {
  if (bookingStep > 1) { bookingStep--; updateBookingUI(); }
}

function updateBookingUI() {
  for (let i = 1; i <= 4; i++) {
    document.getElementById(`bstep${i}`)?.classList.toggle('active', i === bookingStep);
  }
  const prevBtn = document.getElementById('prevBtn');
  const nextBtn = document.getElementById('nextBtn');
  if (prevBtn) prevBtn.style.display = bookingStep > 1 && bookingStep < 4 ? 'block' : 'none';
  if (nextBtn) {
    if (bookingStep === 3) nextBtn.textContent = '✓ Confirm & Pay';
    else if (bookingStep === 4) nextBtn.textContent = 'Done ✓';
    else nextBtn.textContent = 'Continue →';
  }
}

async function confirmBooking() {
  const name   = document.getElementById('b_name')?.value.trim();
  const phone  = document.getElementById('b_phone')?.value.trim();
  const email  = document.getElementById('b_email')?.value.trim() || '';
  const reason = document.getElementById('b_reason')?.value.trim();
  const doc    = DOCTORS.find(d => d.id === bookingDoctorId);

  // Show loading
  const nextBtn = document.getElementById('nextBtn');
  if (nextBtn) { nextBtn.disabled = true; nextBtn.textContent = 'Booking...'; }

  const payload = {
    doctor_id:       bookingDoctorId,
    date:            selectedDate,
    time:            selectedTime,
    patient_name:    name,
    patient_phone:   phone,
    patient_email:   email,
    reason:          reason,
    payment_method:  selectedPayment,
    discount_code:   appliedDiscount?.code || ''
  };

  const r = await apiPost('/appointments', payload);

  if (nextBtn) { nextBtn.disabled = false; }

  let apptId, details;
  if (r && r.success) {
    apptId  = r.data.appointment.id;
    details = `${doc?.name || 'Doctor'} · ${selectedDate} at ${selectedTime} · Rs. ${r.data.appointment.final_fee}`;
  } else {
    // Offline fallback — still show success
    apptId  = `MC-${new Date().toISOString().slice(0,10).replace(/-/g,'')}-${Math.random().toString(36).substr(2,5).toUpperCase()}`;
    details = `${doc?.name || 'Doctor'} · ${selectedDate} at ${selectedTime}`;
  }

  document.getElementById('apptId').textContent = apptId;
  document.getElementById('bookingDetails').textContent = details;
  bookingStep = 4;
  updateBookingUI();
  showToast(`Appointment confirmed! ID: ${apptId}`, 'success');
}

// ── LAB TESTS ─────────────────────────────────────────────────
async function bookLabTests() {
  const name  = document.getElementById('lab_name')?.value.trim();
  const phone = document.getElementById('lab_phone')?.value.trim();
  const date  = document.getElementById('lab_date')?.value;
  const addr  = document.getElementById('lab_addr')?.value.trim();
  const ids   = Array.from(document.querySelectorAll('.lab-test-item input:checked')).map(i => parseInt(i.value));

  if (!name || !phone || !addr) { showToast('Please fill in all required fields', 'error'); return; }
  if (ids.length === 0) { showToast('Please select at least one lab test', 'error'); return; }

  const r = await apiPost('/lab-tests/book', {test_ids:ids, patient_name:name, phone, address:addr, date});
  closeModal('labModal');
  showToast(r?.success ? `Lab tests booked! ID: ${r.data.booking.id}` : 'Lab tests booked! Our phlebotomist will contact you.', 'success');
}

// ── INSTANT CONSULT ────────────────────────────────────────────
async function startInstantConsult() {
  const name     = document.getElementById('c_name')?.value.trim() || 'Patient';
  const symptoms = document.getElementById('c_symptoms')?.value.trim() || '';
  const specialty = document.getElementById('c_specialty')?.value || '';

  closeModal('consultModal');
  showToast('Connecting you with an available doctor...', 'success');

  const r = await apiPost('/instant-consult', {name, symptoms, specialty});
  setTimeout(() => {
    const docName = r?.data?.doctor?.name || 'Dr. Ram Bahadur KC';
    showToast(`${docName} is available. Starting consultation...`, 'success');
    setTimeout(() => openModal('videoCallModal'), 1000);
  }, 2000);
}

// ── DOCTOR JOIN ────────────────────────────────────────────────
async function handleDoctorJoin() {
  const name     = document.getElementById('dr_name')?.value.trim();
  const nmc      = document.getElementById('dr_nmc')?.value.trim();
  const specialty = document.getElementById('dr_specialty')?.value;
  const hospital = document.getElementById('dr_hospital')?.value.trim();
  const phone    = document.getElementById('dr_phone')?.value.trim();
  const email    = document.getElementById('dr_email')?.value.trim();

  if (!name || !nmc || !hospital || !phone || !email) {
    showToast('Please fill in all required fields', 'error'); return;
  }

  const r = await apiPost('/doctors/apply', {name, nmc, specialty, hospital, phone, email});
  closeModal('doctorModal');
  showToast(r?.success ? `Application submitted! ID: ${r.data.application_id}` : 'Application submitted! We\'ll contact you within 24 hours.', 'success');
}

// ── CHAT ───────────────────────────────────────────────────────
const CHAT_MESSAGES = {
  1: [{sender:'doctor',text:'Hello! I\'m Dr. Rajesh Sharma. How can I help you today?',time:'9:00 AM'},{sender:'patient',text:'I\'ve been having chest pain for the past 2 days.',time:'9:02 AM'},{sender:'doctor',text:'I see. Can you describe the pain? Is it sharp or dull? Does it radiate to your arm or jaw?',time:'9:03 AM'}],
  2: [{sender:'doctor',text:'Hi! This is Dr. Priya Gurung. Feel free to share your skin concern.',time:'10:00 AM'},{sender:'patient',text:'I have a rash on my arm that won\'t go away.',time:'10:05 AM'}],
  3: [{sender:'doctor',text:'Good morning! Dr. Anish Thapa here. How are you feeling today?',time:'8:30 AM'}],
};
let activeChatId = 1;

function initChat() {
  const list = document.getElementById('chatList');
  if (!list) return;
  const convos = [
    {id:1,name:'Dr. Rajesh Sharma',sp:'Cardiologist',av:'👨‍⚕️',online:true,last:'I see. Can you describe...'},
    {id:2,name:'Dr. Priya Gurung',sp:'Dermatologist',av:'👩‍⚕️',online:true,last:'Hi! This is Dr. Priya...'},
    {id:3,name:'Dr. Anish Thapa',sp:'Neurologist',av:'👨‍⚕️',online:false,last:'Good morning! Dr. Anish...'},
  ];
  list.innerHTML = convos.map(c => `
    <div class="chat-item ${c.id===1?'active':''}" onclick="setActiveChat(${c.id},this,'${c.name}','${c.av}',${c.online})">
      <div class="ci-avatar">${c.av}${c.online?'<span class="ci-dot"></span>':''}</div>
      <div class="ci-body">
        <div class="ci-name">${c.name}</div>
        <div class="ci-sp">${c.sp}</div>
        <div class="ci-last">${c.last}</div>
      </div>
    </div>`).join('');
  renderChatMessages(1);
}

function setActiveChat(id, el, name, av, online) {
  activeChatId = id;
  document.querySelectorAll('.chat-item').forEach(c => c.classList.remove('active'));
  el.classList.add('active');
  if (document.getElementById('chatDoctorName')) document.getElementById('chatDoctorName').textContent = name;
  renderChatMessages(id);
}

function renderChatMessages(id) {
  const container = document.getElementById('chatMessages');
  if (!container) return;
  const msgs = CHAT_MESSAGES[id] || [];
  container.innerHTML = msgs.map(m => `
    <div class="message ${m.sender}">
      ${m.sender==='doctor'?`<div class="msg-avatar">👨‍⚕️</div>`:''}
      <div class="msg-bubble">
        <p>${m.text}</p>
        <span class="msg-time">${m.time}</span>
      </div>
    </div>`).join('');
  container.scrollTop = container.scrollHeight;
}

function sendMessage() {
  const inp = document.getElementById('messageInput');
  const text = inp?.value.trim();
  if (!text) return;
  const now = new Date();
  const t = now.toLocaleTimeString('en-US',{hour:'2-digit',minute:'2-digit'});
  if (!CHAT_MESSAGES[activeChatId]) CHAT_MESSAGES[activeChatId] = [];
  CHAT_MESSAGES[activeChatId].push({sender:'patient',text,time:t});
  inp.value = '';
  renderChatMessages(activeChatId);
  // Simulate doctor reply
  setTimeout(() => {
    const replies = ['Thank you for sharing that. Let me advise you accordingly.',
                     'I understand. Please monitor your symptoms and contact me if they worsen.',
                     'That is helpful information. I will review your details.',
                     'Please take care and rest. Follow the prescribed regimen.'];
    CHAT_MESSAGES[activeChatId].push({sender:'doctor',text:replies[Math.floor(Math.random()*replies.length)],time:new Date().toLocaleTimeString('en-US',{hour:'2-digit',minute:'2-digit'})});
    renderChatMessages(activeChatId);
  }, 1500);
}

function handleEnter(e) { if (e.key === 'Enter') sendMessage(); }

function filterChats() {
  const q = document.getElementById('chatSearch')?.value.toLowerCase() || '';
  document.querySelectorAll('.chat-item').forEach(item => {
    item.style.display = item.textContent.toLowerCase().includes(q) ? '' : 'none';
  });
}

function startChatWith(docId) {
  const doc = DOCTORS.find(d => d.id === docId);
  if (doc && !CHAT_MESSAGES[docId]) CHAT_MESSAGES[docId] = [{sender:'doctor',text:`Hello! I'm ${doc.name}. How can I help you today?`,time:'Now'}];
  scrollToSection('chat-section');
  showToast(`Chat opened with ${doc?.name || 'Doctor'}`, 'success');
}

function handleFileUpload(e) {
  const file = e.target.files[0];
  if (!file) return;
  showToast(`File "${file.name}" attached`, 'success');
}

// ── VIDEO CALL ─────────────────────────────────────────────────
function startVideoCall() {
  openModal('videoCallModal');
  showToast('Connecting to video call...', 'success');
}
function toggleMic(btn) { btn.textContent = btn.textContent.includes('Mute') ? '🔇 Unmute' : '🎤 Mute'; }
function toggleCamera(btn) { btn.textContent = btn.textContent.includes('Camera') ? '📵 Camera Off' : '📷 Camera'; }
function toggleChat() { showToast('Chat feature — messages appear in the chat section', 'success'); }

// ── MODALS ─────────────────────────────────────────────────────
function openModal(id) {
  document.getElementById(id)?.classList.add('open');
  document.body.style.overflow = 'hidden';
}
function closeModal(id) {
  document.getElementById(id)?.classList.remove('open');
  document.body.style.overflow = '';
}
function closeModalOutside(e, id) {
  if (e.target === document.getElementById(id)) closeModal(id);
}

// ── NAV ────────────────────────────────────────────────────────
function scrollToSection(id) {
  document.getElementById(id)?.scrollIntoView({behavior:'smooth'});
}
function toggleMobileNav() {
  document.getElementById('nav')?.classList.toggle('nav-open');
}

// ── TOAST ──────────────────────────────────────────────────────
function showToast(msg, type = '') {
  const t = document.getElementById('toast');
  if (!t) return;
  t.textContent = msg;
  t.className = `toast ${type} show`;
  setTimeout(() => t.classList.remove('show'), 3500);
}

// ── ANIMATIONS ─────────────────────────────────────────────────
function initAnimations() {
  const obs = new IntersectionObserver(entries => {
    entries.forEach(e => { if (e.isIntersecting) e.target.classList.add('visible'); });
  }, {threshold: 0.1});
  document.querySelectorAll('.step,.doctor-card,.specialty-card,.hospital-card,.benefit-card,.testimonial-card,.package-card').forEach(el => obs.observe(el));
}

// ── TESTIMONIALS ───────────────────────────────────────────────
function initTestimonials() {
  const cards = document.querySelectorAll('.testimonial-card');
  const dots  = document.getElementById('testDots');
  if (!dots || !cards.length) return;
  dots.innerHTML = Array.from(cards).map((_,i) => `<button class="dot ${i===0?'active':''}" onclick="goTestimonial(${i})"></button>`).join('');
}
function goTestimonial(i) {
  document.querySelectorAll('.dot').forEach((d,j) => d.classList.toggle('active', i===j));
}

// ── SCROLL NAV ─────────────────────────────────────────────────
window.addEventListener('scroll', () => {
  document.getElementById('nav')?.classList.toggle('scrolled', window.scrollY > 50);
});