import streamlit as st
import json
import hashlib
from pathlib import Path
from datetime import datetime
from html import escape

APP_DIR = Path(__file__).parent
DATA_FILE = APP_DIR / "portfolio_data.json"
UPLOAD_DIR = APP_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

st.set_page_config(page_title="Muhammad Umar Naeem | Portfolio", page_icon="✦", layout="wide")

DEFAULT = {
    "name": "Muhammad Umar Naeem",
    "role": "Computer Science Student & Aspiring Software Developer",
    "tagline": "I build thoughtful digital solutions with Python, AI and modern web technologies.",
    "about": "I am a BS Computer Science student with a strong interest in software development, artificial intelligence and modern web technologies. I enjoy transforming ideas into practical projects, solving real problems and continuously improving my technical skills.",
    "email": "umarnaeempl0@gmail.com",
    "github": "https://github.com/umar-naeem",
    "linkedin": "https://www.linkedin.com/",
    "skills": ["Python", "C++", "Java", "SQL", "HTML", "CSS", "JavaScript", "AI Fundamentals"],
    "projects": [
        {"name": "StonicAI Voice Assistant", "description": "A voice-based assistant concept focused on Urdu interaction and useful everyday commands.", "tech": "Java, Voice Interface"},
        {"name": "Petrol Pump Management System", "description": "A management application concept for handling sales and operational records.", "tech": "Java, MySQL"},
        {"name": "Web Development Projects", "description": "Responsive websites and front-end experiments built while learning modern web development.", "tech": "HTML, CSS, JavaScript"}
    ],
    "education": "BS Computer Science — The Islamia University of Bahawalpur (IUB)\n3rd Semester"
}

def load_data():
    if DATA_FILE.exists():
        try:
            saved = json.loads(DATA_FILE.read_text(encoding="utf-8"))
            return {**DEFAULT, **saved}
        except Exception:
            pass
    return DEFAULT.copy()

def save_data(data):
    DATA_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

def password_ok(password):
    expected = st.secrets.get("ADMIN_PASSWORD", "umarnaeem")
    return hashlib.sha256(password.encode()).hexdigest() == hashlib.sha256(expected.encode()).hexdigest()

