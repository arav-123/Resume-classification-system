import io
import os
import re
import json
import math
import sqlite3
import hashlib
from contextlib import closing
from datetime import datetime
from html import escape as h
from xml.sax.saxutils import escape as xml_escape

import pandas as pd
from pypdf import PdfReader
import pytesseract
from pdf2image import convert_from_bytes


# =====================================================================
# SETTINGS (Windows paths for OCR of scanned PDFs)
# =====================================================================
pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

POPPLER_PATH = (
    r"C:\Users\Mouni\Downloads\Release-26.09.0-0"
    r"\poppler-26.09.0\Library\bin"
)


# =====================================================================
# SKILLS WITH ALIASES   {skill name: [other ways people write it]}
# The skill name itself is always matched too (except the ones in
# NO_SELF_MATCH, which are too ambiguous on their own).
# =====================================================================
SKILL_ALIASES = {
    # Languages
    "python": ["python3", "python 3"],
    "java": [],
    "c": ["c programming", "c language", "c/c++"],
    "c++": ["cpp"],
    "c#": ["csharp", "c sharp"],
    "javascript": ["js", "ecmascript", "es6"],
    "typescript": [],
    "php": [],
    "kotlin": [],
    "swift": [],
    "dart": [],
    "r": ["r programming", "rstudio"],
    # Web
    "html": ["html5"],
    "css": ["css3"],
    "react": ["reactjs", "react.js", "react js"],
    "angular": ["angularjs"],
    "vue": ["vue.js", "vuejs"],
    "node.js": ["nodejs", "node js"],
    "express": ["express.js", "expressjs"],
    "bootstrap": [],
    "tailwind css": ["tailwind", "tailwindcss"],
    "flask": [],
    "django": [],
    "spring boot": ["springboot"],
    "laravel": [],
    "api": ["apis", "rest api", "rest apis", "restful api",
            "restful apis", "web services"],
    "graphql": [],
    # Mobile
    "flutter": [],
    "android": ["android studio"],
    # Databases
    "sql": ["structured query language"],
    "mysql": ["my sql"],
    "postgresql": ["postgres", "psql"],
    "mongodb": ["mongo db", "mongo"],
    "firebase": ["firestore"],
    "sqlite": [],
    "redis": [],
    # AI / data
    "machine learning": ["ml"],
    "deep learning": ["neural network", "neural networks"],
    "artificial intelligence": ["ai"],
    "nlp": ["natural language processing"],
    "computer vision": [],
    "opencv": ["open cv"],
    "data analysis": ["data analytics", "exploratory data analysis", "eda"],
    "data science": [],
    "pandas": [],
    "numpy": [],
    "scikit-learn": ["sklearn", "scikit learn", "scikitlearn"],
    "tensorflow": [],
    "keras": [],
    "pytorch": ["torch"],
    "matplotlib": [],
    "seaborn": [],
    "spark": ["apache spark", "pyspark"],
    "hadoop": [],
    "etl": [],
    "excel": ["ms excel", "microsoft excel", "advanced excel"],
    "power bi": ["powerbi"],
    "tableau": [],
    # DevOps / cloud
    "git": [],
    "github": [],
    "docker": [],
    "kubernetes": ["k8s"],
    "jenkins": [],
    "ci/cd": ["cicd"],
    "aws": ["amazon web services"],
    "azure": ["microsoft azure"],
    "gcp": ["google cloud", "google cloud platform"],
    "linux": ["unix"],
    # Security / networking
    "networking": ["computer networks", "computer networking", "tcp/ip"],
    "cybersecurity": ["cyber security", "information security", "infosec"],
    "penetration testing": ["pentesting", "pen testing", "ethical hacking"],
    "wireshark": [],
    # Testing
    "testing": ["software testing", "manual testing", "unit testing",
                "test automation", "quality assurance"],
    "selenium": [],
    "junit": [],
    "postman": [],
    # CS fundamentals
    "data structures": ["dsa", "data structures and algorithms"],
    "algorithms": [],
    "oop": ["object oriented programming", "object-oriented programming",
            "object oriented"],
    # Process and soft skills
    "agile": ["scrum"],
    "jira": [],
    "project management": [],
    "communication": ["communication skills"],
    "leadership": [],
    "teamwork": ["team work", "team player", "collaboration"],
    "problem solving": ["problem-solving", "problem solver"],
    # Design
    "figma": [],
    "photoshop": ["adobe photoshop"],
    "canva": [],
    "ui/ux": ["ux design", "ui design"],
    "autocad": [],
    "revit": [],
    # Business
    "accounting": [],
    "financial analysis": ["financial modelling", "financial modeling"],
    "marketing": ["digital marketing"],
    "seo": [],
    "sales": [],
    "recruitment": ["talent acquisition"],
}

NO_SELF_MATCH = {"c", "r"}

skills_list = sorted(SKILL_ALIASES.keys())


# =====================================================================
# JOB ROLES AND THEIR REQUIRED SKILLS
# =====================================================================
job_roles = {
    "Python Developer": ["python", "sql", "git", "flask", "api"],
    "Backend Developer": ["python", "sql", "api", "git", "docker"],
    "Full Stack Developer": ["html", "css", "javascript", "react",
                             "node.js", "mongodb"],
    "Web Developer": ["html", "css", "javascript", "react", "api"],
    "Java Developer": ["java", "spring boot", "sql", "oop", "git"],
    "Flutter Developer": ["flutter", "dart", "firebase", "api", "git"],
    "Android Developer": ["android", "kotlin", "java", "firebase", "git"],
    "Data Analyst": ["python", "sql", "excel", "power bi",
                     "data analysis"],
    "Data Scientist": ["python", "data science", "pandas", "numpy",
                       "machine learning"],
    "Data Engineer": ["python", "sql", "spark", "etl", "aws"],
    "Machine Learning Engineer": ["python", "machine learning", "pandas",
                                  "numpy", "scikit-learn"],
    "AI Engineer": ["python", "artificial intelligence",
                    "machine learning", "deep learning", "tensorflow"],
    "Computer Vision Engineer": ["python", "opencv", "deep learning",
                                 "numpy", "computer vision"],
    "DevOps Engineer": ["linux", "docker", "kubernetes", "git", "ci/cd",
                        "aws"],
    "UI/UX Designer": ["figma", "photoshop", "ui/ux", "canva",
                       "communication"],
    "Software Tester": ["testing", "python", "sql", "problem solving",
                        "git"],
    "Cybersecurity Analyst": ["cybersecurity", "networking", "linux",
                              "python", "problem solving"],
}


