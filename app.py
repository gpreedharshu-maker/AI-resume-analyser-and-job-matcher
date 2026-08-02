import os
import re

from flask import Flask, render_template, request
from google import genai
from PyPDF2 import PdfReader
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

# ==============================
# Gemini Configuration
# ==============================
api_key = os.getenv("GEMINI_API_KEY")

print("Key loaded:", bool(api_key))
print("Key length:", len(api_key) if api_key else 0)

client = genai.Client(api_key=api_key)
client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

MODEL_NAME = "gemini-2.5-flash"


# ==============================
# Resume AI Analysis
# ==============================

def ai_analyze_resume(resume_text):

    prompt = f"""
You are an AI Career Mentor.

Analyze the following resume and return the response in EXACTLY the following format.

Do not use markdown.
Do not use **, #, or tables.
Keep the language simple, professional and concise.

Summary:
Write 3-4 sentences about the candidate.

Resume Score:
Give a score out of 100.

Strengths:
- Point 1
- Point 2
- Point 3

Weaknesses:
- Point 1
- Point 2

Missing Skills:
- Skill Name | Importance (High/Medium/Low)
- Skill Name | Importance (High/Medium/Low)
- Skill Name | Importance (High/Medium/Low)

Recommended Job Roles:
- Job Role | Match Percentage | Short Reason
- Job Role | Match Percentage | Short Reason
- Job Role | Match Percentage | Short Reason

Learning Roadmap:
Week 1:
- Topic

Week 2:
- Topic

Week 3:
- Topic

Projects to Build:
- Project 1
- Project 2

Learning Resources:
For each missing skill provide:
Skill:
Free Resources:
Documentation:
YouTube Search:

Career Tips:
- Tip 1
- Tip 2
- Tip 3

Resume:
{resume_text}
"""

    try:
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt
        )

        return response.text

    except Exception as e:
        print("Gemini Error:", repr(e))
        return f"Gemini Error: {e}"


# ==============================
# Extract Missing Skills
# ==============================

def extract_missing_skills(result):

    skills = []

    match = re.search(
        r"Missing Skills:(.*?)(?:Recommended Job Roles:|$)",
        result,
        re.DOTALL | re.IGNORECASE
    )

    if match:

        section = match.group(1)

        for line in section.splitlines():

            line = line.strip()

            if line.startswith("-"):

                skill = line[1:].strip()

                if "|" in skill:
                    skill = skill.split("|")[0].strip()

                if skill:
                    skills.append(skill)

    return skills


# ==============================
# AI Skill Teacher
# ==============================

def ai_skill_teacher(skill, role):

    prompt = f"""
You are an AI Career Mentor.

Teach the following skill in a beginner-friendly and practical way.
Do not use markdown.
Do not use **, #, or tables.

Skill: {skill}

Target Job Role: {role}

Return ONLY using the following format.

Skill Name:
{skill}

What is this skill?
Explain simply in 3-4 sentences.

Why is it important?
Explain how this skill is useful for the target job role.

Topics to Learn:
- Topic 1
- Topic 2
- Topic 3
- Topic 4

Learning Roadmap:

Week 1:
- Beginner concepts
- Practice activity

Week 2:
- Intermediate concepts
- Practice activity

Week 3:
- Practical concepts
- Practice activity

Mini Project:
Give one realistic beginner-friendly project related to the target job role.

Free Learning Resources:
Official Documentation:
Give the official documentation name.

YouTube Search:
Give a useful YouTube search phrase.

Free Course:
Suggest a free learning platform or course.

Estimated Learning Time:
Give a realistic estimate.

Learning Tips:
- Tip 1
- Tip 2
- Tip 3
"""

    try:

        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt
        )

        return response.text

    except Exception as e:

        print("Gemini Error:", e)

        return (
            "AI service is temporarily busy. "
            "Please try again in a few seconds."
        )


# ==============================
# Home
# ==============================

@app.route("/")
def home():

    return render_template("index.html")


# ==============================
# Resume Checker
# ==============================

@app.route("/checker", methods=["GET", "POST"])
def checker():

    result = None
    missing_skills = []

    if request.method == "POST":

        resume_text = request.form.get(
            "resume_text",
            ""
        ).strip()

        file = request.files.get("resume")

        # PDF Resume
        if file and file.filename.lower().endswith(".pdf"):

            try:

                reader = PdfReader(file)

                resume_text = ""

                for page in reader.pages:

                    text = page.extract_text()

                    if text:
                        resume_text += text + "\n"

            except Exception as e:

                print("PDF Error:", e)

                result = "Unable to read this PDF."

                return render_template(
                    "checker.html",
                    result=result,
                    missing_skills=[]
                )

        # Empty resume
        if not resume_text.strip():

            result = "Please upload a PDF resume."

        else:

            result = ai_analyze_resume(resume_text)

            missing_skills = extract_missing_skills(result)

    return render_template(
        "checker.html",
        result=result,
        missing_skills=missing_skills
    )


# ==============================
# Learn Skill
# ==============================

@app.route("/learn", methods=["POST"])
def learn():

    skill = request.form.get(
        "skill",
        ""
    ).strip()

    role = request.form.get(
        "role",
        ""
    ).strip()

    if not skill:

        return render_template(
            "learn.html",
            lesson="Please select a skill.",
            skill="",
            role=role
        )

    if not role:

        role = "General Career Development"

    lesson = ai_skill_teacher(
        skill,
        role
    )

    return render_template(
        "learn.html",
        lesson=lesson,
        skill=skill,
        role=role
    )


# ==============================
# Run Flask
# ==============================

if __name__ == "__main__":

    app.run(debug=True)