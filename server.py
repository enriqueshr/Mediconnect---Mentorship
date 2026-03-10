"""
MediConnect v2 — Complete Flask REST API
Python 3.12 Compatible · Windows + Linux + macOS
"""
from flask import Flask, request, jsonify, send_from_directory, Response, stream_with_context
try:
    from flask_cors import CORS
except ImportError:
    def CORS(app, **kwargs): pass

from datetime import datetime, timedelta
import uuid, hashlib, random, string, json, queue, requests

app = Flask(__name__, static_folder='.', static_url_path='')
CORS(app, origins="*")

# ── EMAIL SIMULATION ─────────────────────────────────────────
EMAIL_LOG = []
def send_email(to, subject, body):
    e = {"id": str(uuid.uuid4())[:8], "to": to, "subject": subject,
         "body": body, "sent_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
    EMAIL_LOG.append(e)
    print(f"\n📧  TO: {to}\n    SUBJ: {subject}\n    OTP/BODY: {body[:200]}\n")
    return e

# ── STATIC DATA ───────────────────────────────────────────────
DOCTORS = [
    {"id":1,"name":"Dr. Rajesh Sharma","specialty":"Cardiologist","avatar":"👨‍⚕️","rating":4.9,"reviews":234,"exp":"12 years","hospital":"Bir Hospital","fee":800,"online":True,"slots":["09:00","10:30","14:00","15:30"],"bio":"Senior Cardiologist with expertise in interventional cardiology.","nmc":"NMC-12345"},
    {"id":2,"name":"Dr. Priya Gurung","specialty":"Dermatologist","avatar":"👩‍⚕️","rating":4.8,"reviews":189,"exp":"8 years","hospital":"Teaching Hospital","fee":600,"online":True,"slots":["10:00","11:00","14:30","16:00"],"bio":"Specialist in cosmetic dermatology, acne, eczema, and skin cancer screening.","nmc":"NMC-23456"},
    {"id":3,"name":"Dr. Anish Thapa","specialty":"Neurologist","avatar":"👨‍⚕️","rating":4.7,"reviews":156,"exp":"15 years","hospital":"BPKIHS","fee":1000,"online":False,"slots":["09:30","13:00","15:00"],"bio":"Expert in epilepsy, migraine, stroke management.","nmc":"NMC-34567"},
    {"id":4,"name":"Dr. Sita Maharjan","specialty":"Gynecologist","avatar":"👩‍⚕️","rating":4.9,"reviews":312,"exp":"10 years","hospital":"Maternity Hospital","fee":700,"online":True,"slots":["09:00","10:00","11:00","14:00"],"bio":"Women's health specialist focusing on reproductive health.","nmc":"NMC-45678"},
    {"id":5,"name":"Dr. Ram Bahadur KC","specialty":"Pediatrician","avatar":"👨‍⚕️","rating":4.8,"reviews":278,"exp":"11 years","hospital":"Kanti Children's Hospital","fee":500,"online":True,"slots":["09:00","10:30","13:00","14:30"],"bio":"Pediatric specialist with extensive experience in childhood diseases.","nmc":"NMC-56789"},
    {"id":6,"name":"Dr. Meena Poudel","specialty":"Psychiatrist","avatar":"👩‍⚕️","rating":4.6,"reviews":98,"exp":"7 years","hospital":"Patan Hospital","fee":900,"online":False,"slots":["11:00","13:00","14:00","16:00"],"bio":"Mental health expert specializing in anxiety and depression.","nmc":"NMC-67890"},
    {"id":7,"name":"Dr. Suresh Shrestha","specialty":"Orthopedist","avatar":"👨‍⚕️","rating":4.7,"reviews":203,"exp":"14 years","hospital":"Nepal Police Hospital","fee":800,"online":True,"slots":["09:00","10:00","13:30","15:30"],"bio":"Orthopedic surgeon with expertise in joint replacement.","nmc":"NMC-78901"},
    {"id":8,"name":"Dr. Kamala Tamang","specialty":"Ophthalmologist","avatar":"👩‍⚕️","rating":4.8,"reviews":145,"exp":"9 years","hospital":"Nepal Eye Hospital","fee":650,"online":True,"slots":["10:00","11:30","14:00","15:00"],"bio":"Eye specialist in cataract surgery and LASIK.","nmc":"NMC-89012"},
]
HOSPITALS = [
    {"id":1,"name":"Bir Hospital","location":"Mahaboudha, Kathmandu","rating":4.5,"specialties":15,"beds":600,"phone":"01-4221119"},
    {"id":2,"name":"Patan Hospital","location":"Lalitpur","rating":4.6,"specialties":18,"beds":450,"phone":"01-5522266"},
    {"id":3,"name":"Teaching Hospital","location":"Maharajgunj, Kathmandu","rating":4.4,"specialties":20,"beds":700,"phone":"01-4412303"},
    {"id":4,"name":"BPKIHS","location":"Dharan, Sunsari","rating":4.7,"specialties":22,"beds":500,"phone":"025-525555"},
    {"id":5,"name":"Kanti Children Hospital","location":"Maharajgunj, Kathmandu","rating":4.6,"specialties":12,"beds":350,"phone":"01-4411550"},
    {"id":6,"name":"Nepal Eye Hospital","location":"Tripureshwor, Kathmandu","rating":4.8,"specialties":6,"beds":200,"phone":"01-4228564"},
]
LAB_TESTS = [
    {"id":1,"name":"Complete Blood Count","price":450,"home_collection":True,"turnaround":"24h"},
    {"id":2,"name":"Blood Sugar (Fasting)","price":200,"home_collection":True,"turnaround":"4h"},
    {"id":3,"name":"Lipid Profile","price":700,"home_collection":True,"turnaround":"24h"},
    {"id":4,"name":"Thyroid Function Test","price":900,"home_collection":True,"turnaround":"48h"},
    {"id":5,"name":"Liver Function Test","price":800,"home_collection":True,"turnaround":"24h"},
    {"id":6,"name":"Kidney Function Test","price":750,"home_collection":True,"turnaround":"24h"},
    {"id":7,"name":"Urine Routine","price":150,"home_collection":True,"turnaround":"4h"},
    {"id":8,"name":"HbA1c","price":600,"home_collection":True,"turnaround":"24h"},
]
PACKAGES = [
    {"id":1,"name":"Basic Wellness","price":1499,"period":"year","includes":["Complete Blood Count","Urine Analysis","Blood Sugar Test","Doctor Consultation"]},
    {"id":2,"name":"Comprehensive Care","price":3999,"period":"year","includes":["Everything in Basic","Lipid Profile","Thyroid Function Test","ECG & Chest X-Ray","Unlimited Consultations"]},
    {"id":3,"name":"Executive Health","price":7999,"period":"year","includes":["Everything in Comprehensive","Full Body MRI","Cancer Marker Tests","Priority Appointments","Dedicated Care Manager"]},
]

# ── MUTABLE STORES ────────────────────────────────────────────
USERS          = {}   # email → user
TOKENS         = {}   # token → email
OTP_STORE      = {}   # email → {otp, expires, purpose, pending}
APPOINTMENTS   = {}   # id → appt
MESSAGES       = {}   # convo_id → [msgs]
LAB_BOOKINGS   = {}   # id → booking
REFERRALS      = {}   # id → referral
DOCTOR_CHANNEL = []   # list of posts
SSE_CLIENTS    = {}   # client_id → queue.Queue

DISCOUNT_CODES = {
    "WELCOME20": {"percent":20,"max_uses":1000,"uses":0,"description":"Welcome — 20% off"},
    "HEALTH30":  {"percent":30,"max_uses":500, "uses":0,"description":"Health Awareness — 30% off"},
    "FIRST50":   {"percent":50,"max_uses":200, "uses":0,"description":"First consultation — 50% off"},
    "NEWYEAR15": {"percent":15,"max_uses":2000,"uses":0,"description":"New Year special — 15% off"},
    "DOCTOR10":  {"percent":10,"max_uses":5000,"uses":0,"description":"Loyalty discount — 10% off"},
    "ADMIN100":  {"percent":100,"max_uses":10, "uses":0,"description":"Admin test code — free"},
}

# Pre-create admin account
USERS["admin@mediconnect.com"] = {
    "id": "admin-001", "name": "MediConnect Admin", "email": "admin@mediconnect.com",
    "phone": "+977-9800000001", "password": hashlib.sha256("admin123".encode()).hexdigest(),
    "role": "admin", "verified": True, "created_at": datetime.now().isoformat()
}

# ── HELPERS ───────────────────────────────────────────────────
def hash_pw(pw):   return hashlib.sha256(pw.encode()).hexdigest()
def gen_token():   return str(uuid.uuid4())
def gen_otp():     return ''.join(random.choices(string.digits, k=6))
def now_iso():     return datetime.now().isoformat()
def now_fmt():     return datetime.now().strftime("%b %d, %Y at %I:%M %p")
def now_time():    return datetime.now().strftime("%I:%M %p")

def get_user(req):
    token = req.headers.get('Authorization','').replace('Bearer ','')
    email = TOKENS.get(token)
    return USERS.get(email) if email else None

def ok(data=None, msg="Success", code=200):
    return jsonify({"success":True,"message":msg,"data":data or {}}), code

def err(msg="Error", code=400):
    return jsonify({"success":False,"message":msg}), code

def broadcast(etype, data):
    payload = json.dumps({"type":etype,"data":data,"ts":now_iso()})
    dead = []
    for cid, q in SSE_CLIENTS.items():
        try: q.put_nowait(payload)
        except: dead.append(cid)
    for cid in dead: SSE_CLIENTS.pop(cid, None)

# ── STATIC FILES ──────────────────────────────────────────────
@app.route('/')
def index(): return send_from_directory('.', 'index.html')

@app.route('/<path:f>')
def statics(f):
    if f.startswith('api/'): return err("Not found", 404)
    return send_from_directory('.', f)

# ── AUTH — REGISTER ───────────────────────────────────────────
@app.route('/api/auth/register', methods=['POST'])
def register():
    d = request.json or {}
    name     = d.get('name','').strip()
    email    = d.get('email','').lower().strip()
    phone    = d.get('phone','').strip()
    password = d.get('password','')
    role     = d.get('role','patient')
    if not all([name, email, password]): return err("Name, email and password required")
    if email in USERS:                   return err("Email already registered. Please login.")
    if len(password) < 6:                return err("Password must be at least 6 characters")
    if role not in ('patient','doctor'): return err("Role must be patient or doctor")
    otp = gen_otp()
    OTP_STORE[email] = {
        "otp": otp, "purpose": "register",
        "expires": (datetime.now()+timedelta(minutes=10)).isoformat(),
        "pending": {"id":str(uuid.uuid4()),"name":name,"email":email,"phone":phone,
                    "password":hash_pw(password),"role":role,"verified":False,"created_at":now_iso()}
    }
    send_email(email, "MediConnect — Verify Your Email",
        f"Hi {name},\n\nYour verification code is: {otp}\n\nExpires in 10 minutes.\n\n— MediConnect Team")
    return ok({"email":email,"dev_otp":otp}, "OTP sent! Check your email (or console in dev mode).", 201)

# ── AUTH — VERIFY OTP ─────────────────────────────────────────
@app.route('/api/auth/verify-otp', methods=['POST'])
def verify_otp():
    d = request.json or {}
    email = d.get('email','').lower().strip()
    otp   = d.get('otp','').strip()
    rec   = OTP_STORE.get(email)
    if not rec: return err("No pending verification. Please register again.")
    if datetime.fromisoformat(rec['expires']) < datetime.now():
        OTP_STORE.pop(email, None); return err("OTP expired. Please try again.")
    if rec['otp'] != otp: return err("Invalid OTP. Please check your email.")
    if rec['purpose'] == 'register':
        user = rec['pending']; user['verified'] = True
        USERS[email] = user; OTP_STORE.pop(email, None)
        token = gen_token(); TOKENS[token] = email
        return ok({"token":token,"user":{k:v for k,v in user.items() if k!='password'}},
                  "Email verified! Welcome to MediConnect.")
    if rec['purpose'] == 'login':
        OTP_STORE.pop(email, None)
        token = gen_token(); TOKENS[token] = email
        user = USERS[email]
        return ok({"token":token,"user":{k:v for k,v in user.items() if k!='password'}},
                  "Login successful! Welcome back.")
    return err("Unknown OTP purpose")

# ── AUTH — RESEND OTP ─────────────────────────────────────────
@app.route('/api/auth/resend-otp', methods=['POST'])
def resend_otp():
    email = (request.json or {}).get('email','').lower().strip()
    rec   = OTP_STORE.get(email)
    if not rec: return err("No pending verification for this email")
    otp = gen_otp(); rec['otp'] = otp
    rec['expires'] = (datetime.now()+timedelta(minutes=10)).isoformat()
    send_email(email, "MediConnect — New Verification Code",
               f"Your new code is: {otp}\n\nExpires in 10 minutes.")
    return ok({"dev_otp":otp}, "New OTP sent!")

# ── AUTH — LOGIN ──────────────────────────────────────────────
@app.route('/api/auth/login', methods=['POST'])
def login():
    d = request.json or {}
    email    = d.get('email','').lower().strip()
    password = d.get('password','')
    user = USERS.get(email)
    if not user or user['password'] != hash_pw(password): return err("Invalid email or password", 401)
    if not user.get('verified'): return err("Email not verified. Check your inbox.", 403)
    otp = gen_otp()
    OTP_STORE[email] = {"otp":otp,"purpose":"login",
                        "expires":(datetime.now()+timedelta(minutes=10)).isoformat()}
    send_email(email, "MediConnect — Login Code",
               f"Hi {user['name']},\n\nLogin code: {otp}\n\nExpires in 10 minutes.")
    return ok({"email":email,"requires_otp":True,"dev_otp":otp,
               "user_name":user['name'],"role":user['role']},
              "Verification code sent to your email.")

# ── AUTH — LOGOUT ─────────────────────────────────────────────
@app.route('/api/auth/logout', methods=['POST'])
def logout():
    TOKENS.pop(request.headers.get('Authorization','').replace('Bearer ',''), None)
    return ok({}, "Logged out.")

# ── AUTH — ME ─────────────────────────────────────────────────
@app.route('/api/auth/me')
def me():
    user = get_user(request)
    if not user: return err("Unauthorized", 401)
    return ok({k:v for k,v in user.items() if k != 'password'})

# ── DEV EMAILS ────────────────────────────────────────────────
@app.route('/api/dev/emails')
def dev_emails():
    return ok({"emails":EMAIL_LOG[-30:],"total":len(EMAIL_LOG)},
              "Simulated email log — remove in production")

# ── DOCTORS ───────────────────────────────────────────────────
@app.route('/api/doctors')
def get_doctors():
    sp = request.args.get('specialty','')
    av = request.args.get('available','')
    q  = request.args.get('q','').lower()
    docs = DOCTORS.copy()
    if sp: docs = [d for d in docs if d['specialty']==sp]
    if av=='true': docs = [d for d in docs if d['online']]
    if q: docs = [d for d in docs if q in d['name'].lower() or q in d['specialty'].lower() or q in d['hospital'].lower()]
    return ok({"doctors":docs,"total":len(docs)})

@app.route('/api/doctors/<int:did>')
def get_doctor(did):
    doc = next((d for d in DOCTORS if d['id']==did), None)
    return ok({"doctor":doc}) if doc else err("Doctor not found", 404)

@app.route('/api/doctors/<int:did>/slots')
def get_slots(did):
    date = request.args.get('date', datetime.now().strftime('%Y-%m-%d'))
    doc  = next((d for d in DOCTORS if d['id']==did), None)
    if not doc: return err("Doctor not found", 404)
    booked = [a['time'] for a in APPOINTMENTS.values()
              if a['doctor_id']==did and a['date']==date and a['status']!='cancelled']
    return ok({"slots":[s for s in doc['slots'] if s not in booked],"date":date})

@app.route('/api/doctors/apply', methods=['POST'])
def doctor_apply():
    d = request.json or {}
    if not all(d.get(k) for k in ['name','nmc','specialty','hospital','phone','email']):
        return err("All fields required")
    aid = f"DOCAPP-{str(uuid.uuid4())[:6].upper()}"
    send_email(d['email'], "MediConnect — Application Received",
               f"Dr. {d['name']},\n\nApplication ID: {aid}\n\nWe'll review and contact you within 24-48 hours.")
    return ok({"application_id":aid,"status":"under_review"}, "Application submitted!", 201)

# ── APPOINTMENTS ──────────────────────────────────────────────
@app.route('/api/appointments', methods=['POST'])
def book_appt():
    d = request.json or {}
    did,date,t,pname,pphone,pemail,reason,pay,code = (
        d.get('doctor_id'), d.get('date'), d.get('time'),
        d.get('patient_name'), d.get('patient_phone'), d.get('patient_email',''),
        d.get('reason',''), d.get('payment_method','esewa'),
        d.get('discount_code','').upper().strip()
    )
    if not all([did,date,t,pname,pphone]): return err("Missing required fields")
    doc = next((x for x in DOCTORS if x['id']==did), None)
    if not doc: return err("Doctor not found", 404)
    # Apply discount
    fee = doc['fee']; disc_pct = 0; disc_msg = ""
    if code:
        promo = DISCOUNT_CODES.get(code)
        if not promo: return err(f"Invalid discount code: {code}")
        if promo['uses'] >= promo['max_uses']: return err("Code limit reached")
        disc_pct = promo['percent']
        fee = round(doc['fee']*(1-disc_pct/100))
        disc_msg = f"{disc_pct}% off — {promo['description']}"
        promo['uses'] += 1
    aid = f"MC-{datetime.now().strftime('%Y%m%d')}-{str(uuid.uuid4())[:5].upper()}"
    appt = {"id":aid,"doctor_id":did,"doctor_name":doc['name'],"doctor_specialty":doc['specialty'],
            "patient_name":pname,"patient_phone":pphone,"patient_email":pemail,
            "date":date,"time":t,"reason":reason,"payment_method":pay,
            "original_fee":doc['fee'],"discount_code":code,"discount_pct":disc_pct,
            "final_fee":fee,"discount_msg":disc_msg,"status":"confirmed","created_at":now_iso()}
    APPOINTMENTS[aid] = appt
    if pemail:
        send_email(pemail, f"Appointment Confirmed #{aid}",
            f"Dr. {doc['name']} | {date} at {t}\nFee: Rs.{fee}\nID: {aid}")
    broadcast("new_appointment", {"doctor_id":did,"date":date,"time":t,"id":aid})
    return ok({"appointment":appt}, "Appointment booked successfully!", 201)

@app.route('/api/appointments')
def list_appts():
    phone = request.args.get('phone','')
    did   = request.args.get('doctor_id', type=int)
    appts = list(APPOINTMENTS.values())
    if phone: appts = [a for a in appts if a['patient_phone']==phone]
    if did:   appts = [a for a in appts if a['doctor_id']==did]
    return ok({"appointments":appts,"total":len(appts)})

@app.route('/api/appointments/<aid>')
def get_appt(aid):
    a = APPOINTMENTS.get(aid)
    return ok({"appointment":a}) if a else err("Not found", 404)

@app.route('/api/appointments/<aid>/cancel', methods=['PUT'])
def cancel_appt(aid):
    a = APPOINTMENTS.get(aid)
    if not a: return err("Not found", 404)
    a['status'] = 'cancelled'
    broadcast("appt_cancelled", {"id":aid})
    return ok({"appointment":a}, "Appointment cancelled")

# ── DISCOUNTS ─────────────────────────────────────────────────
@app.route('/api/discounts/validate', methods=['POST'])
def validate_discount():
    d    = request.json or {}
    code = d.get('code','').upper().strip()
    fee  = d.get('fee', 0)
    if not code: return err("Code required")
    promo = DISCOUNT_CODES.get(code)
    if not promo: return err("Invalid discount code")
    if promo['uses'] >= promo['max_uses']: return err("Code limit reached")
    discounted = round(fee*(1-promo['percent']/100))
    return ok({"code":code,"percent":promo['percent'],"description":promo['description'],
               "original_fee":fee,"discounted_fee":discounted,"savings":fee-discounted},
              f"{promo['percent']}% discount applied!")

@app.route('/api/discounts')
def list_discounts():
    active = [{"code":k,"percent":v['percent'],"description":v['description'],
               "remaining":v['max_uses']-v['uses']}
              for k,v in DISCOUNT_CODES.items() if v['uses']<v['max_uses'] and k!='ADMIN100']
    return ok({"discounts":active})

# ── MESSAGES ──────────────────────────────────────────────────
@app.route('/api/messages', methods=['POST'])
def send_msg():
    d = request.json or {}
    did,text,sender,pname = (d.get('doctor_id'),d.get('text','').strip(),
                              d.get('sender','patient'),d.get('patient_name','Patient'))
    if not did or not text: return err("doctor_id and text required")
    cid = f"p_{did}"; MESSAGES.setdefault(cid,[])
    msg = {"id":str(uuid.uuid4()),"sender":sender,"text":text,"patient_name":pname,
           "time":now_time(),"timestamp":now_iso()}
    MESSAGES[cid].append(msg)
    broadcast("new_message", {"convo":cid,"msg":msg})
    return ok({"message":msg}, "Sent", 201)

@app.route('/api/messages/<int:did>')
def get_msgs(did):
    return ok({"messages":MESSAGES.get(f"p_{did}",[]),"convo":f"p_{did}"})

@app.route('/api/messages/conversations')
def get_convos():
    convos = []
    for cid, msgs in MESSAGES.items():
        if msgs:
            did = int(cid.split('_')[1])
            doc = next((d for d in DOCTORS if d['id']==did), None)
            convos.append({"convo":cid,"doctor":doc,"last":msgs[-1],"count":len(msgs)})
    return ok({"conversations":convos})

# ── DOCTOR CHANNEL ────────────────────────────────────────────
@app.route('/api/doctor-channel/messages')
def channel_msgs():
    sp   = request.args.get('specialty','')
    type_f = request.args.get('type','')
    msgs = DOCTOR_CHANNEL.copy()
    if sp:     msgs = [m for m in msgs if m.get('specialty_tag')==sp]
    if type_f: msgs = [m for m in msgs if m.get('type')==type_f]
    msgs.sort(key=lambda x: x['timestamp'], reverse=True)
    return ok({"messages":msgs[:60],"total":len(msgs)})

@app.route('/api/doctor-channel/post', methods=['POST'])
def channel_post():
    d = request.json or {}
    did,text,mtype,sp_tag,urgency = (d.get('doctor_id'),d.get('text','').strip(),
        d.get('type','discussion'),d.get('specialty_tag',''),d.get('urgency','normal'))
    if not did or not text: return err("doctor_id and text required")
    doc = next((x for x in DOCTORS if x['id']==did), None)
    if not doc: return err("Doctor not found", 404)
    mid = str(uuid.uuid4())
    msg = {"id":mid,"doctor_id":did,"doctor_name":doc['name'],"doctor_specialty":doc['specialty'],
           "doctor_hospital":doc['hospital'],"text":text,"type":mtype,"specialty_tag":sp_tag,
           "urgency":urgency,"replies":[],"likes":[],"timestamp":now_iso(),"time_display":now_fmt()}
    DOCTOR_CHANNEL.append(msg)
    broadcast("channel_post", {"id":mid,"type":mtype,"doctor":doc['name'],"urgency":urgency})
    return ok({"message":msg}, "Posted", 201)

@app.route('/api/doctor-channel/reply', methods=['POST'])
def channel_reply():
    d = request.json or {}
    mid,did,text = d.get('message_id'),d.get('doctor_id'),d.get('text','').strip()
    if not all([mid,did,text]): return err("message_id, doctor_id, text required")
    parent = next((m for m in DOCTOR_CHANNEL if m['id']==mid), None)
    if not parent: return err("Message not found", 404)
    doc = next((x for x in DOCTORS if x['id']==did), None)
    if not doc: return err("Doctor not found", 404)
    reply = {"id":str(uuid.uuid4()),"doctor_id":did,"doctor_name":doc['name'],
             "doctor_specialty":doc['specialty'],"text":text,
             "timestamp":now_iso(),"time_display":now_time()}
    parent['replies'].append(reply)
    broadcast("channel_reply", {"message_id":mid,"reply":reply})
    return ok({"reply":reply}, "Reply posted", 201)

@app.route('/api/doctor-channel/like', methods=['POST'])
def channel_like():
    d = request.json or {}
    mid,did = d.get('message_id'),d.get('doctor_id')
    msg = next((m for m in DOCTOR_CHANNEL if m['id']==mid), None)
    if not msg: return err("Not found", 404)
    if did in msg['likes']: msg['likes'].remove(did); action="unliked"
    else: msg['likes'].append(did); action="liked"
    return ok({"likes":len(msg['likes']),"action":action})

# ── REFERRALS ─────────────────────────────────────────────────
@app.route('/api/referrals', methods=['POST'])
def create_referral():
    d = request.json or {}
    fdid,tdid,pname,page,pphone,reason,urgency = (
        d.get('from_doctor_id'),d.get('to_doctor_id'),d.get('patient_name'),
        d.get('patient_age'),d.get('patient_phone',''),d.get('reason',''),d.get('urgency','routine'))
    if not all([fdid,tdid,pname,reason]): return err("Missing required fields")
    fdoc = next((x for x in DOCTORS if x['id']==fdid), None)
    tdoc = next((x for x in DOCTORS if x['id']==tdid), None)
    if not fdoc: return err("Referring doctor not found", 404)
    if not tdoc: return err("Target doctor not found", 404)
    rid = f"REF-{datetime.now().strftime('%Y%m%d')}-{str(uuid.uuid4())[:5].upper()}"
    ref = {"id":rid,"from_doctor_id":fdid,"from_doctor":fdoc['name'],"from_specialty":fdoc['specialty'],
           "to_doctor_id":tdid,"to_doctor":tdoc['name'],"to_specialty":tdoc['specialty'],
           "patient_name":pname,"patient_age":page,"patient_phone":pphone,
           "reason":reason,"urgency":urgency,"status":"pending","created_at":now_iso()}
    REFERRALS[rid] = ref
    DOCTOR_CHANNEL.append({
        "id":str(uuid.uuid4()),"doctor_id":fdid,"doctor_name":fdoc['name'],
        "doctor_specialty":fdoc['specialty'],"doctor_hospital":fdoc['hospital'],
        "text":f"📋 Referral: {pname} (Age {page})\nFrom: {fdoc['name']} → To: {tdoc['name']} ({tdoc['specialty']})\nReason: {reason}\nUrgency: {urgency.upper()}",
        "type":"referral","specialty_tag":tdoc['specialty'],"urgency":urgency,
        "referral_id":rid,"replies":[],"likes":[],"timestamp":now_iso(),"time_display":now_fmt()})
    broadcast("new_referral", {"id":rid,"urgency":urgency,"to":tdoc['name']})
    return ok({"referral":ref}, "Referral created!", 201)

@app.route('/api/referrals')
def list_referrals():
    did  = request.args.get('doctor_id', type=int)
    role = request.args.get('role','to')
    refs = list(REFERRALS.values())
    if did:
        key = 'from_doctor_id' if role=='from' else 'to_doctor_id'
        refs = [r for r in refs if r[key]==did]
    return ok({"referrals":refs,"total":len(refs)})

@app.route('/api/referrals/<rid>/status', methods=['PUT'])
def update_ref(rid):
    ref = REFERRALS.get(rid)
    if not ref: return err("Not found", 404)
    status = (request.json or {}).get('status')
    if status not in ('accepted','completed','declined'): return err("Invalid status")
    ref['status'] = status; ref['updated_at'] = now_iso()
    broadcast("referral_updated", {"id":rid,"status":status})
    return ok({"referral":ref}, f"Referral {status}")

# ── OTHER ENDPOINTS ───────────────────────────────────────────
@app.route('/api/hospitals')
def get_hospitals(): return ok({"hospitals":HOSPITALS,"total":len(HOSPITALS)})

@app.route('/api/lab-tests')
def get_labs(): return ok({"tests":LAB_TESTS})

@app.route('/api/lab-tests/book', methods=['POST'])
def book_lab():
    d = request.json or {}
    pname,addr,date,phone,email = (d.get('patient_name'),d.get('address'),
        d.get('date'),d.get('phone'),d.get('email',''))
    if not all([pname,addr,date,phone]): return err("Missing fields")
    tests = [t for t in LAB_TESTS if t['id'] in d.get('test_ids',[])]
    total = sum(t['price'] for t in tests)
    bid = f"LAB-{str(uuid.uuid4())[:6].upper()}"
    bk = {"id":bid,"patient_name":pname,"address":addr,"collection_date":date,
          "phone":phone,"tests":tests,"total":total,"status":"scheduled","created_at":now_iso()}
    LAB_BOOKINGS[bid] = bk
    if email:
        send_email(email, f"Lab Tests Booked #{bid}", f"Total: Rs.{total} | Date: {date} | ID: {bid}")
    return ok({"booking":bk}, "Lab tests booked!", 201)

@app.route('/api/packages')
def get_pkgs(): return ok({"packages":PACKAGES})

@app.route('/api/packages/subscribe', methods=['POST'])
def sub_pkg():
    d = request.json or {}
    pkg = next((p for p in PACKAGES if p['id']==d.get('package_id')), None)
    if not pkg: return err("Package not found", 404)
    sid = f"PKG-{str(uuid.uuid4())[:6].upper()}"
    if d.get('email'):
        send_email(d['email'], f"Health Package Active — {pkg['name']}", f"ID: {sid} | Valid 1 year")
    return ok({"subscription_id":sid,"package":pkg,"status":"active"}, "Package activated!", 201)

@app.route('/api/instant-consult', methods=['POST'])
def instant():
    d = request.json or {}
    avail = [doc for doc in DOCTORS if doc['online']]
    if not avail: return err("No doctors available. Please try shortly.")
    sp = d.get('specialty','')
    matched = [x for x in avail if x['specialty']==sp]
    doc = matched[0] if matched else avail[0]
    sid = str(uuid.uuid4())[:8].upper()
    broadcast("instant_consult", {"session":sid,"patient":d.get('name','')})
    return ok({"session_id":sid,"doctor":doc,"estimated_wait":"Under 2 minutes"}, "Doctor assigned!", 201)

# ── ENHANCED CHAT / CONVERSATIONS ────────────────────────────
# In-memory store: convo_id → {participants, messages, typing}
CONVERSATIONS = {}  # "uid1:uid2" → {msgs:[], participants:[]}

def convo_id(a, b):
    """Canonical conversation ID — always smaller id first."""
    return ':'.join(sorted([str(a), str(b)]))

@app.route('/api/chat/conversations')
def list_conversations():
    user = get_user(request)
    if not user: return err("Unauthorized", 401)
    uid = user['id']
    result = []
    for cid, conv in CONVERSATIONS.items():
        if uid in conv.get('participants', []):
            other_id = [p for p in conv['participants'] if p != uid]
            other_id = other_id[0] if other_id else None
            other_user = USERS.get(TOKENS.get(other_id, ''), {})
            last_msg = conv['messages'][-1] if conv['messages'] else {}
            result.append({
                'convo_id': cid,
                'other_id': other_id,
                'other_name': conv.get('other_name', 'Unknown'),
                'other_role': conv.get('other_role', 'patient'),
                'last_message': last_msg.get('text', ''),
                'last_time': last_msg.get('timestamp', ''),
                'unread': conv.get(f'unread_{uid}', 0),
                'message_count': len(conv['messages']),
            })
    result.sort(key=lambda x: x['last_time'], reverse=True)
    return ok({'conversations': result, 'total': len(result)})

@app.route('/api/chat/messages/<convo>', methods=['GET'])
def get_chat_messages(convo):
    user = get_user(request)
    if not user: return err("Unauthorized", 401)
    conv = CONVERSATIONS.get(convo)
    if not conv: return ok({'messages': [], 'convo_id': convo})
    if user['id'] not in conv.get('participants', []):
        return err("Access denied", 403)
    # Reset unread for this user
    conv[f'unread_{user["id"]}'] = 0
    return ok({'messages': conv['messages'], 'convo_id': convo})

@app.route('/api/chat/send', methods=['POST'])
def send_chat():
    user = get_user(request)
    if not user: return err("Unauthorized", 401)
    d = request.json or {}
    to_id     = d.get('to_id', '').strip()
    text      = d.get('text', '').strip()
    msg_type  = d.get('type', 'text')   # text | image | audio | system
    content   = d.get('content', '')    # base64 data for image/audio

    if not to_id: return err("to_id required")
    if msg_type == 'text' and not text: return err("text required")

    cid = convo_id(user['id'], to_id)
    if cid not in CONVERSATIONS:
        CONVERSATIONS[cid] = {
            'participants': [user['id'], to_id],
            'messages': [],
            'other_name': d.get('other_name', 'User'),
            'other_role': d.get('other_role', 'patient'),
        }
    conv = CONVERSATIONS[cid]
    mid = str(uuid.uuid4())
    msg = {
        'id': mid,
        'from': user['id'],
        'from_name': user['name'],
        'from_role': user['role'],
        'to': to_id,
        'type': msg_type,
        'text': text,
        'content': content,  # base64 image/audio
        'duration': d.get('duration', ''),
        'timestamp': now_iso(),
        'time_display': now_time(),
        'read': False,
    }
    conv['messages'].append(msg)
    # Increment unread for recipient
    conv[f'unread_{to_id}'] = conv.get(f'unread_{to_id}', 0) + 1
    broadcast('new_chat_message', {'convo_id': cid, 'from': user['name'], 'type': msg_type})
    return ok({'message': msg, 'convo_id': cid}, "Message sent", 201)

@app.route('/api/chat/read', methods=['POST'])
def mark_read():
    user = get_user(request)
    if not user: return err("Unauthorized", 401)
    cid = (request.json or {}).get('convo_id', '')
    conv = CONVERSATIONS.get(cid)
    if not conv: return err("Conversation not found", 404)
    conv[f'unread_{user["id"]}'] = 0
    return ok({}, "Marked as read")

@app.route('/api/chat/typing', methods=['POST'])
def chat_typing():
    user = get_user(request)
    if not user: return err("Unauthorized", 401)
    d = request.json or {}
    broadcast('typing', {'from': user['name'], 'convo_id': d.get('convo_id', ''), 'is_typing': d.get('is_typing', True)})
    return ok({}, "ok")

@app.route('/api/chat/call-log', methods=['POST'])
def log_call():
    user = get_user(request)
    if not user: return err("Unauthorized", 401)
    d = request.json or {}
    cid = d.get('convo_id', '')
    call_type = d.get('call_type', 'audio')
    duration  = d.get('duration', '0:00')
    conv = CONVERSATIONS.get(cid)
    if not conv: return err("Conversation not found", 404)
    mid = str(uuid.uuid4())
    msg = {
        'id': mid, 'from': user['id'], 'from_name': user['name'],
        'from_role': user['role'], 'type': 'system',
        'text': f"{'Video' if call_type=='video' else 'Audio'} call",
        'call_type': call_type, 'duration': duration,
        'timestamp': now_iso(), 'time_display': now_time(), 'read': True,
    }
    conv['messages'].append(msg)
    return ok({'message': msg}, "Call logged", 201)


import base64

# Gemini API key — set this in your .env or directly here
GEMINI_API_KEY = 'YOUR_GEMINI_API_KEY_HERE'

# Store analysis history per doctor (in-memory)
AI_ANALYSES = {}   # doctor_email → [analysis records]

@app.route('/api/ai/analyze', methods=['POST'])
def ai_analyze():
    """
    Accepts multipart/form-data with:
      - file: image (required)
      - patient_name, patient_age, complaint, conditions, medications, notes (optional)
      - modules: comma-separated list of: findings,medicines,risks,lifestyle (default: all)
    Returns structured JSON with AI analysis.
    """
    user = get_user(request)
    if not user or user['role'] not in ('doctor', 'admin'):
        return err("Doctor access required", 403)

    if not GEMINI_API_KEY or GEMINI_API_KEY == 'YOUR_GEMINI_API_KEY_HERE':
        return err("Gemini API key not configured on server. Please set GEMINI_API_KEY.", 503)

    if 'file' not in request.files:
        return err("Medical document file required")

    f = request.files['file']
    if not f or f.filename == '':
        return err("No file uploaded")

    # Read file and encode to base64
    allowed_mimes = {'image/jpeg','image/png','image/webp','image/gif'}
    mime_type = f.content_type or 'image/jpeg'
    # Treat PDF as we cannot decode; require image upload
    if mime_type == 'application/pdf':
        return err("Please upload an image (JPG/PNG/WEBP). Convert PDF to image first.", 400)
    if mime_type not in allowed_mimes:
        return err(f"Unsupported file type: {mime_type}. Use JPG, PNG, or WEBP.")

    file_bytes = f.read()
    if len(file_bytes) > 20 * 1024 * 1024:
        return err("File too large. Maximum 20MB.")

    b64_data = base64.b64encode(file_bytes).decode('utf-8')

    # Patient context
    patient_name = request.form.get('patient_name', '').strip()
    patient_age  = request.form.get('patient_age', '').strip()
    complaint    = request.form.get('complaint', '').strip()
    conditions   = request.form.get('conditions', '').strip()
    medications  = request.form.get('medications', '').strip()
    notes        = request.form.get('notes', '').strip()
    modules_str  = request.form.get('modules', 'findings,medicines,risks,lifestyle')
    modules      = [m.strip() for m in modules_str.split(',') if m.strip()]

    context_parts = []
    if patient_name: context_parts.append(f"Patient Name: {patient_name}")
    if patient_age:  context_parts.append(f"Age/Gender: {patient_age}")
    if complaint:    context_parts.append(f"Chief Complaint: {complaint}")
    if conditions:   context_parts.append(f"Known Conditions: {conditions}")
    if medications:  context_parts.append(f"Current Medications: {medications}")
    if notes:        context_parts.append(f"Additional Notes: {notes}")
    context_str = "\n".join(context_parts)

    # Build Gemini prompt
    module_prompts = {
        "findings": '"findings": [{"finding": "...", "severity": "critical|warning|normal|info"}]',
        "medicines": '"medicines": [{"name": "...", "category": "...", "dosage": "...", "note": "..."}]',
        "risks": '"risks": [{"timeframe": "...", "condition": "...", "description": "...", "risk_level": "high|medium|low"}]',
        "lifestyle": '"lifestyle": [{"advice": "...", "severity": "info|warning|normal"}]',
    }
    requested_fields = ",\n  ".join([module_prompts[m] for m in modules if m in module_prompts])

    prompt = f"""You are an expert medical AI assistant supporting clinical decision-making for licensed doctors.
Analyse the provided medical document image carefully and respond ONLY with valid JSON.

{f'PATIENT CONTEXT:\n{context_str}\n' if context_str else ''}
Provide analysis in this EXACT JSON structure:
{{
  "document_type": "type of medical document identified",
  "confidence": 85,
  "summary": "2-3 sentence clinical summary",
  {requested_fields},
  "followup": [{{"advice": "...", "severity": "info|warning|normal"}}]
}}

IMPORTANT:
- Respond ONLY with valid JSON, no markdown backticks, no explanation outside JSON
- Be medically accurate and specific to the document content
- Use generic (INN) drug names for medicines
- Clearly flag critical abnormal values
- Base medicine suggestions on standard clinical guidelines
- Provide 4-7 findings, 3-6 medicines, 3-5 risks, 4-6 lifestyle tips as appropriate"""

    # Call Gemini API
    try:
        gemini_payload = {
            "contents": [{
                "parts": [
                    {"text": prompt},
                    {"inline_data": {"mime_type": mime_type, "data": b64_data}}
                ]
            }],
            "generationConfig": {
                "temperature": 0.2,
                "maxOutputTokens": 4096
            }
        }
        resp = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={GEMINI_API_KEY}",
            json=gemini_payload,
            timeout=60
        )
        if resp.status_code == 400:
            rd = resp.json()
            return err(f"Gemini API error: {rd.get('error',{}).get('message','Bad request')}", 400)
        if resp.status_code == 403:
            return err("Invalid or expired Gemini API key", 403)
        if not resp.ok:
            return err(f"Gemini API returned status {resp.status_code}", 502)

        gemini_data = resp.json()
        raw_text = (gemini_data.get('candidates', [{}])[0]
                               .get('content', {})
                               .get('parts', [{}])[0]
                               .get('text', ''))

        # Clean and parse JSON
        cleaned = raw_text.replace('```json', '').replace('```', '').strip()
        import re
        match = re.search(r'\{[\s\S]+\}', cleaned)
        if not match:
            return err("AI returned unstructured response. Please try again.", 500)
        result = json.loads(match.group(0))

    except requests.exceptions.Timeout:
        return err("Gemini API timed out. Please try again.", 504)
    except requests.exceptions.ConnectionError:
        return err("Cannot reach Gemini API. Check server network.", 503)
    except json.JSONDecodeError as je:
        return err(f"Failed to parse AI response: {str(je)}", 500)
    except Exception as e:
        return err(f"Analysis failed: {str(e)}", 500)

    # Store in history
    analysis_id = f"ANA-{str(uuid.uuid4())[:8].upper()}"
    record = {
        "id": analysis_id,
        "doctor_email": user['email'],
        "doctor_name": user['name'],
        "filename": f.filename,
        "patient_name": patient_name or "Anonymous",
        "modules": modules,
        "result": result,
        "created_at": now_iso()
    }
    AI_ANALYSES.setdefault(user['email'], []).append(record)
    # Keep last 50 per doctor
    AI_ANALYSES[user['email']] = AI_ANALYSES[user['email']][-50:]

    return ok({"analysis_id": analysis_id, "result": result, "modules": modules},
              "Analysis complete!", 200)