# =====================================================================
# PDF TEXT EXTRACTION
# =====================================================================
def extract_pdf_text(pdf_bytes):
    extracted_text = ""

    try:
        reader = PdfReader(io.BytesIO(pdf_bytes))
        for page in reader.pages:
            extracted_text += (page.extract_text() or "") + "\n"
    except Exception:
        extracted_text = ""

    # OCR fallback for scanned PDFs
    if not extracted_text.strip():
        try:
            images = convert_from_bytes(pdf_bytes, poppler_path=POPPLER_PATH)
            for image in images:
                extracted_text += pytesseract.image_to_string(image) + "\n"
        except Exception as e:
            print(f"OCR error: {e}")

    return extracted_text


# =====================================================================
# TEXT PREPROCESSING AND SKILL DETECTION
# =====================================================================
def preprocess_text(text):
    text = text.lower()
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"[^a-z0-9+#.\- ]", " ", text)
    return text.strip()


def _build_skill_patterns():
    patterns = {}
    for skill, aliases in SKILL_ALIASES.items():
        names = list(aliases)
        if skill not in NO_SELF_MATCH:
            names.append(skill)

        # alias text goes through the same cleaning as the resume text,
        # so "ci/cd" becomes "ci cd" and "c/c++" becomes "c c++"
        cleaned = {preprocess_text(n) for n in names if n.strip()}
        cleaned = sorted(cleaned, key=len, reverse=True)

        body = "|".join(re.escape(n) for n in cleaned)
        patterns[skill] = re.compile(r"(?<!\w)(?:" + body + r")(?!\w)")
    return patterns


SKILL_PATTERNS = _build_skill_patterns()


def detect_skills(text):
    cleaned = preprocess_text(text)
    return sorted(
        skill for skill, pattern in SKILL_PATTERNS.items()
        if pattern.search(cleaned)
    )


# =====================================================================
# RESUME COMPLETENESS
# =====================================================================
def check_resume_completeness(text, detected_skills):
    text_lower = text.lower()

    sections = {
        "Contact information": bool(
            re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", text)
            or re.search(r"\b\d{10}\b", text)
        ),
        "Education": any(w in text_lower for w in [
            "education", "b.tech", "bachelor", "degree", "university",
            "college", "b.e", "m.tech", "b.sc", "m.sc", "school"
        ]),
        "Skills": len(detected_skills) > 0,
        "Projects": any(w in text_lower for w in [
            "projects", "project", "developed", "built",
            "implemented", "created"
        ]),
        "Experience": any(w in text_lower for w in [
            "experience", "internship", "intern", "employment",
            "work experience", "professional experience"
        ]),
    }

    score = sum(sections.values()) / len(sections) * 100
    missing = [name for name, found in sections.items() if not found]
    return sections, score, missing


# =====================================================================
# ROLE MATCHING
# =====================================================================
def match_all_roles(detected_skills):
    """Every predefined role with matched / missing skills and match %."""
    have = set(detected_skills)
    results = []

    for job, required in job_roles.items():
        req = set(required)
        matched = have & req
        missing = req - matched
        pct = len(matched) / len(req) * 100 if req else 0

        results.append({
            "job": job,
            "matched_skills": sorted(matched),
            "missing_skills": sorted(missing),
            "match_percentage": round(pct, 2),
        })

    results.sort(key=lambda r: (-r["match_percentage"], r["job"]))
    return results


def split_by_threshold(all_roles, threshold):
    eligible = [r for r in all_roles if r["match_percentage"] >= threshold]
    other = [r for r in all_roles if r["match_percentage"] < threshold]
    return eligible, other


# =====================================================================
# JOB DESCRIPTION MATCHING AND BEST-FIT ROLE
# =====================================================================
def match_job_description(resume_skills, jd_skills):
    resume_set, jd_set = set(resume_skills), set(jd_skills)
    matched = sorted(resume_set & jd_set)
    missing = sorted(jd_set - resume_set)
    extra = sorted(resume_set - jd_set)
    pct = len(matched) / len(jd_set) * 100 if jd_set else 0

    return {
        "jd_skills": sorted(jd_set),
        "matched": matched,
        "missing": missing,
        "extra": extra,
        "match_percentage": round(pct, 2),
    }


def rank_roles_for_jd(jd_skills, top_n=3):
    """
    Which predefined role is a pasted JD closest to?
    fit = 70% how much of the role's core skills the JD asks for
        + 30% how much of the JD's skills belong to that role.
    """
    jd_set = set(jd_skills)
    ranked = []

    for job, required in job_roles.items():
        req = set(required)
        overlap = jd_set & req
        coverage = len(overlap) / len(req) if req else 0
        focus = len(overlap) / len(jd_set) if jd_set else 0
        fit = (0.7 * coverage + 0.3 * focus) * 100

        ranked.append({
            "job": job,
            "fit": round(fit, 1),
            "shared_skills": sorted(overlap),
            "role_only_skills": sorted(req - jd_set),
        })

    ranked.sort(key=lambda r: (-r["fit"], r["job"]))
    return [r for r in ranked if r["fit"] > 0][:top_n]


def verdict_for(pct):
    if pct >= 80:
        return "Strong match"
    if pct >= 60:
        return "Good match"
    if pct >= 40:
        return "Partial match"
    return "Weak match"


# =====================================================================
# TEXT REPORT
# =====================================================================
def build_text_report(file_name, result, eligible, other, threshold,
                      jd_result=None, jd_roles=None):
    lines = [
        "RESUME ANALYSIS REPORT",
        "=" * 60,
        f"File: {file_name}",
        f"Predicted category: {result['category']}",
        "",
        "DETECTED SKILLS",
        "-" * 60,
        ", ".join(result["skills"]) or "None",
        "",
        "RESUME COMPLETENESS",
        "-" * 60,
        f"Score: {result['completeness_score']:.0f}%",
    ]
    for name, found in result["sections"].items():
        lines.append(f"  [{'OK' if found else 'MISSING'}] {name}")

    lines += ["", f"JOB ELIGIBILITY (minimum {threshold}%)", "-" * 60]
    if eligible:
        for job in eligible:
            lines += [
                f"{job['job']} - {job['match_percentage']:.0f}%",
                f"  Matched: {', '.join(job['matched_skills']) or 'None'}",
                f"  Missing: {', '.join(job['missing_skills']) or 'None'}",
            ]
    else:
        lines.append("No eligible job roles found.")

    lines += ["", "OTHER ROLES", "-" * 60]
    for job in other:
        lines.append(
            f"{job['job']} - {job['match_percentage']:.0f}% | "
            f"Learn: {', '.join(job['missing_skills']) or 'None'}"
        )

    if jd_result:
        lines += [
            "", "JOB DESCRIPTION MATCH", "-" * 60,
            f"Match: {jd_result['match_percentage']:.0f}% "
            f"({verdict_for(jd_result['match_percentage'])})",
            f"Skills in JD: {', '.join(jd_result['jd_skills']) or 'None'}",
            f"Matched: {', '.join(jd_result['matched']) or 'None'}",
            f"Missing: {', '.join(jd_result['missing']) or 'None'}",
        ]
        if jd_roles:
            lines.append("Closest roles to this JD: " + ", ".join(
                f"{r['job']} ({r['fit']:.0f}%)" for r in jd_roles))

    lines += ["", "This is an automated skill-based estimate, "
                  "not a hiring decision."]
    return "\n".join(lines)


