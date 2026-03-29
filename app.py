import streamlit as st
import google.generativeai as genai
import os
import PyPDF2 as pdf
from dotenv import load_dotenv
import json
import requests
import webbrowser

if "redirect" not in st.session_state:
    st.session_state.redirect = False
# -------------------------
# ENV
# -------------------------

load_dotenv()

genai.configure(
    api_key=os.getenv("GOOGLE_API_KEY")
)


# -------------------------
# GEMINI
# -------------------------

def get_gemini_response(prompt):

    model = genai.GenerativeModel(
        "gemini-2.5-flash"
    )

    response = model.generate_content(
        prompt,
        generation_config={
            "response_mime_type":
            "application/json"
        }
    )

    return response.text


# -------------------------
# PDF TEXT
# -------------------------

def input_pdf_text(uploaded_file):

    reader = pdf.PdfReader(
        uploaded_file
    )

    text = ""

    for page in reader.pages:
        text += page.extract_text()

    return text[:15000]


# -------------------------
# LLM SCORING
# -------------------------

def llm_score_resume(
        resume,
        jd
):

    prompt = f"""
You are an ATS scoring engine.

Compare Resume and Job Description.

Return JSON only.

Rules:

Keyword Score =
percentage of important
JD keywords present
in resume

Similarity Score =
overall similarity

Ignore soft skills.
Focus on skills,
tools, experience,
domain.

Return:

{{
"keyword_score": 0,
"similarity_score": 0
}}

Resume:
{resume}

Job Description:
{jd}
"""

    response = get_gemini_response(
        prompt
    )

    try:

        data = json.loads(
            response
        )

        k = int(
            data.get(
                "keyword_score",
                50
            )
        )

        s = int(
            data.get(
                "similarity_score",
                50
            )
        )

    except:

        k = 50
        s = 50

    k = max(0, min(100, k))
    s = max(0, min(100, s))

    return k, s


# -------------------------
# FINAL SCORE
# -------------------------

def calculate_final_score(
        resume,
        jd
):

    k, s = llm_score_resume(
        resume,
        jd
    )

    final = int(
        0.5 * k +
        0.5 * s
    )

    if k > 80 and s > 70:
        final = max(final, 85)

    if k > 90:
        final = max(final, 90)

    if k > 95:
        final = max(final, 95)

    if final > 100:
        final = 100

    return final, k, s


# -------------------------
# PROMPT
# -------------------------

def build_prompt(
        text,
        jd,
        final_score,
        key_score,
        sim_score
):

    prompt = f"""
You are an ATS system.

Return STRICT JSON only.

Do not add text.
Do not add explanation.
Do not add markdown.
Do not add comments.

Use double quotes only.

Scores already calculated.

Final Score = {final_score}%
Keyword Score = {key_score}%
Similarity Score = {sim_score}%

JD Match must equal Final Score.

Resume:
{text}

Job Description:
{jd}

Return EXACT JSON:

{{
"JD Match": "",
"Missing Keywords": [],
"Strong Areas": [],
"Weak Areas": [],
"Suggestions": [],
"Profile Summary": ""
}}
"""

    return prompt

# -------------------------
# UI
# -------------------------

st.title(
    "Smart ATS"
)

st.write(
    "AI Resume Screening"
)

jd = st.text_area(
    "Paste Job Description"
)

uploaded_file = st.file_uploader(
    "Upload Resume PDF",
    type="pdf"
)

submit = st.button(
    "Analyze Resume"
)

match = 0
text = ""


# -------------------------
# RUN ATS
# -------------------------

if submit:

    if uploaded_file is None:

        st.warning(
            "Upload resume"
        )

    elif jd == "":

        st.warning(
            "Paste JD"
        )

    else:

        text = input_pdf_text(
            uploaded_file
        )

        final_val, key_score, sim_score = \
            calculate_final_score(
                text,
                jd
            )

        prompt = build_prompt(
            text,
            jd,
            final_val,
            key_score,
            sim_score
        )

        response = get_gemini_response(
            prompt
        )

        try:

            result = json.loads(
                response
            )

        except:

            st.error(
                "Invalid JSON"
            )

            st.write(
                response
            )

            st.stop()

        st.subheader(
            "ATS Score"
        )

        if isinstance(
            result["JD Match"],
            str
        ):

            match = float(
                result[
                    "JD Match"
                ].replace(
                    "%",
                    ""
                )
            )

        else:

            match = result[
                "JD Match"
            ]

        st.progress(
            match / 100
        )

        st.success(
            "Match : "
            + result[
                "JD Match"
            ]
        )

        st.subheader(
            "Keyword Score"
        )

        st.write(
            str(key_score) + "%"
        )

        st.subheader(
            "Similarity Score"
        )

        st.write(
            str(sim_score) + "%"
        )

        st.subheader(
            "Missing Keywords"
        )

        st.write(
            result[
                "Missing Keywords"
            ]
        )

        st.subheader(
            "Strong Areas"
        )

        st.write(
            result[
                "Strong Areas"
            ]
        )

        st.subheader(
            "Weak Areas"
        )

        st.write(
            result[
                "Weak Areas"
            ]
        )

        st.subheader(
            "Suggestions"
        )

        st.write(
            result[
                "Suggestions"
            ]
        )

        st.subheader(
            "Summary"
        )

        st.write(
            result[
                "Profile Summary"
            ]
        )

        if match > 50:
            st.success("Shortlisted")
            if st.button("Proceed"):
                    st.session_state.redirect = True

        # -------------------------
# REDIRECT HANDLER
# -------------------------

            st.components.v1.html(
            """
            <script>
            window.open(
                "http://127.0.0.1:5000",
                "_self"
            );
            </script>
            """,
            height=0
        )       