@app.route('/api/ai/history')
def ai_history():
    """Returns past AI analyses for the logged-in doctor."""
    user = get_user(request)
    if not user or user['role'] not in ('doctor', 'admin'):
        return err("Doctor access required", 403)
    records = AI_ANALYSES.get(user['email'], [])
    # Return without large base64 image data
    safe = [{k: v for k, v in r.items()} for r in records[-20:]]
    return ok({"analyses": list(reversed(safe)), "total": len(records)})


@app.route('/api/stats')
def stats():
    return ok({"total_doctors":len(DOCTORS),"available":sum(1 for d in DOCTORS if d['online']),
               "appointments":len(APPOINTMENTS),"hospitals":len(HOSPITALS),
               "users":len(USERS),"referrals":len(REFERRALS),
               "channel_posts":len(DOCTOR_CHANNEL)})

# ── ADMIN ENDPOINTS ───────────────────────────────────────────
@app.route('/api/admin/dashboard')
def admin_dashboard():
    user = get_user(request)
    if not user or user['role'] != 'admin': return err("Admin access required", 403)
    return ok({
        "stats": {"users":len(USERS),"appointments":len(APPOINTMENTS),
                  "referrals":len(REFERRALS),"channel_posts":len(DOCTOR_CHANNEL)},
        "users": [{k:v for k,v in u.items() if k!='password'} for u in USERS.values()],
        "appointments": list(APPOINTMENTS.values())[-20:],
        "referrals": list(REFERRALS.values())[-20:],
        "discount_usage": [{k:{"percent":v['percent'],"uses":v['uses'],"max":v['max_uses']}}
                           for k,v in DISCOUNT_CODES.items()],
    })

