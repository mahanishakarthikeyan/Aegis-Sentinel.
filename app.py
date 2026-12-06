"""Aegis Sentinel: AI command centre for Fire NOC applications (single file).
Run:  python -m streamlit run app.py
AI:   Google Gemini (free tier). Configure GEMINI_API_KEY privately in environment or Streamlit Secrets.
All records are synthetic demo data. Humans keep final authority on every decision.
"""
import csv
import datetime as dt
import io
import json
import os
import re
import sqlite3
import hashlib
import secrets
from pathlib import Path
import requests
import streamlit as st
from pypdf import PdfReader
st.set_page_config(
    page_title="Aegis Sentinel",
    page_icon="🛡️",
    layout="wide"
)

def aegis_escape(value):
    return (
        str(value)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&#39;")
    )

def aegis_table(data, **kwargs):
    if not data:
        st.info("No data available.")
        return

    if hasattr(data, "to_dict"):
        data = data.to_dict("records")

    if not isinstance(data, list):
        st.write(data)
        return

    headers = ""
    body = ""

    if data:
        headers = "".join(
            f"<th>{aegis_escape(key)}</th>" for key in data[0].keys()
        )

        for row in data:
            cells = "".join(
                f"<td>{aegis_escape(value)}</td>"
                for value in row.values()
            )
            body += f"<tr>{cells}</tr>"

    st.markdown(
        f"""
        <div style="overflow-x:auto;width:100%">
        <table style="width:100%;border-collapse:collapse;font-size:14px">
        <thead>
        <tr style="background:#25344a;color:white">{headers}</tr>
        </thead>
        <tbody>{body}</tbody>
        </table>
        </div>
        <style>
        table th, table td {{
            padding:10px;
            border:1px solid #526176;
            text-align:left;
        }}
        table tbody tr:nth-child(even) {{
            background:rgba(128,128,128,0.10);
        }}
        </style>
        """,
        unsafe_allow_html=True
    )







def aegis_bar_chart(data, **kwargs):
    if not hasattr(data, "items") or not data:
        st.info("No chart data available.")
        return

    items = list(data.items())
    numbers = []

    for label, value in items:
        try:
            numbers.append(float(value))
        except (TypeError, ValueError):
            numbers.append(0.0)

    maximum = max(numbers) if max(numbers) > 0 else 1
    chart = ""

    for (label, value), number in zip(items, numbers):
        width = max(0, min(100, number / maximum * 100))
        chart += f"""
        <div style="margin:12px 0">
          <div style="display:flex;justify-content:space-between;margin-bottom:5px;font-size:13px">
            <span>{aegis_escape(label)}</span>
            <strong>{aegis_escape(value)}</strong>
          </div>
          <div style="background:#354052;height:13px;border-radius:8px;overflow:hidden">
            <div style="background:linear-gradient(90deg,#F97316,#FDBA3B);height:13px;width:{width}%;border-radius:8px;box-shadow:0 0 10px rgba(249,115,22,.25)"></div>
          </div>
        </div>
        """

    st.markdown(chart, unsafe_allow_html=True)


st.dataframe = aegis_table
st.bar_chart = aegis_bar_chart

    # PASTE THE THREE HELPER DEFINITIONS HERE 
st.dataframe = aegis_table
st.bar_chart = aegis_bar_chart