# =====================================================================
# PDF REPORT  (needs:  pip install reportlab)
# =====================================================================
def build_pdf_report(file_name, result, eligible, other, threshold,
                     jd_result=None, jd_roles=None):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import (
        Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
        KeepTogether,
    )

    teal = colors.HexColor("#0E7C7B")
    ink = colors.HexColor("#12212B")
    muted = colors.HexColor("#5B6B76")
    line = colors.HexColor("#D5DEE3")
    mist = colors.HexColor("#EEF2F4")
    good = "#0A7A3E"
    bad = "#B45309"

    title = ParagraphStyle("t", fontName="Helvetica-Bold", fontSize=20,
                           leading=24, textColor=colors.white)
    subtitle = ParagraphStyle("st", fontName="Helvetica", fontSize=10,
                              leading=13, textColor=colors.HexColor("#CFEAE9"))
    h2 = ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=13,
                        leading=16, textColor=ink, spaceBefore=14,
                        spaceAfter=6)
    body = ParagraphStyle("b", fontName="Helvetica", fontSize=9.5,
                          leading=13, textColor=ink)
    small = ParagraphStyle("s", fontName="Helvetica", fontSize=8.5,
                           leading=11, textColor=muted)
    cell = ParagraphStyle("c", parent=body, fontSize=9, leading=12)
    head = ParagraphStyle("hd", parent=cell, fontName="Helvetica-Bold",
                          textColor=colors.white)

    def P(text, style=cell):
        return Paragraph(xml_escape(str(text)), style)

    def grid(rows, widths, header=True):
        t = Table(rows, colWidths=[w * mm for w in widths], repeatRows=1
                  if header else 0)
        style = [
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LINEBELOW", (0, 0), (-1, -1), 0.4, line),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ]
        if header:
            style.append(("BACKGROUND", (0, 0), (-1, 0), teal))
        t.setStyle(TableStyle(style))
        return t

    best = (eligible + other)[0] if (eligible or other) else None

    story = []

    band = Table(
        [[Paragraph("Resume analysis report", title)],
         [Paragraph(xml_escape(file_name), subtitle)]],
        colWidths=[174 * mm],
    )
    band.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), teal),
        ("LEFTPADDING", (0, 0), (-1, -1), 14),
        ("TOPPADDING", (0, 0), (0, 0), 14),
        ("BOTTOMPADDING", (0, -1), (-1, -1), 14),
    ]))
    story += [band, Spacer(1, 10)]

    summary = [
        [P("Predicted category"), P(result["category"])],
        [P("Resume completeness"),
         P(f"{result['completeness_score']:.0f}%")],
        [P("Skills detected"), P(len(result["skills"]))],
        [P("Best matching role"),
         P(f"{best['job']} ({best['match_percentage']:.0f}%)"
           if best else "-")],
    ]
    if jd_result:
        summary.append([P("Job description match"),
                        P(f"{jd_result['match_percentage']:.0f}% - "
                          f"{verdict_for(jd_result['match_percentage'])}")])
    t = grid(summary, [55, 119], header=False)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (0, -1), mist)]))
    story.append(t)

    story.append(Paragraph("Detected skills", h2))
    story.append(Paragraph(
        xml_escape(", ".join(result["skills"]) or "No skills detected."),
        body))

    story.append(Paragraph("Resume completeness", h2))
    rows = [[Paragraph("Section", head), Paragraph("Status", head)]]
    for name, found in result["sections"].items():
        colour, word = (good, "Found") if found else (bad, "Missing")
        rows.append([P(name),
                     Paragraph(f'<font color="{colour}"><b>{word}</b></font>',
                               cell)])
    story.append(grid(rows, [100, 74]))

    story.append(Paragraph(
        f"Eligible job roles (minimum {threshold}% skill match)", h2))
    if eligible:
        rows = [[Paragraph(x, head) for x in
                 ("Role", "Match", "Matched skills", "Missing skills")]]
        for j in eligible:
            rows.append([P(j["job"]), P(f"{j['match_percentage']:.0f}%"),
                         P(", ".join(j["matched_skills"]) or "None"),
                         P(", ".join(j["missing_skills"]) or "None")])
        story.append(grid(rows, [40, 18, 58, 58]))
    else:
        story.append(Paragraph("No role reaches the minimum match yet.",
                               body))

    story.append(Paragraph("Other roles and skills to learn", h2))
    rows = [[Paragraph(x, head) for x in ("Role", "Match", "Skills to learn")]]
    for j in other:
        rows.append([P(j["job"]), P(f"{j['match_percentage']:.0f}%"),
                     P(", ".join(j["missing_skills"]) or "None")])
    story.append(grid(rows, [50, 18, 106]))

    if jd_result:
        block = [Paragraph("Job description match", h2)]
        rows = [
            [P("Skills in the job description"),
             P(", ".join(jd_result["jd_skills"]) or "None")],
            [P("Matched"), P(", ".join(jd_result["matched"]) or "None")],
            [P("Missing"), P(", ".join(jd_result["missing"]) or "None")],
        ]
        t = grid(rows, [55, 119], header=False)
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (0, -1), mist)]))
        block.append(t)
        story.append(KeepTogether(block))

        if jd_roles:
            rows = [[Paragraph(x, head) for x in
                     ("Closest role to this JD", "Fit", "Shared skills")]]
            for r in jd_roles:
                rows.append([P(r["job"]), P(f"{r['fit']:.0f}%"),
                             P(", ".join(r["shared_skills"]) or "None")])
            story += [Spacer(1, 8), grid(rows, [60, 18, 96])]

    story += [Spacer(1, 14), Paragraph(
        "This report is an automated estimate based on detected skills. "
        "It is not a hiring decision.", small)]

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(muted)
        canvas.drawString(18 * mm, 10 * mm, "Resume Classification System")
        canvas.drawRightString(192 * mm, 10 * mm, f"Page {doc.page}")
        canvas.restoreState()

    buffer = io.BytesIO()
    SimpleDocTemplate(
        buffer, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
        topMargin=16 * mm, bottomMargin=18 * mm,
        title="Resume analysis report",
    ).build(story, onFirstPage=footer, onLaterPages=footer)
    return buffer.getvalue()


