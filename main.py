import streamlit as st
import PyPDF2
import io
import os
from openai import OpenAI
from dotenv import load_dotenv
from PIL import Image   # ✅ Added for logo

load_dotenv()

# ✅ Updated favicon here
st.set_page_config(page_title="RezoMind", page_icon="rezomind_icon.png", layout="centered")

# ---------------------- CUSTOM CSS ----------------------
page_bg = """
<style>
.stApp {
    background: linear-gradient(to right, #ff4e50, #f9d423);
}
.block-container {
    background: rgba(255, 255, 255, 0.97);
    padding: 2rem 3rem;
    border-radius: 18px;
    box-shadow: 0 4px 25px rgba(0,0,0,0.15);
}

/* Global text override */
html, body, [class*="css"], .markdown-text-container, .stMarkdown, .stTextInput, .stTextArea, 
.stSelectbox, .stFileUploader, .stAlert, .stWrite, .stRadio, .stCheckbox, .stSubheader, 
.stHeader, .stDataFrame {
    color: black !important;
}
h1, h2, h3, h4, h5, h6 {
    color: black !important;
}
label, .stTextInput label, .stFileUploader label {
    color: black !important;
    font-weight: 700;
}

/* Sidebar styling */
[data-testid="stSidebar"] {
    background: #ffffff;
    border-right: 2px solid #e0e0e0;
    padding-top: 20px;
}
[data-testid="stSidebar"] * {
    color: black !important;
}

/* Blue buttons */
.stButton>button {
    background: linear-gradient(90deg, #2196f3, #1e88e5);
    color: white !important;
    border-radius: 10px;
    padding: 0.7rem 1.4rem;
    font-size: 1.1rem;
    border: none;
    font-weight: 600;
}
.stButton>button:hover {
    background: linear-gradient(90deg, #1976d2, #0d47a1);
}

/* File uploader box */
.stFileUploader {
    background-color: white !important;
    padding: 1.2rem;
    border-radius: 12px;
    border: 2px solid #d0d0d0;
    box-shadow: 0 2px 8px rgba(0,0,0,0.1);
}

/* ✅ FINAL FIX — Browse button text forced to WHITE */
input[type="file"]::file-selector-button {
    color: white !important;
    -webkit-text-fill-color: white !important;
    background-color: #2196f3 !important;
    border: 1px solid #999 !important;
    padding: 0.5rem 1.2rem !important;
    border-radius: 8px !important;
    font-weight: 700 !important;
    font-size: 1rem !important;
    cursor: pointer !important;
    z-index: 9999 !important;
    text-shadow: none !important;
}

/* Violet expander header */
.streamlit-expanderHeader {
    background-color: #8e44ad !important;
    color: white !important;
    font-weight: 700;
    border-radius: 6px;
    padding: 0.6rem 1rem;
}

/* Expander content: force black at all levels */
.streamlit-expanderContent, 
.streamlit-expanderContent *,
.streamlit-expanderContent .markdown-text-container,
.streamlit-expanderContent .stMarkdown,
.streamlit-expanderContent .stText,
.streamlit-expanderContent .stAlert {
    color: black !important;
}

/* Optional: make expander pop */
.streamlit-expander {
    border: 1px solid #ccc;
    box-shadow: 0 2px 6px rgba(0,0,0,0.1);
    border-radius: 8px;
}

/* Success / error / info boxes text color */
.stAlert, .stAlert * {
    color: black !important;
}
</style>
"""
st.markdown(page_bg, unsafe_allow_html=True)
# --------------------------------------------------------

# ✅ Sidebar with Logo
with st.sidebar:
    logo = Image.open("rezomind_logo.jpg")   # ✅ Updated filename
    st.image(logo, width=220)

    st.markdown("## RezoMind")
    st.write("AI-powered resume feedback tailored to your career goals.")
    st.markdown("---")
    st.write("Made with ❤️ using Streamlit + OpenAI")

# Main Title
st.title("📄 RezoMind")
st.markdown("### Upload your resume and get AI-powered feedback tailored to your needs!")
st.markdown("---")