# ------------------------------------------------------------------ CSS
st.markdown("""<style>
/* Aegis Sentinel visual refresh: styling only; application logic is unchanged. */
:root {
  --aegis-bg: #071426;
  --aegis-panel: #10243b;
  --aegis-panel-2: #142b45;
  --aegis-border: rgba(148, 163, 184, .20);
  --aegis-text: #edf4fc;
  --aegis-muted: #a9bad0;
  --aegis-orange: #f97316;
  --aegis-gold: #fbbf24;
}
.stApp {
  background: radial-gradient(ellipse at 85% 0%, #17324e 0%, transparent 38%),
              linear-gradient(145deg, #071426 0%, #0a1a2d 55%, #0b2036 100%);
  color: var(--aegis-text);
}
[data-testid="stAppViewContainer"] { background: transparent; }
[data-testid="stHeader"] { background: rgba(7,20,38,.82); }
.main .block-container { padding-top: 1.5rem; padding-bottom: 2.5rem; max-width: 1500px; }
h1, h2, h3, h4, p, li, label, [data-testid="stMarkdownContainer"] { color: var(--aegis-text); }
h1, h2, h3 { letter-spacing: -.025em; }
small, .stCaption, [data-testid="stCaptionContainer"] { color: var(--aegis-muted) !important; }
a { color: #fd9a45 !important; }

/* Navigation */
section[data-testid="stSidebar"] {
  background: linear-gradient(180deg, #081629 0%, #0d2036 100%);
  border-right: 1px solid rgba(249,115,22,.25);
}
section[data-testid="stSidebar"] label *,
section[data-testid="stSidebar"] .stMarkdown *,
section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] * { color: #e6eef7 !important; }
section[data-testid="stSidebar"] [data-testid="stRadio"] label { padding: 5px 8px; border-radius: 8px; }
section[data-testid="stSidebar"] [data-testid="stRadio"] label:hover { background: rgba(249,115,22,.13); }
section[data-testid="stSidebar"] button { border-color: rgba(249,115,22,.35) !important; }
section[data-testid="stSidebar"] button *,
section[data-testid="stSidebar"] [data-testid="stAlert"] *,
section[data-testid="stSidebar"] input { color: #10243b !important; }

/* Reply-language dropdown: light control with dark selected text for clear contrast. */
section[data-testid="stSidebar"] [data-testid="stSelectbox"] [data-baseweb="select"] > div {
  background: #f8fafc !important;
  background-color: #f8fafc !important;
  border: 1px solid #f97316 !important;
}
section[data-testid="stSidebar"] [data-testid="stSelectbox"] [data-baseweb="select"] span,
section[data-testid="stSidebar"] [data-testid="stSelectbox"] [data-baseweb="select"] input,
section[data-testid="stSidebar"] [data-testid="stSelectbox"] [data-baseweb="select"] div,
section[data-testid="stSidebar"] [data-testid="stSelectbox"] [data-baseweb="select"] svg {
  color: #10243b !important;
  fill: #10243b !important;
  -webkit-text-fill-color: #10243b !important;
}
/* Keep the opened language choices readable too. */
div[role="listbox"], div[role="listbox"] div[role="option"] {
  color: #10243b !important;
  background-color: #ffffff !important;
}
div[role="listbox"] div[role="option"] * {
  color: #10243b !important;
  -webkit-text-fill-color: #10243b !important;
}
div[role="listbox"] div[role="option"]:hover {
  background-color: #ffedd5 !important;
  color: #10243b !important;
}

/* Fire-service photographic banner. Unsplash image is used as a remote decorative asset. */
.banner {
  background-image:
    linear-gradient(100deg, rgba(5,17,32,.97) 0%, rgba(7,25,44,.88) 48%, rgba(9,29,48,.42) 100%),
    url('https://images.unsplash.com/photo-1660323671848-928629deddca?auto=format&fit=crop&w=1800&q=85');
  background-position: center 48%;
  background-size: cover;
  background-repeat: no-repeat;
  color: #fff;
  padding: 25px 28px;
  border: 1px solid rgba(251,146,60,.30);
  border-left: 4px solid var(--aegis-orange);
  border-radius: 17px;
  margin-bottom: 20px;
  box-shadow: 0 12px 32px rgba(0,0,0,.22);
}
.banner h1 { color: #fff !important; margin: 0; font-size: clamp(25px, 3vw, 34px); font-weight: 750; }
.banner p { color: #d8e4f2 !important; margin: 6px 0 0; max-width: 760px; }
.note { background: #3a2a18; border-left: 4px solid var(--aegis-gold); padding: 10px 14px; border-radius: 8px; font-size: 13px; color: #ffedc2; }

/* Metric cards and content surfaces */
[data-testid="stMetric"] {
  background: linear-gradient(145deg, #132b45, #0e2036);
  border: 1px solid var(--aegis-border);
  border-top: 2px solid rgba(249,115,22,.75);
  border-radius: 13px;
  padding: 14px 16px;
  box-shadow: 0 8px 22px rgba(0,0,0,.14);
}
[data-testid="stMetricLabel"] *, [data-testid="stMetricDelta"] * { color: #b8c8da !important; }
[data-testid="stMetricValue"] { color: #fff !important; }
div[data-testid="stExpander"] { background: rgba(16,36,59,.82); border: 1px solid var(--aegis-border); border-radius: 12px; }
[data-testid="stForm"] { background: rgba(16,36,59,.72); border: 1px solid var(--aegis-border); border-radius: 14px; padding: 16px; }
[data-testid="stTabs"] [data-baseweb="tab-list"] { gap: 8px; }
[data-testid="stTabs"] button[role="tab"] { color: #cbd8e7; border-radius: 8px 8px 0 0; }
[data-testid="stTabs"] button[role="tab"][aria-selected="true"] { color: #ffad65; border-bottom: 3px solid var(--aegis-orange); }

/* Inputs */
input, textarea, [data-baseweb="select"] > div {
  background-color: #10243b !important;
  color: #f2f6fb !important;
  border-color: #40546b !important;
}
[data-testid="stFileUploader"] section { background: #10243b; border: 1px dashed #f97316; border-radius: 12px; }
[data-testid="stFileUploader"] * { color: #eaf1fa !important; }

/* Buttons */
div.stButton > button, div.stFormSubmitButton > button, [data-testid="stDownloadButton"] button {
  background: linear-gradient(100deg, #ea580c, #f97316) !important;
  color: #fff !important;
  border: 1px solid #fb923c !important;
  border-radius: 9px !important;
  font-weight: 650 !important;
  transition: transform .15s ease, box-shadow .15s ease;
}
div.stButton > button:hover, div.stFormSubmitButton > button:hover, [data-testid="stDownloadButton"] button:hover {
  box-shadow: 0 6px 18px rgba(249,115,22,.28);
  transform: translateY(-1px);
}
button[kind="secondary"] { background: #18324d !important; }

/* Tables, charts and progress indicators */
[data-testid="stDataFrame"], [data-testid="stTable"] { border: 1px solid var(--aegis-border); border-radius: 10px; overflow: hidden; }
table th { background: #1a3552 !important; color: #fff !important; }
table td { color: #e7eef7 !important; }
div[data-testid="stProgress"] > div > div > div { background: linear-gradient(90deg,#f97316,#fbbf24) !important; }
[role="progressbar"] > div { background: linear-gradient(90deg,#f97316,#fbbf24) !important; }
[data-testid="stAlert"] { border-radius: 10px; }
hr { border-color: rgba(148,163,184,.20) !important; }
</style>""", unsafe_allow_html=True)
         

# ------------------------------------------------------------------ persistent accounts and applicant applications
DB_PATH = os.getenv("AEGIS_DB_PATH", "aegis_sentinel.db")
UPLOAD_DIR = Path("aegis_uploads")
UPLOAD_DIR.mkdir(exist_ok=True)


def db():
    conn = sqlite3.connect(DB_PATH, timeout=20)
    conn.row_factory = sqlite3.Row
    return conn


def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 180000).hex()
    return salt + "$" + digest


def verify_password(password, stored):
    try:
        salt, digest = stored.split("$", 1)
        return secrets.compare_digest(hash_password(password, salt).split("$", 1)[1], digest)
    except Exception:
        return False
    