data = load_data()

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&family=Syne:wght@600;700;800&display=swap');
:root { --ink:#060706; --panel:#11110d; --line:#403722; --gold:#f2c867; --accent:#ffb938; --cyan:#72f1cf; --text:#fffaf0; --muted:#cbc5b5; }
.stApp { background:linear-gradient(145deg,#080806 0%,#11100a 52%,#050606 100%); color:var(--text); overflow-x:hidden; }
.stApp:before { content:""; position:fixed; inset:-70px 0 0 0; z-index:-1; pointer-events:none; background-image:linear-gradient(rgba(242,200,103,.055) 1px,transparent 1px),linear-gradient(90deg,rgba(242,200,103,.055) 1px,transparent 1px); background-size:48px 48px; transform:perspective(700px) rotateX(52deg) scale(1.25); transform-origin:center bottom; animation:gridDrift 12s linear infinite; mask-image:linear-gradient(to bottom,transparent 5%,#000 38%,#000 100%); }
.stApp:after { content:""; position:fixed; inset:0; z-index:-1; pointer-events:none; background:radial-gradient(circle at 14% 18%,rgba(255,185,56,.09),transparent 18%),radial-gradient(circle at 82% 72%,rgba(114,241,207,.055),transparent 20%),linear-gradient(transparent 50%,rgba(0,0,0,.12) 50%); background-size:auto,auto,100% 4px; animation:ambientPulse 6s ease-in-out infinite alternate; }
@keyframes gridDrift { from { background-position:0 0,0 0; } to { background-position:48px 48px,48px 48px; } }
@keyframes ambientPulse { from { opacity:.6; } to { opacity:1; } }
@keyframes floatCard { 0%,100% { transform:translateY(0); } 50% { transform:translateY(-7px); } }
@keyframes glowSweep { 0% { transform:translateX(-130%) skewX(-20deg); } 100% { transform:translateX(430%) skewX(-20deg); } }
@keyframes borderFlash { 0%,100% { border-color:#403722; box-shadow:0 0 0 rgba(242,200,103,0); } 50% { border-color:rgba(242,200,103,.72); box-shadow:0 0 24px rgba(242,200,103,.12); } }
html, body, [class*="css"] { font-family:'Manrope',sans-serif; }
.block-container { max-width:1180px; padding-top:1.6rem; padding-bottom:4rem; }
h1,h2,h3 { font-family:'Syne',sans-serif !important; color:var(--text); letter-spacing:-.025em; }
h2 { font-size:2rem !important; }
h3 { font-size:1.18rem !important; }
[data-testid="stSidebar"] { background:linear-gradient(180deg,#0b0b08,#080806); border-right:1px solid #403722; box-shadow:12px 0 35px rgba(0,0,0,.28); }
[data-testid="stSidebar"] [role="radiogroup"] label { border:1px solid transparent; border-radius:12px; padding:.55rem .7rem; margin:.15rem 0; }
[data-testid="stSidebar"] [role="radiogroup"] label[data-selected="true"] { background:#1b1810; border-color:#54472b; }
.hero { position:relative; overflow:hidden; padding:2.7rem; min-height:390px; border:1px solid #665734; border-radius:24px; background:linear-gradient(135deg,rgba(25,22,14,.98),rgba(12,12,9,.96)); box-shadow:0 24px 80px rgba(0,0,0,.48); animation:borderFlash 5s ease-in-out infinite; }
.hero:before { content:""; position:absolute; z-index:2; top:-40%; bottom:-40%; width:18%; background:linear-gradient(90deg,transparent,rgba(255,222,139,.09),transparent); animation:glowSweep 7s ease-in-out infinite; pointer-events:none; }
.hero:after { content:""; position:absolute; width:260px; height:260px; right:-90px; bottom:-130px; border-radius:50%; border:46px solid rgba(231,198,110,.075); box-shadow:0 0 90px rgba(231,198,110,.10); }
.eyebrow { color:var(--gold); letter-spacing:.22em; font-size:.72rem; font-weight:800; text-transform:uppercase; }
.hero-title { position:relative; z-index:1; font-family:'Syne',sans-serif; font-size:clamp(2.25rem,5vw,4.25rem); line-height:1.03; font-weight:800; margin:.65rem 0 1rem; }
.hero-title span { color:var(--gold); text-shadow:0 0 24px rgba(242,200,103,.26); }
.subtle { color:var(--muted); font-size:1rem; line-height:1.72; }
.panel { height:100%; padding:1.5rem; border-radius:20px; border:1px solid var(--line); background:linear-gradient(145deg,rgba(24,21,13,.96),rgba(13,13,10,.96)); box-shadow:0 14px 45px rgba(0,0,0,.22); transition:.28s cubic-bezier(.2,.8,.2,1); clip-path:polygon(0 0,calc(100% - 18px) 0,100% 18px,100% 100%,18px 100%,0 calc(100% - 18px)); }
.panel:hover { transform:translateY(-7px) scale(1.012); border-color:#ad9051; box-shadow:0 18px 55px rgba(0,0,0,.38),0 0 28px rgba(242,200,103,.09); }
.panel h3 { margin:0 0 .7rem; font-size:1.15rem; }
.pill { display:inline-block; border:1px solid #645735; color:#edda9f; background:#1b1810; border-radius:999px; padding:.48rem .82rem; margin:.25rem .25rem .25rem 0; font-size:.82rem; }
.section-label { color:var(--gold); font-size:.72rem; letter-spacing:.24em; font-weight:800; margin-bottom:.2rem; }
a { color:#edcf82 !important; text-decoration:none; }
div.stButton > button { border-radius:12px; border:1px solid #75643c; background:linear-gradient(135deg,#302718,#1d1a10); color:#fff7df; font-weight:800; letter-spacing:.02em; transition:.2s ease; box-shadow:inset 0 1px rgba(255,255,255,.06); }
div.stButton > button:hover { background:linear-gradient(135deg,#4a3a1d,#302716); border-color:#f2c867; color:white; transform:translateY(-2px); box-shadow:0 10px 25px rgba(242,200,103,.12); }
div.stForm { border:1px solid #403822; border-radius:18px; background:#10100b; padding:1.2rem; }
div[data-testid="stExpander"] { border:1px solid #403822; border-radius:14px; background:#10100b; }
.photo-frame { overflow:hidden; border:1px solid #5a4d30; border-radius:28px; background:#0d0d09; box-shadow:0 20px 60px rgba(0,0,0,.42); }
@media (max-width: 760px) {
  .block-container { padding:1rem .75rem 3rem; }
  .hero { padding:1.6rem; min-height:auto; border-radius:18px; }
  .hero-title { font-size:2.15rem; line-height:1.06; }
  h2 { font-size:1.55rem !important; }
  h3 { font-size:1.05rem !important; }
  .subtle { font-size:.92rem; line-height:1.65; }
  .panel { padding:1.15rem; border-radius:16px; }
  [data-testid="stSidebar"] { max-width:78vw; }
}
footer {visibility:hidden;}
</style>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("## ✦ UMAR / PORTFOLIO")
    page = st.radio("Navigate", ["Home", "About", "Projects", "Skills", "Contact", "Admin Dashboard"], label_visibility="collapsed")
    st.markdown("---")
    st.caption("Designed with Python + Streamlit")

def section(label, title):
    st.markdown(f'<p class="section-label">{label}</p><h2>{title}</h2>', unsafe_allow_html=True)

if page == "Home":
    c1, c2 = st.columns([1.6, 1], vertical_alignment="center")
    with c1:
        st.markdown(f"""
        <div class="hero">
          <div class="eyebrow">PORTFOLIO • SOFTWARE & AI</div>
          <div class="hero-title">Hello, I'm<br><span>{escape(data['name'])}</span></div>
          <h3>{escape(data['role'])}</h3>
          <p class="subtle">{escape(data['tagline'])}</p>
        </div>""", unsafe_allow_html=True)
        st.write("")
        st.markdown("**Explore my work, skills and learning journey.**")
    with c2:
        candidates = list(UPLOAD_DIR.glob("profile.*"))
        if candidates:
            st.markdown('<div class="photo-frame">', unsafe_allow_html=True)
            st.image(str(candidates[0]), use_container_width=True)
            st.markdown('</div>', unsafe_allow_html=True)
        else:
            st.markdown('<div class="hero" style="min-height:390px;text-align:center;display:flex;flex-direction:column;justify-content:center"><div style="font-size:6rem;color:#d4ad58">UN</div><h3>MUHAMMAD UMAR NAEEM</h3><p class="subtle">Add your photo from the Admin Dashboard.</p></div>', unsafe_allow_html=True)
    st.write("")
    section("A QUICK INTRODUCTION", "Turning ideas into digital experiences")
    st.markdown(f'<div class="panel"><p class="subtle">{escape(data["about"])}</p></div>', unsafe_allow_html=True)
    st.write("")
    cols = st.columns(3)
    for col, title, desc in zip(cols, ["AI & Python", "Software Development", "Web Experiences"],
                                ["Exploring intelligent applications and automation.", "Learning to build practical, reliable software.", "Creating clean, responsive and accessible interfaces."]):
        with col:
            st.markdown(f'<div class="panel"><h3>{title}</h3><p class="subtle">{desc}</p></div>', unsafe_allow_html=True)

elif page == "About":
    section("WHO I AM", "About Me")
    st.markdown(f'<div class="panel"><p class="subtle">{escape(data["about"])}</p></div>', unsafe_allow_html=True)
    st.write("")
    section("EDUCATION", "Academic Background")
    education = escape(data["education"]).replace(chr(10), "<br>")
    st.markdown(f'<div class="panel"><p class="subtle">{education}</p></div>', unsafe_allow_html=True)

elif page == "Projects":
    section("SELECTED WORK", "Projects")
    for i in range(0, len(data["projects"]), 2):
        cols = st.columns(2)
        for col, project in zip(cols, data["projects"][i:i+2]):
            with col:
                st.markdown(f'<div class="panel"><p class="eyebrow">PROJECT</p><h3>{escape(project["name"])}</h3><p class="subtle">{escape(project["description"])}</p><span class="pill">{escape(project["tech"])}</span></div>', unsafe_allow_html=True)
                st.write("")

elif page == "Skills":
    section("TOOLKIT", "Skills & Technologies")
    st.markdown("".join(f'<span class="pill">{escape(skill)}</span>' for skill in data["skills"]), unsafe_allow_html=True)
    st.write("")
    st.markdown('<div class="panel"><h3>Always learning</h3><p class="subtle">My skill set grows through coursework, practice, personal projects and experimentation.</p></div>', unsafe_allow_html=True)

elif page == "Contact":
    section("LET'S CONNECT", "Contact")
    st.markdown('<div class="panel"><h3>Have a project or idea?</h3><p class="subtle">Feel free to connect with me about software, AI or web development.</p></div>', unsafe_allow_html=True)
    st.write(f"**Email:** {data['email']}")
    st.write(f"**GitHub:** {data['github']}")
    st.write(f"**LinkedIn:** {data['linkedin']}")

elif page == "Admin Dashboard":
    section("PRIVATE AREA", "Admin Dashboard")
    if "admin_logged_in" not in st.session_state:
        st.session_state.admin_logged_in = False
    if not st.session_state.admin_logged_in:
        st.info("Sign in to update your portfolio.")
        with st.form("login"):
            password = st.text_input("Admin password", type="password")
            submitted = st.form_submit_button("Login")
        if submitted:
            if password_ok(password):
                st.session_state.admin_logged_in = True
                st.rerun()
            else:
                st.error("Incorrect password.")
    else:
        st.success("You are signed in.")
        if st.button("Log out"):
            st.session_state.admin_logged_in = False
            st.rerun()
        tab1, tab2, tab3 = st.tabs(["Profile", "Skills & Education", "Projects"])
        with tab1:
            with st.form("profile_form"):
                name = st.text_input("Full name", data["name"])
                role = st.text_input("Professional title", data["role"])
                tagline = st.text_area("Tagline", data["tagline"])
                about = st.text_area("About you", data["about"], height=140)
                email = st.text_input("Public email", data["email"])
                github = st.text_input("GitHub URL", data["github"])
                linkedin = st.text_input("LinkedIn URL", data["linkedin"])
                if st.form_submit_button("Save profile"):
                    data.update(name=name, role=role, tagline=tagline, about=about, email=email, github=github, linkedin=linkedin)
                    save_data(data)
                    st.success("Profile updated.")
                    st.rerun()
            st.markdown("#### Profile picture")
            uploaded = st.file_uploader("Upload a JPG, JPEG or PNG photo", type=["jpg", "jpeg", "png"])
            if uploaded and st.button("Save uploaded photo"):
                for old in UPLOAD_DIR.glob("profile.*"):
                    old.unlink()
                ext = Path(uploaded.name).suffix.lower()
                (UPLOAD_DIR / f"profile{ext}").write_bytes(uploaded.getvalue())
                st.success("Profile photo saved.")
                st.rerun()
        with tab2:
            with st.form("skills_form"):
                skills_text = st.text_area("Skills (one per line)", "\n".join(data["skills"]), height=180)
                education = st.text_area("Education", data["education"], height=100)
                if st.form_submit_button("Save skills & education"):
                    data["skills"] = [x.strip() for x in skills_text.splitlines() if x.strip()]
                    data["education"] = education
                    save_data(data)
                    st.success("Updated.")
                    st.rerun()
        with tab3:
            st.markdown("#### Current projects")
            for idx, project in enumerate(data["projects"]):
                with st.expander(project["name"]):
                    with st.form(f"edit_project_{idx}"):
                        p_name_edit = st.text_input("Project name", project["name"], key=f"name_{idx}")
                        p_desc_edit = st.text_area("Description", project["description"], key=f"desc_{idx}")
                        p_tech_edit = st.text_input("Technologies", project["tech"], key=f"tech_{idx}")
                        edit_submitted = st.form_submit_button("Save changes")
                    if edit_submitted:
                        data["projects"][idx] = {
                            "name": p_name_edit.strip(),
                            "description": p_desc_edit.strip(),
                            "tech": p_tech_edit.strip()
                        }
                        save_data(data)
                        st.success("Project updated.")
                        st.rerun()
                    if st.button("Delete this project", key=f"del_{idx}", type="secondary"):
                        data["projects"].pop(idx)
                        save_data(data)
                        st.rerun()
            with st.form("new_project"):
                st.markdown("#### Add a project")
                p_name = st.text_input("Project name")
                p_desc = st.text_area("Description")
                p_tech = st.text_input("Technologies")
                if st.form_submit_button("Add project"):
                    if p_name.strip():
                        data["projects"].append({"name": p_name.strip(), "description": p_desc.strip(), "tech": p_tech.strip()})
                        save_data(data)
                        st.success("Project added.")
                        st.rerun()

st.markdown("---")
st.caption(f"© {datetime.now().year} {data['name']} · Built with Python and Streamlit")