# =====================================================================
# RESUME HISTORY  (saved in resume_history.db next to app.py)
# =====================================================================
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "resume_history.db")


def _db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """CREATE TABLE IF NOT EXISTS history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            file_hash TEXT UNIQUE,
            file_name TEXT,
            uploaded_at TEXT,
            times_uploaded INTEGER DEFAULT 1,
            category TEXT,
            completeness REAL,
            best_role TEXT,
            best_match REAL,
            n_skills INTEGER,
            skills TEXT,
            sections TEXT,
            pdf BLOB
        )"""
    )
    return conn


def file_hash(pdf_bytes):
    return hashlib.sha256(pdf_bytes).hexdigest()


def save_history(file_name, pdf_bytes, result):
    """Save one analysed resume. The same file again only updates its date."""
    key = file_hash(pdf_bytes)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    best = result["all_roles"][0] if result["all_roles"] else None

    with closing(_db()) as conn, conn:
        found = conn.execute(
            "SELECT id FROM history WHERE file_hash = ?", (key,)
        ).fetchone()

        if found:
            conn.execute(
                "UPDATE history SET uploaded_at = ?, file_name = ?, "
                "times_uploaded = times_uploaded + 1 WHERE id = ?",
                (now, file_name, found["id"]),
            )
        else:
            conn.execute(
                "INSERT INTO history (file_hash, file_name, uploaded_at, "
                "category, completeness, best_role, best_match, n_skills, "
                "skills, sections, pdf) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (key, file_name, now, result["category"],
                 result["completeness_score"],
                 best["job"] if best else "-",
                 best["match_percentage"] if best else 0,
                 len(result["skills"]), json.dumps(result["skills"]),
                 json.dumps(result["sections"]), pdf_bytes),
            )
    return key


def load_history(search="", category="All"):
    with closing(_db()) as conn:
        rows = conn.execute(
            "SELECT id, file_hash, file_name, uploaded_at, times_uploaded, "
            "category, completeness, best_role, best_match, n_skills, "
            "skills, sections FROM history ORDER BY uploaded_at DESC, id DESC"
        ).fetchall()

    entries = []
    needle = search.strip().lower()
    for r in rows:
        e = dict(r)
        e["skills"] = json.loads(e["skills"] or "[]")
        e["sections"] = json.loads(e["sections"] or "{}")

        if category != "All" and e["category"] != category:
            continue
        if needle and needle not in e["file_name"].lower() and not any(
            needle in s for s in e["skills"]
        ):
            continue
        entries.append(e)
    return entries


def get_history_pdf(entry_id):
    with closing(_db()) as conn:
        row = conn.execute(
            "SELECT pdf FROM history WHERE id = ?", (entry_id,)
        ).fetchone()
    return row["pdf"] if row else b""


def delete_history_entry(entry_id):
    with closing(_db()) as conn, conn:
        row = conn.execute(
            "SELECT file_hash FROM history WHERE id = ?", (entry_id,)
        ).fetchone()
        conn.execute("DELETE FROM history WHERE id = ?", (entry_id,))
    return row["file_hash"] if row else None


def clear_history():
    with closing(_db()) as conn, conn:
        conn.execute("DELETE FROM history")


def format_time(stamp):
    try:
        return datetime.strptime(stamp, "%Y-%m-%d %H:%M:%S").strftime(
            "%d %b %Y, %H:%M")
    except ValueError:
        return stamp


# =====================================================================
# ===== UI =====  (everything below needs Streamlit and the model)
# =====================================================================
import streamlit as st  # noqa: E402
import joblib  # noqa: E402

st.set_page_config(
    page_title="Resume Classification System",
    page_icon="📄",
    layout="wide",
)

TEAL = "#0E7C7B"
AMBER = "#D98E04"

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,600;12..96,800&family=Figtree:wght@400;500;600&display=swap');

/* Fonts: set only on text elements so the icon font keeps working */
.stApp, .stApp p, .stApp li, .stApp label, .stApp input, .stApp textarea,
.stApp button, [data-testid="stMarkdownContainer"] { font-family: 'Figtree', system-ui, sans-serif; }
[data-testid="stIconMaterial"], .material-symbols-rounded { font-family: 'Material Symbols Rounded' !important; }