def init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('Applicant','Officer','Admin')),
            created_at TEXT NOT NULL)""")

        con.execute("""CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT, app_no TEXT UNIQUE NOT NULL, user_id INTEGER NOT NULL,
            applicant_name TEXT NOT NULL, email TEXT NOT NULL, building_name TEXT NOT NULL,
            building_type TEXT NOT NULL, address TEXT NOT NULL, phone TEXT NOT NULL,
            area_sqft INTEGER, floors INTEGER, description TEXT, document_name TEXT, document_path TEXT,
            status TEXT NOT NULL DEFAULT 'Submitted', officer_note TEXT DEFAULT '',
            submitted_at TEXT NOT NULL, updated_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id))""")

        # Create demo staff accounts
        for name, email, secret_name, role in [
            ("Demo Officer", "officer@aegis.demo", "AEGIS_OFFICER_PASSWORD", "Officer"),
            ("Demo Administrator", "admin@aegis.demo", "AEGIS_ADMIN_PASSWORD", "Admin")
        ]:
            pw = os.getenv(secret_name, "").strip()

            if not pw:
                try:
                    pw = str(st.secrets.get(secret_name, "")).strip()
                except Exception:
                    pw = ""

            if pw:
                existing = con.execute(
                    "SELECT id FROM users WHERE email=?", (email,)
                ).fetchone()

                if existing:
                    con.execute(
                        "UPDATE users SET password_hash=? WHERE email=?",
                        (hash_password(pw), email)
                    )
                else:
                    con.execute(
                        "INSERT INTO users(name,email,password_hash,role,created_at) VALUES(?,?,?,?,?)",
                        (name, email, hash_password(pw), role,
                         dt.datetime.now().isoformat(timespec="seconds"))
                    )
init_db()


def register_user(name, email, password):
    try:
        with db() as con:
            con.execute("INSERT INTO users(name,email,password_hash,role,created_at) VALUES(?,?,?,?,?)",
                        (name.strip(), email.strip().lower(), hash_password(password), "Applicant", dt.datetime.now().isoformat(timespec="seconds")))
        return True, "Account created. Please log in."
    except sqlite3.IntegrityError:
        return False, "An account with this email already exists."


def authenticate(email, password):
    with db() as con:
        user = con.execute("SELECT * FROM users WHERE email=?", (email.strip().lower(),)).fetchone()
    if user and verify_password(password, user["password_hash"]):
        return dict(user)
    return None


def save_application(user, building, btype, address, phone, area, floors, description, upload):
    now = dt.datetime.now().isoformat(timespec="seconds")
    app_no = "AS-" + dt.datetime.now().strftime("%y%m%d") + "-" + secrets.token_hex(3).upper()
    doc_name, doc_path = "", ""
    if upload is not None:
        safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", upload.name)
        doc_name = safe_name
        doc_path = str(UPLOAD_DIR / (app_no + "_" + safe_name))
        Path(doc_path).write_bytes(upload.getvalue())
    with db() as con:
        con.execute("""INSERT INTO applications(app_no,user_id,applicant_name,email,building_name,building_type,address,phone,area_sqft,floors,description,document_name,document_path,status,submitted_at,updated_at)
                     VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,'Submitted',?,?)""",
                     (app_no, user["id"], user["name"], user["email"], building, btype, address, phone, area, floors, description, doc_name, doc_path, now, now))
    return app_no


def list_applications(user_id=None):
    with db() as con:
        if user_id is None:
            rows = con.execute("SELECT * FROM applications ORDER BY submitted_at DESC").fetchall()
        else:
            rows = con.execute("SELECT * FROM applications WHERE user_id=? ORDER BY submitted_at DESC", (user_id,)).fetchall()
    return [dict(r) for r in rows]


def update_application(app_id, status, note):
    with db() as con:
        con.execute("UPDATE applications SET status=?, officer_note=?, updated_at=? WHERE id=?",
                    (status, note.strip(), dt.datetime.now().isoformat(timespec="seconds"), app_id))


# ------------------------------------------------------------------ demo data
CASES = [
    dict(id="FIRENOC-2408", name="Sunrise Multispecialty Hospital", type="Hospital", zone="North", days=2, missing=3, insp="Pending", follow=5, stage=2),
    dict(id="FIRENOC-2411", name="Metro Cinema Complex", type="Cinema", zone="Central", days=6, missing=1, insp="Scheduled", follow=2, stage=2),
    dict(id="FIRENOC-2415", name="Westside Warehouse", type="Godown", zone="South", days=1, missing=2, insp="Pending", follow=7, stage=1),
    dict(id="FIRENOC-2420", name="Greenfield Offices", type="Office", zone="North", days=18, missing=0, insp="Completed", follow=0, stage=3),
    dict(id="FIRENOC-2424", name="Lakeview Apartments", type="Residential", zone="Central", days=11, missing=1, insp="Scheduled", follow=1, stage=2),
    dict(id="FIRENOC-2429", name="Orchid School", type="School", zone="South", days=3, missing=2, insp="Pending", follow=4, stage=1),
]
STAGE_NAMES = ["Submitted", "Scrutiny", "Inspection", "Compliance", "NOC issued"]
INSP = [dict(name="Inspector A", zone="North", active=4), dict(name="Inspector B", zone="Central", active=8), dict(name="Inspector C", zone="South", active=5)]
STAGES = {"Submission": 1.2, "Scrutiny": 6.4, "Inspection": 5.8, "Compliance": 3.1, "NOC issue": 1.4}
RENEW = [("City Care Hospital", "TN-FN-1028", 18), ("Metro Cinema", "TN-FN-0944", 10), ("Westside Warehouse", "TN-FN-0831", 96),
         ("Lakeview Apartments", "TN-FN-0702", 7), ("Orchid School", "TN-FN-0655", 45), ("Greenfield Offices", "TN-FN-0512", 210)]
CHECKLIST = {"Application form": ["application form"], "Approved building plan": ["building plan", "approved plan"],
             "Fire system layout": ["fire system", "layout", "sprinkler", "hydrant"], "Ownership / occupancy proof": ["ownership", "occupancy"],
             "Previous NOC": ["previous noc", "earlier noc", "renewal"]}


def drivers(c):
    d = [(f"Statutory deadline in {c['days']} days", 30 if c["days"] <= 3 else 20 if c["days"] <= 7 else 5)]
    if c["missing"]: d.append((f"{c['missing']} mandatory document(s) missing", min(25, c["missing"] * 8 + 1)))
    if c["insp"] != "Completed": d.append(("Inspection not completed" if c["insp"] == "Pending" else "Inspection scheduled, not yet done", 20 if c["insp"] == "Pending" else 10))
    if c["follow"] >= 3: d.append((f"No applicant response in {c['follow']} days", min(17, c["follow"] * 3 + 2)))
    return d


def score(c): return min(100, sum(p for _, p in drivers(c)))
def band(c): return "Critical" if c["days"] <= 3 or score(c) >= 85 else "Watch" if c["days"] <= 7 or score(c) >= 60 else "On track"
def delay(c): return int(score(c) * 0.89)  # illustrative estimate, NOT a trained model
def renew_status(d): return "Expired" if d < 0 else "Urgent" if d <= 14 else "Reminder due" if d <= 30 else "On track"
def case_by_id(i): return next((c for c in CASES if c["id"] == i), CASES[0])


# ------------------------------------------------------------------ state + audit
S = st.session_state
SEED = [dict(Time="21:42", Actor="AI", Kind="ai", Event="Delay-risk recommendation generated · FIRENOC-2408 · reasons shown"),
        dict(Time="20:15", Actor="Officer · Station 04", Kind="human", Event="Override recorded · FIRENOC-2411 · inspection moved forward"),
        dict(Time="18:30", Actor="AI", Kind="ai", Event="Document pre-check suggestion · FIRENOC-2415 · officer verified")]
for k, v in dict(audit=SEED, chat=[], issued=[], last_model="", role="Officer").items():
    if k not in S: S[k] = v


def log(actor, kind, event):
    S.audit.insert(0, dict(Time=dt.datetime.now().strftime("%H:%M"), Actor=actor, Kind=kind, Event=event))


def counts():
    return dict(ai_recommendations_logged=46 + sum(1 for a in S.audit if a["Kind"] == "ai") - 2,
                human_overrides=5 + sum(1 for a in S.audit if a["Kind"] == "human") - 1, unexplained_actions=0)


# ------------------------------------------------------------------ AI core (auto-picks a working Gemini model)
URL = "https://generativelanguage.googleapis.com/v1beta/models/{}:generateContent"


def key_info():
    k = (os.getenv("GEMINI_API_KEY") or "").strip().strip('"')
    if k: return k, "environment variable"
    try: k = (st.secrets.get("GEMINI_API_KEY", "") or "").strip()
    except Exception: k = ""
    return (k, "Streamlit secrets") if k else ("", "none")

def get_key(): return key_info()[0]


@st.cache_data(ttl=3600, show_spinner=False)
def pick_models(key):
    out = []
    try:
        r = requests.get("https://generativelanguage.googleapis.com/v1beta/models?pageSize=200", headers={"x-goog-api-key": key}, timeout=20).json()
        for m in r.get("models", []):
            n = m["name"].replace("models/", "")
            if "generateContent" in m.get("supportedGenerationMethods", []) and "flash" in n and not any(x in n for x in ("image", "tts", "live", "audio", "embed", "robot", "computer")):
                v = re.search(r"gemini-(\d+(?:\.\d+)?)", n)
                out.append(("lite" in n, float(v.group(1)) if v else 0.0, n))
    except Exception:
        pass
    return [n for _, _, n in sorted(out, reverse=True)]


def _call(prompt, key):
    err = ""
    cands = [m for m in [os.getenv("GEMINI_MODEL")] + pick_models(key)[:4] + ["gemini-flash-latest"] if m]
    for m in dict.fromkeys(cands):
        try:
            j = requests.post(URL.format(m), headers={"x-goog-api-key": key, "Content-Type": "application/json"},
                              json={"contents": [{"role": "user", "parts": [{"text": prompt}]}]}, timeout=60).json()
            parts = ((j.get("candidates") or [{}])[0].get("content") or {}).get("parts") or []
            txt = "".join(p.get("text", "") for p in parts).strip()
            if txt:
                S.last_model = m
                return txt, ""
            err = f"{m}: " + str((j.get("error") or {}).get("message") or j.get("promptFeedback") or "empty reply")[:250]
        except Exception as e:
            err = f"{m}: {type(e).__name__}"
    return "", err


def ai(prompt, why):
    key = get_key()
    if not key: return None
    with st.spinner("Aegis Sentinel is thinking..."):
        txt, err = _call(prompt, key)
    if txt:
        log("AI", "ai", f"{why} · model {S.last_model} · awaiting human review")
        return txt
    st.warning("AI is unavailable right now. Google said: " + err + " (built-in fallback shown instead)")
    return None


SYSTEM = ("You are Aegis Sentinel, an AI assistant for Fire Department NOC officers and administrators. "
          "Answer ANY question the user asks. For questions about applications, inspectors, renewals, analytics or the audit log, use ONLY the DATA below and never invent IDs or numbers; "
          "if the data does not contain the answer, say so. For general questions (fire safety, NOC process, writing, explanations) answer helpfully and say rules differ by state, so verify with official guidelines. "
          "You only recommend. Human officers make every approval, rejection or override decision. Be clear and simple. Keep answers under 120 words unless drafting a letter.")


def context():
    apps = [dict(id=c["id"], name=c["name"], type=c["type"], zone=c["zone"], days_left=c["days"], missing_docs=c["missing"], inspection=c["insp"],
                 days_since_applicant_response=c["follow"], attention_score=score(c), band=band(c), reasons=[d[0] for d in drivers(c)], noc_issued=c["id"] in S.issued) for c in CASES]
    ren = [dict(building=b, noc_id=i, days_to_expiry=d, status=renew_status(d)) for b, i, d in RENEW]
    return json.dumps(dict(role=S.role, today=str(dt.date.today()), applications=apps, inspectors=INSP, stage_wait_days=STAGES, renewals=ren, audit=counts()))



def local_answer(q):
    """Built-in answers so the assistant never fails, even with no AI key or no quota."""
    l = q.lower()
    m = re.search(r"(\d{4})", l)
    cid = next((c for c in CASES if m and m.group(1) in c["id"]), None)

    if cid:
        return f"{cid['id']} ({cid['name']}): {cid['days']} days left, band {band(cid)}, score {score(cid)}/100. Reasons: " + "; ".join(d[0] for d in drivers(cid)) + ". A human officer must decide next steps."

    if any(w in l for w in ("urgent", "critical", "first", "priority", "risk", "at risk")):
        top = sorted(CASES, key=lambda c: (c["days"], -score(c)))[:3]
        return "Handle these first: " + "; ".join(f"{c['id']} {c['name']} ({c['days']} days, score {score(c)})" for c in top) + "."

    if any(w in l for w in ("pending", "missing", "document")):
        return "Missing documents: " + "; ".join(f"{c['id']}: {c['missing']}" for c in CASES if c["missing"]) + "."

    if "inspect" in l:
        return "Inspector workload: " + "; ".join(f"{i['name']} ({i['zone']}) {i['active']} active" for i in INSP) + ". Use the Inspection Planner for a suggested assignment."

    if any(w in l for w in ("bottleneck", "delay", "queue", "slow", "wait")):
        w = max(STAGES, key=STAGES.get)
        return f"Longest wait is {w} at {STAGES[w]} days. Inspection also waits long ({STAGES['Inspection']} days)."

    if any(w in l for w in ("renew", "expir")):
        return "Renewals: " + "; ".join(f"{b} in {d} days ({renew_status(d)})" for b, _, d in RENEW) + "."

    if any(w in l for w in ("audit", "override", "log", "accountab")):
        return "Audit counters: " + ", ".join(f"{k.replace('_', ' ')} {v}" for k, v in counts().items()) + "."

    if any(w in l for w in ("remind", "draft", "message", "notice")):
        c = max(CASES, key=score)
        return f"Draft: Your Fire NOC application {c['id']} has pending documents. Please submit the required evidence before the deadline. Fire Department. (An officer must review before sending.)"

    return "AI is not connected, so I can only answer from the built-in demo data. Ask about urgent cases, missing documents, inspectors, bottlenecks, renewals, or the audit log. Configure GEMINI_API_KEY privately to enable open questions."


def banner(title, sub):
    st.markdown(f'<div class="banner"><h1>🛡️ {title}</h1><p>{sub}</p></div>', unsafe_allow_html=True)


# ------------------------------------------------------------------ pages

def demo_application_rows():
    """Present the six seeded demo cases in the same display shape as applications."""
    rows = []
    for c in CASES:
        stage_index = max(0, min(int(c["stage"]), len(STAGE_NAMES) - 1))
        rows.append({
            "Reference": c["id"],
            "Applicant": "Demo applicant",
            "Building": c["name"],
            "Type": c["type"],
            "Zone": c["zone"],
            "Status": STAGE_NAMES[stage_index],
            "Days left": c["days"],
            "Missing documents": c["missing"],
            "Inspection": c["insp"],
            "Attention": band(c),
        })
    return rows


def p_board():
    banner(
        "Today’s Fuse Board",
        "Overview of the six seeded demo cases and real applicant submissions."
    )

    live_apps = list_applications()
    demo_rows = demo_application_rows()

    demo_pending = len(demo_rows)  # Seeded cases are all still in progress.
    live_pending = sum(x["status"] not in ("Approved", "Rejected") for x in live_apps)
    approved = sum(x["status"] == "Approved" for x in live_apps)
    rejected = sum(x["status"] == "Rejected" for x in live_apps)

    k = st.columns(4)
    k[0].metric("Total applications", len(demo_rows) + len(live_apps))
    k[1].metric("Pending review", demo_pending + live_pending)
    k[2].metric("Approved", approved)
    k[3].metric("Rejected", rejected)
    st.caption(f"Includes {len(demo_rows)} preloaded demo cases and {len(live_apps)} real applicant submissions. Approved/rejected counts apply to real submissions only.")

    st.subheader("Demo application records")
    st.caption("These six preloaded records power the demonstration pages. They are sample data, not public applicant submissions.")
    q = st.text_input(
        "Search demo records by reference or building",
        key="board_demo_search"
    ).lower()
    filtered_demo = [
        row for row in demo_rows
        if q in (row["Reference"] + " " + row["Building"]).lower()
    ]
    if filtered_demo:
        st.dataframe(filtered_demo, hide_index=True, use_container_width=True)
    else:
        st.info("No matching demo records found.")

    st.subheader("Real applicant submissions")
    if not live_apps:
        st.info("No real applicant submissions have been received yet. Applicants can register and submit through the Applicant Portal.")
    else:
        st.dataframe(
            [
                {
                    "Reference": x["app_no"],
                    "Applicant": x["applicant_name"],
                    "Building": x["building_name"],
                    "Type": x["building_type"],
                    "Status": x["status"],
                    "Submitted": x["submitted_at"][:10]
                }
                for x in live_apps
            ],
            hide_index=True,
            use_container_width=True
        )

def p_review():
    banner("Application Review", "Risk drivers, workflow gates and officer actions for one case.")
    c = case_by_id(st.selectbox("Application", [x["id"] for x in CASES], key="rev_case"))
    st.subheader(f"{c['name']} · {c['zone']} zone")
    st.write("  →  ".join(("✅ " if i < c["stage"] else "⏳ " if i == c["stage"] else "⬜ ") + s for i, s in enumerate(STAGE_NAMES)))
    m = st.columns(3)
    m[0].metric("Time left", f"{c['days']} days"); m[1].metric("Attention score", f"{score(c)}/100"); m[2].metric("Delay estimate (illustrative)", f"{delay(c)}%")
    st.caption("The delay estimate is a demo number from seeded features, not a validated model. Show calibrated confidence before production use.")
    st.markdown("**Gated NOC issuance**")
    g1 = st.checkbox("Application scrutiny recorded", key="g1" + c["id"])
    g2 = c["missing"] == 0; st.write(("✅" if g2 else "⬜") + " All mandatory documents verified (automatic)")
    g3 = c["insp"] == "Completed"; st.write(("✅" if g3 else "⬜") + " Site inspection completed (automatic)")
    g4 = st.checkbox("Officer recommendation recorded", key="g4" + c["id"])
    done = c["id"] in S.issued
    if st.button("Issue digital NOC", disabled=not (g1 and g2 and g3 and g4) or done, key="issue" + c["id"]):
        S.issued.append(c["id"]); log("Officer · Station 04", "human", f"NOC issued · {c['id']} · all four gates passed")
        st.rerun()
    if done: st.success("NOC issued and logged. (Production: the server must re-check every gate.)")
    elif not (g1 and g2 and g3 and g4): st.warning("Issue NOC is locked until every gate is complete. Try FIRENOC-2420 to see it unlock.")
    r = st.text_input("Officer override reason", key="ovr" + c["id"])
    if st.button("Record officer override", key="ovrb" + c["id"]):
        if r.strip(): log("Officer · Station 04", "human", f"Override · {c['id']} · {r.strip()[:120]}"); st.success("Override recorded in the audit log.")
        else: st.error("Enter a reason first.")
    if st.button("Explain this case with AI", key="exp" + c["id"]):
        out = ai(f"{SYSTEM}\nDATA:{context()}\nExplain in simple words why {c['id']} needs attention and what the officer should check next. Reply in {S.get('lang', 'English')}.", f"Case explanation · {c['id']}")
        st.info(out or local_answer(c["id"]))


def p_docs():
    banner("Document Check", "Reads uploaded PDF or text files and matches them against the NOC checklist. The officer verifies.")
    up = st.file_uploader("Upload a PDF or text file", type=["pdf", "txt"], key="up")
    if not up:
        st.caption("Tip: a text file mentioning 'application form' and 'approved building plan' shows a mix of found and missing items.")
        return
    try:
        text = "\n".join((p.extract_text() or "") for p in PdfReader(up).pages) if up.name.lower().endswith(".pdf") else up.read().decode("utf-8", "ignore")
    except Exception as e:
        st.error(f"Could not read this file ({type(e).__name__}). Try another PDF or a text file."); return
    if not text.strip():
        st.warning("No readable text found. This may be a scanned image. OCR is planned for the full product."); return
    low = text.lower()
    found = [k for k, v in CHECKLIST.items() if any(w in low for w in v)]
    miss = [k for k in CHECKLIST if k not in found]
    a, b = st.columns(2)
    a.success("Found: " + (", ".join(found) or "none")); b.error("Missing: " + (", ".join(miss) or "none"))
    out = ai(f"{SYSTEM}\nChecklist found: {found}\nMissing: {miss}\nDocument text:\n{text[:3500]}\nGive a 2-line summary, any red flags (expired dates, mismatched names), and the next step. Reply in {S.get('lang', 'English')}.", "Document pre-check")
    st.info(out or "Demo mode: add a Gemini key for a written summary and red-flag check.")
    st.caption("Uploaded evidence is not verified until an authorised officer confirms it.")
    if st.button("Officer confirms review", key="confirm"): log("Officer · Station 04", "human", f"Document review confirmed · {up.name}"); st.success("Logged.")


def p_insp():
    banner("Inspection Planner", "Fair workload suggestions. A supervisor approves every assignment.")
    aegis_bar_chart({f"{i['name']} ({i['zone']})": i["active"] for i in INSP})
    c = case_by_id(st.selectbox("Case to assign", [x["id"] for x in CASES], key="insp_case"))
    cost = lambda i: i["active"] + (0 if i["zone"] == c["zone"] else 3) + (5 if i["active"] >= 8 else 0)
    best = min(INSP, key=cost)
    st.success(f"Recommended: {best['name']} ({best['zone']}). Lowest combined workload and travel cost for the {c['zone']} zone.")
    st.caption("Reason: balances workload and zone proximity. This is a recommendation only.")
    a, b = st.columns(2)
    if a.button("Approve suggestion", key="appr"): log("Supervisor", "human", f"Assignment approved · {c['id']} → {best['name']}"); st.success("Approved and logged.")
    if b.button("Modify (supervisor)", key="modf"): log("Supervisor", "human", f"Assignment modified · {c['id']}"); st.info("Modification logged.")


def p_analytics():
    banner("Bottleneck Analytics", "Where applications wait, and what process changes may help.")
    k = st.columns(4)
    k[0].metric("Longest queue", "Scrutiny"); k[1].metric("Backlog", 24); k[2].metric("Repeat bottleneck", "Inspection"); k[3].metric("Overdue follow-ups", 9)
    st.bar_chart(dict(STAGES))
    st.markdown("• Scrutiny queue rising → add a daily triage slot\n\n• Inspection capacity uneven → rebalance assignments\n\n• Repeated missing documents → improve the pre-submission checklist\n\n• Follow-up lag → enable reminder tracking")
    st.caption("Use analytics to improve the process, not to blame individuals. Synthetic sample data.")
    if st.button("Generate improvement plan with AI", key="plan"):
        out = ai(f"{SYSTEM}\nDATA:{context()}\nWrite a short 4-step improvement plan for the biggest bottlenecks. Reply in {S.get('lang', 'English')}.", "Improvement plan")
        st.info(out or local_answer("bottleneck"))


def p_renew():
    banner("Renewal Radar", "Every issued NOC is tracked until expiry, so no building runs uncovered unnoticed.")
    t = dt.date.today()
    st.dataframe([dict(Building=b, NOC=i, Expiry=str(t + dt.timedelta(days=d)), DaysToExpiry=d, Status=renew_status(d)) for b, i, d in RENEW], hide_index=True)
    if st.button("Simulate reminder batch", key="batch"): log("System", "system", "Renewal reminder batch simulated · nothing sent"); st.success("Simulation only. No messages sent.")
    b = st.selectbox("Draft a renewal reminder for", [x[0] for x in RENEW], key="ren_b")
    if st.button("Draft with AI", key="rendraft"):
        d = next(x[2] for x in RENEW if x[0] == b)
        out = ai(f"{SYSTEM}\nWrite a polite 60-word renewal reminder for {b}, whose Fire NOC expires in {d} days. Reply in {S.get('lang', 'English')}.", f"Renewal draft · {b}")
        st.text_area("Draft (officer reviews before sending)", out or f"Dear Owner, the Fire NOC for {b} expires in {d} days. Please apply for renewal. Fire Department.", height=160)


def p_assist():
    banner("AI Assistant", f"Ask anything. Signed in as {S.role}. Answers use the demo records and always need human review.")
    for m in S.chat:
        with st.chat_message(m["role"]): st.write(m["text"])
    qs = ["Which cases are urgent today?", "What documents are pending?", "Explain FIRENOC-2408", "Where is the bottleneck?"]
    cols = st.columns(len(qs)); quick = None
    for col, label in zip(cols, qs):
        if col.button(label, key="q" + label): quick = label
    typed = st.chat_input("Ask the assistant anything...")
    q = quick or typed
    if q:
        with st.chat_message("user"): st.write(q)
        hist = "\n".join(f"{m['role']}: {m['text']}" for m in S.chat[-6:])
        out = ai(f"{SYSTEM}\nDATA:{context()}\nRecent chat:\n{hist}\nUser ({S.role}) asks: {q}\nReply in {S.get('lang', 'English')}.", "Assistant answer") or local_answer(q)
        with st.chat_message("assistant"): st.write(out)
        S.chat += [dict(role="user", text=q), dict(role="assistant", text=out)]
    st.markdown("---\n**Communication draft**")
    a, b, c3 = st.columns(3)
    ch = a.selectbox("Channel", ["SMS", "WhatsApp", "Email"], key="ch"); cs = case_by_id(b.selectbox("Case", [x["id"] for x in CASES], key="dc"))
    if c3.button("Write draft", key="wd"):
        out = ai(f"{SYSTEM}\nWrite a {ch} reminder (under 70 words) to the owner of {cs['name']} ({cs['id']}) about {cs['missing']} missing documents and {cs['days']} days left. Reply in {S.get('lang', 'English')}.", f"Draft · {cs['id']}")
        st.text_area("Review before sending. Nothing is transmitted in this demo.", out or f"Reminder: Fire NOC application {cs['id']} has {cs['missing']} pending documents and {cs['days']} days left. Please submit them. Fire Department.", height=140)


def p_audit():
    banner("AI Audit & Accountability", "Every AI recommendation and human decision is recorded with a reason.")
    c = counts(); k = st.columns(3)
    k[0].metric("AI recommendations logged", c["ai_recommendations_logged"]); k[1].metric("Human overrides", c["human_overrides"]); k[2].metric("Unexplained actions", c["unexplained_actions"])
    st.dataframe(S.audit, hide_index=True)
    if S.role == "Admin":
        buf = io.StringIO(); w = csv.DictWriter(buf, fieldnames=["Time", "Actor", "Kind", "Event"]); w.writeheader(); w.writerows(S.audit)
        st.download_button("Download audit log (Admin)", buf.getvalue(), "aegis_audit.csv", "text/csv")
    else:
        st.caption("Switch to Admin in the sidebar to export the audit log.")
    st.markdown("**Responsible AI rules in this app:** AI only recommends. Humans decide. Reasons are always shown. NOC issue is gated. Scores are triage aids, not legal findings.")


# ------------------------------------------------------------------ registration portal and role dashboards
def p_applicant(user):
    banner("Applicant Portal", "Apply for a Fire NOC and follow the progress of your applications.")
    tab_apply, tab_track = st.tabs(["➕ New application", "📍 Track applications"])
    with tab_apply:
        with st.form("new_noc_application", clear_on_submit=True):
            st.subheader("Building and applicant details")
            a, b = st.columns(2)
            building = a.text_input("Building / organisation name *")
            btype = b.selectbox("Building type *", ["Residential", "Commercial", "Hospital", "School / College", "Hotel", "Cinema", "Industrial", "Warehouse", "Other"])
            address = st.text_area("Full building address *")
            c, d = st.columns(2)
            phone = c.text_input("Contact phone number *")
            area = d.number_input("Built-up area (sq. ft.)", min_value=0, step=100)
            floors = st.number_input("Number of floors", min_value=1, max_value=200, step=1)
            description = st.text_area("Additional details")
            upload = st.file_uploader("Supporting document (PDF/JPG/PNG, optional for demo)", type=["pdf", "jpg", "jpeg", "png"])
            agree = st.checkbox("I confirm that the information provided is accurate.")
            submitted = st.form_submit_button("Submit Fire NOC application", type="primary")
        if submitted:
            if not building.strip() or not address.strip() or not phone.strip():
                st.error("Please complete all required fields marked with *.")
            elif not agree:
                st.error("Please confirm the information before submitting.")
            else:
                app_no = save_application(user, building.strip(), btype, address.strip(), phone.strip(), int(area), int(floors), description.strip(), upload)
                st.success(f"Application submitted successfully. Your reference number is **{app_no}**.")
                st.info("Save this reference number to track your application.")
    with tab_track:
        apps = list_applications(user["id"])
        if not apps:
            st.info("You have not submitted an application yet.")
        for app in apps:
            with st.expander(f"{app['app_no']} · {app['building_name']} · {app['status']}", expanded=True):
                c1, c2, c3 = st.columns(3)
                c1.metric("Status", app["status"]); c2.metric("Building type", app["building_type"]); c3.metric("Submitted", app["submitted_at"][:10])
                st.write("**Address:**", app["address"])
                st.write("**Officer update:**", app["officer_note"] or "No update yet.")
                if app["document_name"]: st.caption("Uploaded file: " + app["document_name"])


def p_staff_applications():
    banner("NOC Application Desk", "View the six demonstration cases and review real applicant submissions.")

    st.subheader("Preloaded demo applications")
    st.caption("These six sample cases are available for the project demonstration. Open Application Review to inspect their risk factors and workflow gates.")
    demo_rows = demo_application_rows()
    st.dataframe(demo_rows, hide_index=True, use_container_width=True)

    demo_choice = st.selectbox(
        "Choose a demo case to inspect",
        [c["id"] for c in CASES],
        format_func=lambda cid: f"{cid} · {case_by_id(cid)['name']}",
        key="desk_demo_case"
    )
    selected_demo = case_by_id(demo_choice)
    a, b, ccol = st.columns(3)
    a.metric("Attention score", f"{score(selected_demo)}/100")
    b.metric("Days to deadline", selected_demo["days"])
    ccol.metric("Missing documents", selected_demo["missing"])
    st.write(f"**Inspection:** {selected_demo['insp']}  ·  **Zone:** {selected_demo['zone']}  ·  **Priority:** {band(selected_demo)}")
    st.info("For the full demo workflow, use **Application Review** in the sidebar. Demo records are read-only examples and are kept separate from real applicant submissions.")

    st.divider()
    st.subheader("Real applicant submissions")
    apps = list_applications()
    if not apps:
        st.info("No real applicant submissions have arrived yet. When an applicant registers and submits the form, the application will appear here for an officer to update.")
        return

    st.dataframe([{"Reference":x["app_no"], "Applicant":x["applicant_name"], "Building":x["building_name"], "Type":x["building_type"], "Status":x["status"], "Submitted":x["submitted_at"][:10]} for x in apps], hide_index=True, use_container_width=True)
    choices = {f"{x['app_no']} · {x['building_name']}": x for x in apps}
    selected = choices[st.selectbox("Select a real application to review", list(choices), key="desk_live_choice")]
    st.subheader(selected["app_no"] + " · " + selected["building_name"])
    left, right = st.columns(2)
    left.write("**Applicant:** " + selected["applicant_name"])
    left.write("**Email:** " + selected["email"])
    left.write("**Phone:** " + selected["phone"])
    left.write("**Building type:** " + selected["building_type"])
    right.write("**Address:** " + selected["address"])
    right.write("**Area:** " + str(selected["area_sqft"] or "Not supplied") + " sq. ft.")
    right.write("**Floors:** " + str(selected["floors"] or "Not supplied"))
    right.write("**Description:** " + (selected["description"] or "—"))
    if selected["document_path"] and Path(selected["document_path"]).exists():
        st.download_button("Download applicant document", Path(selected["document_path"]).read_bytes(), file_name=selected["document_name"])
    statuses = ["Submitted", "Under Scrutiny", "Documents Required", "Inspection Scheduled", "Inspection Completed", "Recommended for Approval", "Approved", "Rejected"]
    with st.form("review_" + str(selected["id"])):
        status = st.selectbox("Update application status", statuses, index=statuses.index(selected["status"]) if selected["status"] in statuses else 0)
        note = st.text_area("Officer remarks / action required", value=selected["officer_note"])
        save = st.form_submit_button("Save review update", type="primary")
    if save:
        update_application(selected["id"], status, note)
        log(st.session_state.current_user["name"], "human", f"Application {selected['app_no']} status updated to {status}")
        st.success("Application updated.")
        st.rerun()

def p_admin_users():
    banner("User Management", "Manage staff access. Public registration is restricted to Applicant accounts.")
    with db() as con:
        users = [dict(r) for r in con.execute("SELECT id,name,email,role,created_at FROM users ORDER BY created_at DESC").fetchall()]
    st.dataframe(users, hide_index=True, use_container_width=True)
    st.subheader("Create an Officer account")
    with st.form("create_officer"):
        name = st.text_input("Officer name")
        email = st.text_input("Officer email")
        password = st.text_input("Temporary password (minimum 8 characters)", type="password")
        create = st.form_submit_button("Create Officer")
    if create:
        if not name.strip() or "@" not in email or len(password) < 8:
            st.error("Enter a name, valid email, and password of at least 8 characters.")
        else:
            try:
                with db() as con:
                    con.execute("INSERT INTO users(name,email,password_hash,role,created_at) VALUES(?,?,?,?,?)",
                                (name.strip(), email.strip().lower(), hash_password(password), "Officer", dt.datetime.now().isoformat(timespec="seconds")))
                st.success("Officer account created successfully.")
                st.rerun()
            except sqlite3.IntegrityError:
                st.error("That email is already registered.")


def login_screen():
    st.markdown('<div class="banner"><h1>🛡️ Aegis Sentinel</h1><p>Fire NOC application and intelligent review portal</p></div>', unsafe_allow_html=True)
    login_tab, register_tab = st.tabs(["Login", "Applicant Registration"])
    with login_tab:
        with st.form("login_form"):
            email = st.text_input("Email address")
            password = st.text_input("Password", type="password")
            go = st.form_submit_button("Login", type="primary", use_container_width=True)
        if go:
            user = authenticate(email, password)
            if user:
                S.current_user = user
                st.rerun()
            else:
                st.error("Invalid email or password.")
    with register_tab:
        st.caption("Self-registration creates Applicant accounts only. Officer and Admin access is managed internally.")
        with st.form("register_form"):
            name = st.text_input("Full name", key="reg_name")
            email = st.text_input("Email address", key="reg_email")
            password = st.text_input("Create password", type="password", key="reg_pw")
            confirm = st.text_input("Confirm password", type="password", key="reg_confirm")
            agree = st.checkbox("I agree that this account is for submitting and tracking Fire NOC applications.")
            reg = st.form_submit_button("Create Applicant Account", type="primary", use_container_width=True)
        if reg:
            if not name.strip() or "@" not in email or len(password) < 8:
                st.error("Enter your name, a valid email, and a password with at least 8 characters.")
            elif password != confirm:
                st.error("Passwords do not match.")
            elif not agree:
                st.error("Please confirm to continue.")
            else:
                ok, message = register_user(name, email, password)
                (st.success if ok else st.error)(message)


# ------------------------------------------------------------------ authenticated role-based router
if not S.get("current_user"):
    login_screen()
else:
    user = S.current_user
    S.role = user["role"]
    with st.sidebar:
        st.markdown("## 🛡️ Aegis Sentinel")
        st.write("Signed in as")
        st.markdown(f"**{user['name']}**")
        st.caption(f"{user['role']} · {user['email']}")
        st.divider()
        if user["role"] == "Applicant":
            nav_items = ["Applicant Home"]
        elif user["role"] == "Officer":
            nav_items = ["NOC Application Desk", "🔥 Fuse Board", "📋 Application Review", "📄 Document Check", "🧭 Inspection Planner", "🤖 AI Assistant", "🧾 AI Audit & Accountability"]
        else:
            nav_items = ["Admin Overview", "User Management", "NOC Application Desk", "🔥 Fuse Board", "📋 Application Review", "📄 Document Check", "🧭 Inspection Planner", "📊 Bottleneck Analytics", "⏳ Renewal Radar", "🤖 AI Assistant", "🧾 AI Audit & Accountability"]
        nav = st.radio("Navigation", nav_items)
        if user["role"] != "Applicant":
            S.lang = st.selectbox("Reply language", ["English", "Tamil", "Hindi"], key="lang_pick")
            kk, src = key_info()
            if kk:
                st.caption(f"AI: ON · key stored in {src}")
            else:
                st.caption("AI: Demo mode · configure GEMINI_API_KEY privately to enable Gemini")
        st.divider()
        if st.button("Logout", use_container_width=True):
            S.pop("current_user", None)
            st.rerun()
        st.caption("Prototype for demonstration. Final NOC decisions require authorised human review.")

    if user["role"] == "Applicant":
        p_applicant(user)
    elif nav == "NOC Application Desk":
        p_staff_applications()
    elif nav == "User Management":
        if user["role"] == "Admin": p_admin_users()
        else: st.error("Admin access required.")
    elif nav == "Admin Overview":
        banner("Admin Overview", "System-wide view of seeded demo cases, live submissions and registered accounts.")
        live_apps = list_applications()
        demo_rows = demo_application_rows()
        with db() as con:
            account_count = con.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        live_pending = sum(x["status"] not in ("Approved", "Rejected") for x in live_apps)
        live_approved = sum(x["status"] == "Approved" for x in live_apps)
        live_rejected = sum(x["status"] == "Rejected" for x in live_apps)

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total applications", len(demo_rows) + len(live_apps))
        c2.metric("Pending review", len(demo_rows) + live_pending)
        c3.metric("Registered accounts", account_count)
        c4.metric("Real submissions", len(live_apps))

        st.subheader("Six preloaded demo applications")
        st.caption("These synthetic records are shared across the Fuse Board, Application Review, Inspection Planner and analytics pages.")
        st.dataframe(demo_rows, hide_index=True, use_container_width=True)

        st.subheader("Real applicant submissions")
        r1, r2, r3 = st.columns(3)
        r1.metric("Pending", live_pending)
        r2.metric("Approved", live_approved)
        r3.metric("Rejected", live_rejected)
        if live_apps:
            st.dataframe([{"Reference":x["app_no"], "Applicant":x["applicant_name"], "Building":x["building_name"], "Status":x["status"]} for x in live_apps], hide_index=True, use_container_width=True)
        else:
            st.info("No real applicant submissions yet. This does not affect the six preloaded demo applications above.")
        st.info("Use User Management to create officer accounts and NOC Application Desk to review real submissions.")
    else:
        page_map = {"🔥 Fuse Board": p_board, "📋 Application Review": p_review, "📄 Document Check": p_docs,
                    "🧭 Inspection Planner": p_insp, "📊 Bottleneck Analytics": p_analytics,
                    "⏳ Renewal Radar": p_renew, "🤖 AI Assistant": p_assist,
                    "🧾 AI Audit & Accountability": p_audit}
        page_map[nav]()