# Input layout
col1, col2 = st.columns([2, 1])
with col1:
    uploaded_file = st.file_uploader("Upload your resume (PDF or TXT)", type=["pdf", "txt"])
    if uploaded_file:
        st.markdown(f"✅ **Uploaded:** `{uploaded_file.name}`")
with col2:
    job_role = st.text_input("Target Role (optional)", placeholder="e.g., AI Engineer")

job_description = st.text_area("Paste Job Description (for ATS Score)", height=150)

# Analyze button
analyze = st.button("🔍 Analyze Resume")

# PDF/Text extraction
def extract_text_from_pdf(pdf_file):
    pdf_reader = PyPDF2.PdfReader(pdf_file)
    text = ""
    for page in pdf_reader.pages:
        text += page.extract_text() + "\n"
    return text

def extract_text_from_file(uploaded_file):
    if uploaded_file.type == "application/pdf":
        return extract_text_from_pdf(io.BytesIO(uploaded_file.read()))
    return uploaded_file.read().decode("utf-8")

# ATS Score Function
def score_resume_against_job(resume_text, job_description):
    resume_words = set(resume_text.lower().split())
    job_words = set(job_description.lower().split())
    matched = resume_words.intersection(job_words)
    score = int((len(matched) / len(job_words)) * 100) if job_words else 0
    missing = job_words - resume_words
    recommendations = []
    if missing:
        recommendations.append("Add missing keywords: " + ", ".join(list(missing)[:12]))
    return {"score": score, "recommendations": recommendations}

# Resume analysis
if analyze and uploaded_file:
    with st.spinner("Analyzing your resume..."):
        try:
            file_content = extract_text_from_file(uploaded_file)
            if not file_content.strip():
                st.error("❌ Could not read any text from the file.")
                st.stop()

            # MAIN FEEDBACK PROMPT
            prompt = f"""
            Analyze this resume and provide detailed, structured feedback.
            Focus on:
            - Content clarity
            - Skills presentation
            - Experience quality
            - Grammar and tone
            - Improvements for the role: {job_role if job_role else 'General'}
            - Keyword corrections
            - Missing sections

            Resume:
            {file_content}
            """

            client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are an expert resume reviewer."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=1500
            )

            st.success("✅ Analysis complete!")

            with st.expander("📄 View Detailed Feedback"):
                st.markdown(response.choices[0].message.content)

            # ✅ FIXED TEMPLATE SUGGESTIONS (Always show your 3 Overleaf links)
            fixed_template_suggestions = f"""
### ✅ Recommended ATS‑Friendly Resume Templates

Here are three high‑quality, ATS‑friendly LaTeX templates you can use:

---

#### **1. AltaCV Template**
A clean, modern, ATS‑friendly layout with strong visual hierarchy.  
🔗 https://www.overleaf.com/latex/templates/altacv-template/trgqjpwnmtgv

---

#### **2. Simple Hipster CV**
Minimal, elegant, and highly readable — perfect for tech roles.  
🔗 https://www.overleaf.com/latex/templates/simple-hipster-cv/cnpkkjdkyhhw

---

#### **3. Customised Curve CV**
A stylish yet professional template with excellent section separation.  
🔗 https://www.overleaf.com/latex/templates/a-customised-curve-cv/mvmbhkwsnmwv
"""

            with st.expander("📄 Resume Template Suggestions"):
                st.markdown(fixed_template_suggestions)

            # ATS SCORE
            if job_description.strip():
                ats = score_resume_against_job(file_content, job_description)
                st.markdown("---")
                st.subheader("📊 ATS Score")
                st.progress(ats["score"] / 100)
                st.markdown(f"### ✅ Score: **{ats['score']} / 100**")
                if ats["recommendations"]:
                    st.markdown("### 🔧 Recommendations:")
                    for rec in ats["recommendations"]:
                        st.markdown(f"- {rec}")

        except Exception as e:
            st.error(f"⚠️ Error: {str(e)}")