# ── REAL-TIME SSE ─────────────────────────────────────────────
@app.route('/api/realtime/stream')
def sse():
    cid = str(uuid.uuid4())
    q   = queue.Queue(maxsize=100)
    SSE_CLIENTS[cid] = q
    def stream():
        yield f"data: {json.dumps({'type':'connected','client_id':cid})}\n\n"
        try:
            while True:
                try:
                    payload = q.get(timeout=20)
                    yield f"data: {payload}\n\n"
                except queue.Empty:
                    yield ": ping\n\n"
        except GeneratorExit:
            SSE_CLIENTS.pop(cid, None)
    return Response(stream_with_context(stream()), mimetype='text/event-stream',
                    headers={"Cache-Control":"no-cache","Connection":"keep-alive",
                             "X-Accel-Buffering":"no","Access-Control-Allow-Origin":"*"})

# ── SEED DOCTOR CHANNEL ───────────────────────────────────────
def seed():
    DOCTOR_CHANNEL.extend([
        {"id":"s1","doctor_id":1,"doctor_name":"Dr. Rajesh Sharma","doctor_specialty":"Cardiologist",
         "doctor_hospital":"Bir Hospital","text":"Seeing 3 hypertensive emergencies in 2 days (BP >200/120). Anyone else noticing a spike? Could be cold weather related.",
         "type":"discussion","specialty_tag":"Cardiologist","urgency":"normal",
         "replies":[{"id":"r1","doctor_id":3,"doctor_name":"Dr. Anish Thapa","doctor_specialty":"Neurologist",
                     "text":"Yes — 2 hypertensive encephalopathy cases this week too.","timestamp":now_iso(),"time_display":now_time()}],
         "likes":[2,4,5,7],"timestamp":now_iso(),"time_display":now_fmt()},
        {"id":"s2","doctor_id":4,"doctor_name":"Dr. Sita Maharjan","doctor_specialty":"Gynecologist",
         "doctor_hospital":"Maternity Hospital","text":"📋 Seeking neurology input — 34F, 28wk pregnant, severe headaches + visual disturbances. BP normal, pre-eclampsia ruled out. Please advise urgently.",
         "type":"referral","specialty_tag":"Neurologist","urgency":"urgent",
         "replies":[],"likes":[1,3],"timestamp":now_iso(),"time_display":now_fmt()},
        {"id":"s3","doctor_id":5,"doctor_name":"Dr. Ram Bahadur KC","doctor_specialty":"Pediatrician",
         "doctor_hospital":"Kanti Children's Hospital","text":"📢 Rotavirus vaccine now available at Kanti. Limited stock — refer eligible children under 2 years this week.",
         "type":"announcement","specialty_tag":"","urgency":"normal",
         "replies":[],"likes":[1,2,4,7,8],"timestamp":now_iso(),"time_display":now_fmt()},
    ])

seed()

if __name__ == '__main__':
    print("\n" + "="*55)
    print("  ⊕  MediConnect v2 API Server")
    print("="*55)
    print("  🌐  App:      http://localhost:5000")
    print("  🔐  Login:    http://localhost:5000/auth.html")
    print("  👑  Admin:    http://localhost:5000/admin.html")
    print("  👨‍⚕️  Channel:  http://localhost:5000/doctor-channel.html")
    print("  📧  Emails:   http://localhost:5000/api/dev/emails")
    print("  📡  SSE:      http://localhost:5000/api/realtime/stream")
    print("="*55)
    print("  Admin login: admin@mediconnect.com / admin123")
    print("  Discount codes: WELCOME20 | HEALTH30 | FIRST50")
    print("="*55 + "\n")
    app.run(debug=True, port=5000, host='0.0.0.0', threaded=True)