/* Page colours: forced light so it looks the same in any browser theme */
.stApp { background: #EEF2F4; color: #12212B; }
.stApp p, .stApp li, .stApp label, .stApp summary,
[data-testid="stMarkdownContainer"] { color: #12212B; }
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] * { color: #5B6B76 !important; }
[data-testid="stText"], .stApp pre, .stApp code { color: #12212B; }
.block-container { max-width: 1120px; padding-top: 1.5rem; padding-bottom: 4rem; }
header[data-testid="stHeader"] { background: transparent; }
.stDeployButton, #MainMenu, footer { display: none !important; }

h1, h2, h3, h4 { font-family: 'Bricolage Grotesque', 'Figtree', sans-serif; color: #12212B !important; letter-spacing: -0.01em; }
h3 { font-size: 1.35rem; margin-top: 1.6rem; }

[data-testid="stSidebar"] { background: #FFFFFF; border-right: 1px solid #D5DEE3; }

/* text area */
[data-baseweb="textarea"], [data-baseweb="base-input"], .stTextArea textarea {
  background: #FFFFFF !important; color: #12212B !important; border-radius: 10px; }
[data-baseweb="textarea"] { border: 1px solid #B9C8CF !important; }
.stTextArea textarea::placeholder { color: #7C8B95 !important; opacity: 1; }

/* buttons (normal, download and the uploader's Browse button) */
[data-testid="stBaseButton-secondary"] { background: #FFFFFF !important; border: 1px solid #0E7C7B !important; border-radius: 10px; }
[data-testid="stBaseButton-secondary"], [data-testid="stBaseButton-secondary"] p { color: #0E7C7B !important; font-weight: 600; }
[data-testid="stBaseButton-secondary"]:hover { background: #E2F3F2 !important; }
[data-testid="stBaseButton-primary"] { background: #0E7C7B !important; border: 1px solid #0E7C7B !important; border-radius: 10px; }
[data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primary"] p { color: #FFFFFF !important; font-weight: 600; }
[data-testid="stBaseButton-primary"]:hover { background: #0A5A59 !important; }

/* file uploader */
[data-testid="stFileUploaderDropzone"] { background: #FFFFFF !important; border: 1.5px dashed #8FB0B8; border-radius: 12px; }
[data-testid="stFileUploaderDropzone"] span, [data-testid="stFileUploaderDropzone"] small,
[data-testid="stFileUploaderDropzone"] div { color: #5B6B76; }
[data-testid="stFileUploaderFile"], [data-testid="stFileUploaderFile"] * { color: #12212B; }

/* slider */
[data-testid="stSlider"] label, [data-testid="stSlider"] p { color: #12212B; }
[data-testid="stSlider"] [role="slider"] { background-color: #0E7C7B !important; }
[data-testid="stSliderThumbValue"], [data-testid="stSliderThumbValue"] * { color: #0E7C7B !important; }

/* expanders and alerts */
[data-testid="stExpander"] { background: #FFFFFF; border: 1px solid #D5DEE3 !important; border-radius: 12px; }
[data-testid="stExpander"] summary, [data-testid="stExpander"] summary * { color: #12212B !important; }
[data-testid="stAlert"] { background: #FFFFFF !important; border: 1px solid #D5DEE3; border-radius: 10px; }
[data-testid="stAlert"], [data-testid="stAlert"] * { color: #12212B !important; }

[data-testid="stSidebar"] { background: #FFFFFF; border-right: 1px solid #D5DEE3; }

/* hero */
.hero { background: #FFFFFF; border: 1px solid #D5DEE3; border-left: 6px solid #0E7C7B; border-radius: 14px; padding: 24px 28px; margin-bottom: 18px; display: flex; flex-wrap: wrap; gap: 20px; justify-content: space-between; align-items: center; }
.hero h1 { font-size: 2.3rem; font-weight: 800; margin: 0 0 6px 0; padding: 0; line-height: 1.1; }
.hero p { margin: 0; color: #5B6B76; font-size: 1.02rem; max-width: 520px; }
.stats { display: flex; gap: 10px; flex-wrap: wrap; }
.stat { background: #EEF2F4; border-radius: 10px; padding: 10px 16px; min-width: 96px; }
.stat b { display: block; font-family: 'Bricolage Grotesque', sans-serif; font-size: 1.35rem; color: #12212B; }
.stat span { font-size: .8rem; color: #5B6B76; }

/* tabs */
.stTabs [data-baseweb="tab-list"] { gap: 6px; border-bottom: 1px solid #D5DEE3; }
.stTabs [data-baseweb="tab"] { height: 46px; padding: 0 16px; }
.stTabs [data-baseweb="tab"] p { font-weight: 600; color: #5B6B76; }
.stTabs [aria-selected="true"] p { color: #0E7C7B !important; }
.stTabs [data-baseweb="tab-highlight"] { background-color: #0E7C7B !important; height: 3px; }

/* score rings: the one animated moment on the page */
.rings { display: flex; flex-wrap: wrap; gap: 14px; margin: 6px 0 4px; }
.ring { background: #FFFFFF; border: 1px solid #D5DEE3; border-radius: 14px; padding: 16px 22px 12px; text-align: center; min-width: 170px; }
.ring-label { font-weight: 600; margin-top: 2px; color: #12212B; }
.ring-sub { font-size: .82rem; color: #5B6B76; min-height: 1.1em; }
.ring circle.fg { animation: ringfill 1s ease-out; }
@keyframes ringfill { from { stroke-dashoffset: var(--c); } }
@media (prefers-reduced-motion: reduce) { .ring circle.fg { animation: none; } }

.badge { display: inline-block; background: #12212B; color: #fff; border-radius: 8px; padding: 6px 14px; font-weight: 600; margin: 2px 0 8px; }

/* chips */
.chip { display: inline-block; padding: 4px 11px; margin: 3px 5px 3px 0; border-radius: 999px; font-size: .88rem; border: 1px solid; }
.chip.have { background: #E2F3F2; color: #0A5A59; border-color: #B6DEDC; }
.chip.miss { background: #FFF4E0; color: #8A5A00; border-color: #F1D39A; }
.chip.extra { background: #FFFFFF; color: #5B6B76; border-color: #D5DEE3; }
.muted { color: #5B6B76; }

/* role cards */
.role { background: #FFFFFF; border: 1px solid #D5DEE3; border-radius: 12px; padding: 14px 18px; margin-bottom: 10px; color: #12212B; }
.role-top { display: flex; justify-content: space-between; align-items: baseline; gap: 12px; }
.role-name { font-family: 'Bricolage Grotesque', sans-serif; font-weight: 700; font-size: 1.08rem; color: #12212B; }
.role-pct { font-weight: 700; color: #0E7C7B; }
.bar { height: 8px; background: #E3EAEE; border-radius: 99px; margin: 8px 0 10px; overflow: hidden; }
.bar > div { height: 100%; background: #0E7C7B; border-radius: 99px; }
.role .lbl { font-size: .82rem; color: #5B6B76; margin-right: 6px; }

/* completeness rows */
.check { display: flex; justify-content: space-between; background: #FFFFFF; border: 1px solid #D5DEE3; border-radius: 10px; padding: 10px 16px; margin-bottom: 6px; color: #12212B; }
.check.ok { border-left: 5px solid #0E7C7B; }
.check.no { border-left: 5px solid #D98E04; background: #FFFBF2; }
.check span { font-weight: 600; }
.check.ok span { color: #0A5A59; }
.check.no span { color: #8A5A00; }

.empty { background: #FFFFFF; border: 1.5px dashed #B9C8CF; border-radius: 12px; padding: 22px 24px; color: #5B6B76; margin-top: 10px; }
.winner { background: #12212B; color: #fff; border-radius: 12px; padding: 14px 20px; margin: 8px 0 14px; font-size: 1.05rem; }
.winner b { color: #7FD6D3; }
"""
st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)


# ---------------------------------------------------------------------
# Small HTML helpers
# ---------------------------------------------------------------------
def ring(value, label, sub="", color=TEAL):
    v = max(0.0, min(100.0, float(value)))
    r = 42
    c = 2 * math.pi * r
    off = c * (1 - v / 100)
    return (
        '<div class="ring">'
        '<svg viewBox="0 0 100 100" width="112" height="112">'
        f'<circle cx="50" cy="50" r="{r}" fill="none" stroke="#E3EAEE" '
        'stroke-width="9"/>'
        f'<circle class="fg" cx="50" cy="50" r="{r}" fill="none" '
        f'stroke="{color}" stroke-width="9" stroke-linecap="round" '
        f'stroke-dasharray="{c:.1f}" stroke-dashoffset="{off:.1f}" '
        f'style="--c:{c:.1f}" transform="rotate(-90 50 50)"/>'
        f'<text x="50" y="56" text-anchor="middle" font-size="22" '
        f'font-weight="700" fill="#12212B">{v:.0f}%</text>'
        '</svg>'
        f'<div class="ring-label">{h(label)}</div>'
        f'<div class="ring-sub">{h(sub)}</div>'
        '</div>'
    )


def chips(items, kind="have"):
    if not items:
        return '<span class="muted">None</span>'
    return "".join(f'<span class="chip {kind}">{h(i)}</span>' for i in items)


def role_card(name, pct, matched, missing, extra_label=None):
    return (
        '<div class="role">'
        '<div class="role-top">'
        f'<span class="role-name">{h(name)}</span>'
        f'<span class="role-pct">{pct:.0f}%</span>'
        '</div>'
        f'<div class="bar"><div style="width:{min(pct, 100):.0f}%"></div></div>'
        f'<div><span class="lbl">{h(extra_label or "Matched")}</span>'
        f'{chips(matched, "have")}</div>'
        f'<div><span class="lbl">Still needed</span>'
        f'{chips(missing, "miss")}</div>'
        '</div>'
    )


def html(block):
    st.markdown(block, unsafe_allow_html=True)


def record_history(file_name, pdf_bytes, result):
    """Save once per file per browser session (Streamlit re-runs a lot)."""
    key = file_hash(pdf_bytes)
    done = st.session_state.setdefault("saved_hashes", set())
    if key in done:
        return
    try:
        save_history(file_name, pdf_bytes, result)
        done.add(key)
    except Exception as e:
        st.warning(f"Could not save this resume to history: {e}")


# ---------------------------------------------------------------------
# Load model
# ---------------------------------------------------------------------
@st.cache_resource
def load_model():
    return joblib.load("resume_model.pkl")


try:
    saved_data = load_model()
    model = saved_data["model"]
    vectorizer = saved_data["vectorizer"]
    accuracy = saved_data.get("accuracy", 0)
    precision = saved_data.get("precision", 0)
    recall = saved_data.get("recall", 0)
    f1_score = saved_data.get("f1_score", 0)
except Exception as e:
    st.error(
        f"Could not load resume_model.pkl: {e}. "
        "Keep the file in the same folder as app.py."
    )
    st.stop()


# ---------------------------------------------------------------------
# Cached analysis of one resume
# ---------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def analyze_resume(pdf_bytes):
    text = extract_pdf_text(pdf_bytes)
    if not text.strip():
        return None

    cleaned = preprocess_text(text)
    category = model.predict(vectorizer.transform([cleaned]))[0]

    skills = detect_skills(text)
    sections, score, missing = check_resume_completeness(text, skills)

    return {
        "text": text,
        "category": str(category),
        "skills": skills,
        "sections": sections,
        "completeness_score": score,
        "missing_sections": missing,
        "all_roles": match_all_roles(skills),
    }


# ---------------------------------------------------------------------
# Sidebar: job description + eligibility slider
# ---------------------------------------------------------------------
SAMPLE_JD = (
    "We are hiring a Data Analyst. You will build dashboards in Power BI, "
    "write SQL queries, and clean data with Python and pandas. Strong "
    "Excel and data analysis skills are required. Good communication "
    "and teamwork are important."
)


def _load_sample():
    st.session_state["jd_text"] = SAMPLE_JD


def _clear_jd():
    st.session_state["jd_text"] = ""


with st.sidebar:
    st.markdown("### Job description")
    st.caption(
        "Paste a job description to see how a resume matches it and "
        "which role it is closest to."
    )
    st.text_area(
        "Job description text", key="jd_text", height=260,
        placeholder="Paste the full job description here...",
        label_visibility="collapsed",
    )
    b1, b2 = st.columns(2)
    b1.button("Use sample", on_click=_load_sample)
    b2.button("Clear", on_click=_clear_jd)

    st.markdown("### Eligibility")
    ELIGIBILITY_THRESHOLD = st.slider(
        "Minimum skill match for a role (%)", 40, 100, 70, 5
    )

jd_text = st.session_state.get("jd_text", "")
jd_skills = detect_skills(jd_text) if jd_text.strip() else []
jd_roles = rank_roles_for_jd(jd_skills) if jd_skills else []


# ---------------------------------------------------------------------
# Hero
# ---------------------------------------------------------------------
html(
    '<div class="hero"><div>'
    '<h1>Resume Classification System</h1>'
    '<p>Upload a resume to see its category, skills, completeness and the '
    'job roles it fits. Compare candidates or match against a job '
    'description.</p></div>'
    '<div class="stats">'
    f'<div class="stat"><b>{accuracy * 100:.1f}%</b><span>Accuracy</span></div>'
    f'<div class="stat"><b>{precision * 100:.1f}%</b><span>Precision</span></div>'
    f'<div class="stat"><b>{recall * 100:.1f}%</b><span>Recall</span></div>'
    f'<div class="stat"><b>{f1_score * 100:.1f}%</b><span>F1 score</span></div>'
    '</div></div>'
)

tab_single, tab_jd, tab_compare, tab_history = st.tabs([
    "Resume analysis", "Job description match", "Compare resumes", "History"
])


# =====================================================================
# TAB 1: SINGLE RESUME
# =====================================================================
with tab_single:
    uploaded_file = st.file_uploader(
        "Upload a resume (PDF)", type=["pdf"], key="single_upload"
    )

    result = None
    eligible, other = [], []

    if uploaded_file is not None:
        with st.spinner("Reading your resume..."):
            result = analyze_resume(uploaded_file.getvalue())

        if result is None:
            st.error(
                "No text could be read from this PDF. Upload a PDF that "
                "contains text, or check the Tesseract and Poppler paths "
                "at the top of app.py for scanned files."
            )
        else:
            eligible, other = split_by_threshold(
                result["all_roles"], ELIGIBILITY_THRESHOLD
            )
            record_history(uploaded_file.name, uploaded_file.getvalue(),
                           result)
    else:
        html('<div class="empty">Upload a PDF resume to see its category, '
             'skills, completeness score and best-fit roles.</div>')

    if result is not None:
        best = result["all_roles"][0]
        jd_result = (
            match_job_description(result["skills"], jd_skills)
            if jd_skills else None
        )

        html(f'<span class="badge">Category: {h(result["category"])}</span>')

        rings = ring(result["completeness_score"], "Completeness",
                     f'{sum(result["sections"].values())} of '
                     f'{len(result["sections"])} sections found')
        rings += ring(best["match_percentage"], "Best role match",
                      best["job"], AMBER)
        if jd_result:
            rings += ring(jd_result["match_percentage"], "Job description",
                          verdict_for(jd_result["match_percentage"]), "#12212B")
        html(f'<div class="rings">{rings}</div>')

        st.markdown("### Skills found")
        html(chips(result["skills"]) if result["skills"] else
             '<div class="empty">No known skills were detected.</div>')

        st.markdown("### Resume completeness")
        rows = "".join(
            f'<div class="check {"ok" if found else "no"}">'
            f'{h(name)}<span>{"Found" if found else "Add this"}</span></div>'
            for name, found in result["sections"].items()
        )
        html(rows)

        st.markdown("### Eligible roles")
        st.caption(
            f"Roles where at least {ELIGIBILITY_THRESHOLD}% of the required "
            "skills are on the resume. Change this in the sidebar."
        )
        if eligible:
            html("".join(
                role_card(j["job"], j["match_percentage"],
                          j["matched_skills"], j["missing_skills"])
                for j in eligible
            ))
        else:
            html('<div class="empty">No role reaches '
                 f'{ELIGIBILITY_THRESHOLD}% yet. The closest roles are '
                 'listed below with the skills to learn.</div>')

        with st.expander("Other roles and skills to learn"):
            html("".join(
                role_card(j["job"], j["match_percentage"],
                          j["matched_skills"], j["missing_skills"])
                for j in other
            ) or '<span class="muted">Every role is eligible.</span>')

        st.markdown("### Download report")
        text_report = build_text_report(
            uploaded_file.name, result, eligible, other,
            ELIGIBILITY_THRESHOLD, jd_result, jd_roles
        )

        d1, d2, _ = st.columns([1, 1, 2])
        try:
            pdf_bytes = build_pdf_report(
                uploaded_file.name, result, eligible, other,
                ELIGIBILITY_THRESHOLD, jd_result, jd_roles
            )
            d1.download_button(
                "Download PDF report", data=pdf_bytes,
                file_name="resume_analysis.pdf", mime="application/pdf",
                type="primary",
            )
        except ImportError:
            d1.warning("Run `pip install reportlab` to enable the PDF report.")

        d2.download_button(
            "Download text report", data=text_report,
            file_name="resume_analysis.txt", mime="text/plain",
        )
        if jd_result is None:
            st.caption("Paste a job description in the sidebar to include "
                       "the job description match in the report.")

        with st.expander("View extracted resume text"):
            st.text(result["text"])


# =====================================================================
# TAB 2: JOB DESCRIPTION MATCH
# =====================================================================
with tab_jd:
    if not jd_text.strip():
        html('<div class="empty">Paste a job description in the sidebar, or '
             'press <b>Use sample</b>, to see which role it is closest to.'
             '</div>')
    elif not jd_skills:
        st.warning(
            "No known skills were found in this job description. Add more "
            "detail, or add the missing skills to SKILL_ALIASES in app.py."
        )
    else:
        st.markdown("### Skills this job asks for")
        html(chips(jd_skills, "have"))

        st.markdown("### Closest predefined roles")
        st.caption("Fit combines how many of a role's core skills the job "
                   "mentions with how much of the job belongs to that role.")
        if jd_roles:
            html("".join(
                role_card(r["job"], r["fit"], r["shared_skills"],
                          r["role_only_skills"], "In this job")
                for r in jd_roles
            ))
            st.success(f"Best-fit role for this job description: "
                       f"**{jd_roles[0]['job']}**")

        st.markdown("### Resume against this job")
        if result is None:
            html('<div class="empty">Upload a resume in the '
                 '<b>Resume analysis</b> tab to see how it matches.</div>')
        else:
            jd_result = match_job_description(result["skills"], jd_skills)
            pct = jd_result["match_percentage"]
            html('<div class="rings">'
                 + ring(pct, "Job match", verdict_for(pct), "#12212B")
                 + '</div>')
            html('<div><span class="lbl muted">Matched</span> '
                 + chips(jd_result["matched"], "have") + '</div>')
            html('<div><span class="lbl muted">Missing from the resume</span> '
                 + chips(jd_result["missing"], "miss") + '</div>')
            html('<div><span class="lbl muted">Extra skills on the resume'
                 '</span> ' + chips(jd_result["extra"], "extra") + '</div>')
            if jd_result["missing"]:
                st.info("To improve this match, add or learn: "
                        + ", ".join(jd_result["missing"]))


# =====================================================================
# TAB 3: COMPARE RESUMES
# =====================================================================
with tab_compare:
    files = st.file_uploader(
        "Upload two or more resumes (PDF)", type=["pdf"],
        accept_multiple_files=True, key="multi_upload"
    )

    if not files:
        html('<div class="empty">Upload two or more resumes to rank the '
             'candidates by skills, completeness and job match.</div>')
    elif len(files) < 2:
        st.info("Add at least one more resume to compare.")
    else:
        rows, details = [], {}
        bar = st.progress(0, text="Reading resumes...")

        for i, f in enumerate(files):
            res = analyze_resume(f.getvalue())
            bar.progress((i + 1) / len(files), text="Reading resumes...")

            if res is None:
                rows.append({
                    "Candidate": f.name, "Category": "Unreadable",
                    "Skills": 0, "Completeness": 0, "Eligible roles": 0,
                    "Best role": "-", "Best role match": 0,
                    "Job match": 0,
                })
                continue

            details[f.name] = res
            record_history(f.name, f.getvalue(), res)
            top = res["all_roles"][0]
            elig, _ = split_by_threshold(res["all_roles"],
                                         ELIGIBILITY_THRESHOLD)
            rows.append({
                "Candidate": f.name,
                "Category": res["category"],
                "Skills": len(res["skills"]),
                "Completeness": round(res["completeness_score"]),
                "Eligible roles": len(elig),
                "Best role": top["job"],
                "Best role match": round(top["match_percentage"]),
                "Job match": round(
                    match_job_description(res["skills"], jd_skills)
                    ["match_percentage"]) if jd_skills else 0,
            })

        bar.empty()
        df = pd.DataFrame(rows)

        if jd_skills:
            sort_cols, note = (["Job match", "Completeness"],
                               "Ranked by job description match, then "
                               "completeness.")
        else:
            df = df.drop(columns=["Job match"])
            sort_cols, note = (["Best role match", "Completeness"],
                               "Ranked by best role match, then "
                               "completeness. Paste a job description to "
                               "rank by that instead.")

        df = df.sort_values(sort_cols, ascending=False).reset_index(drop=True)
        df.index = df.index + 1
        df.index.name = "Rank"

        html(f'<div class="winner">Top candidate: <b>{h(df.iloc[0]["Candidate"])}'
             f'</b><br><span style="font-size:.9rem;opacity:.8">{h(note)}'
             '</span></div>')

        pct_col = lambda name: st.column_config.ProgressColumn(  # noqa: E731
            name, min_value=0, max_value=100, format="%d%%")
        config = {
            "Completeness": pct_col("Completeness"),
            "Best role match": pct_col("Best role match"),
        }
        if jd_skills:
            config["Job match"] = pct_col("Job match")

        st.dataframe(df, column_config=config)

        chart_col = "Job match" if jd_skills else "Best role match"
        st.markdown(f"### {chart_col} by candidate")
        st.bar_chart(df.set_index("Candidate")[chart_col], color=TEAL)

        st.markdown("### Skill comparison")
        all_skills = sorted({s for d in details.values()
                             for s in d["skills"]})
        if all_skills:
            matrix = pd.DataFrame(
                {name: ["Yes" if s in d["skills"] else "" for s in all_skills]
                 for name, d in details.items()},
                index=all_skills,
            )
            st.dataframe(matrix)

        st.download_button(
            "Download comparison (CSV)", data=df.to_csv().encode("utf-8"),
            file_name="resume_comparison.csv", mime="text/csv",
        )

# =====================================================================
# TAB 4: HISTORY
# =====================================================================
with tab_history:
    entries = load_history()

    if not entries:
        html('<div class="empty">No resumes saved yet. Every resume you '
             'analyse is saved here automatically, so you can open it '
             'again later.</div>')
    else:
        categories = sorted({e["category"] for e in entries})
        avg_complete = sum(e["completeness"] for e in entries) / len(entries)
        top_category = max(
            categories,
            key=lambda c: sum(1 for e in entries if e["category"] == c))

        html('<div class="stats">'
             f'<div class="stat"><b>{len(entries)}</b>'
             '<span>Resumes saved</span></div>'
             f'<div class="stat"><b>{avg_complete:.0f}%</b>'
             '<span>Average completeness</span></div>'
             f'<div class="stat"><b>{h(top_category)}</b>'
             '<span>Most common category</span></div></div>')

        f1, f2 = st.columns([2, 1])
        search = f1.text_input(
            "Search by file name or skill", key="hist_search",
            placeholder="for example: python or asha")
        cat_filter = f2.selectbox(
            "Category", ["All"] + categories, key="hist_category")

        shown = load_history(search, cat_filter)

        if not shown:
            st.info("No saved resumes match this search.")
        else:
            table = pd.DataFrame([{
                "Uploaded": format_time(e["uploaded_at"]),
                "File": e["file_name"],
                "Category": e["category"],
                "Skills": e["n_skills"],
                "Completeness": round(e["completeness"]),
                "Best role": f'{e["best_role"]} ({e["best_match"]:.0f}%)',
                "Times uploaded": e["times_uploaded"],
            } for e in shown])

            st.dataframe(
                table, hide_index=True,
                column_config={"Completeness": st.column_config.ProgressColumn(
                    "Completeness", min_value=0, max_value=100,
                    format="%d%%")},
            )

            st.download_button(
                "Download history (CSV)",
                data=table.to_csv(index=False).encode("utf-8"),
                file_name="resume_history.csv", mime="text/csv",
            )

            st.markdown("### Open a saved resume")
            labels = {e["id"]: f'{format_time(e["uploaded_at"])}  |  '
                               f'{e["file_name"]}' for e in shown}
            chosen = st.selectbox(
                "Saved resumes", list(labels), format_func=labels.get,
                key="hist_pick", label_visibility="collapsed")
            entry = next(e for e in shown if e["id"] == chosen)

            html(f'<span class="badge">Category: {h(entry["category"])}'
                 '</span>')
            html('<div class="rings">'
                 + ring(entry["completeness"], "Completeness",
                        f'{sum(entry["sections"].values())} of '
                        f'{len(entry["sections"])} sections found')
                 + ring(entry["best_match"], "Best role match",
                        entry["best_role"], AMBER)
                 + '</div>')

            st.markdown("### Skills found")
            html(chips(entry["skills"]))

            st.markdown("### Eligible roles")
            saved_eligible, _ = split_by_threshold(
                match_all_roles(entry["skills"]), ELIGIBILITY_THRESHOLD)
            if saved_eligible:
                html("".join(
                    role_card(j["job"], j["match_percentage"],
                              j["matched_skills"], j["missing_skills"])
                    for j in saved_eligible))
            else:
                html('<div class="empty">No role reaches '
                     f'{ELIGIBILITY_THRESHOLD}% for this resume.</div>')

            b1, b2, _ = st.columns([1, 1, 2])
            b1.download_button(
                "Download original PDF",
                data=get_history_pdf(entry["id"]),
                file_name=entry["file_name"], mime="application/pdf",
                key=f'hist_dl_{entry["id"]}',
            )
            if b2.button("Delete this resume", key=f'hist_del_{entry["id"]}'):
                gone = delete_history_entry(entry["id"])
                st.session_state.get("saved_hashes", set()).discard(gone)
                st.rerun()

        with st.expander("Delete all history"):
            st.caption("This removes every saved resume and cannot be "
                       "undone.")
            sure = st.checkbox("Yes, delete everything", key="hist_sure")
            if st.button("Delete all", disabled=not sure, key="hist_clear"):
                clear_history()
                st.session_state["saved_hashes"] = set()
                st.rerun()

    st.caption("Resumes are saved only on this computer, in the file "
               "resume_history.db next to app.py. Delete that file to "
               "start fresh.")


st.caption(
    "Job eligibility is estimated from detected skills and the configured "
    "role requirements. It is not a hiring decision."
)