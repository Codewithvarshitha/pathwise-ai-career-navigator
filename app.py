import io, os
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
from pypdf import PdfReader
import ai
import career_engine as engine

load_dotenv()
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024

def fail(message, code=400):
    return jsonify(error=message), code

def profile_from(data):
    skills = engine.normalise(str(data.get("skills", ""))[:1000])
    interests = str(data.get("interests", ""))[:1000]
    career = data.get("career")
    if career not in list(engine.CAREERS):
        career = engine.recommend(skills, interests)[0]["title"]
    return skills, interests, career

def json_body():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}

@app.get("/")
def home():
    return render_template("index.html", careers=list(engine.CAREERS))

@app.post("/api/plan")
def plan():
    data = json_body()
    skills, interests, career = profile_from(data)
    if not skills and not interests.strip():
        return fail("Enter at least one skill or interest.")
    try:
        hours = int(data.get("hours", 7))
    except (TypeError, ValueError):
        hours = 7
    matches = [m for m in engine.recommend(skills, interests) if m["match"] > 0][:3]
    if not matches and data.get("career") not in list(engine.CAREERS):
        return fail("No career match yet. Add a technical skill (such as Python or HTML), an interest (such as data or web), or choose a target career.")
    return jsonify(matches=matches, gap=engine.analyse(career, skills),
                   roadmap=engine.roadmap(career, skills, data.get("level"), hours))

@app.post("/api/chat")
def chat():
    data = json_body()
    question = str(data.get("question", "")).strip()[:500]
    if not question:
        return fail("Type a question first.")
    skills, interests, career = profile_from(data)
    profile = {"career": career, "skills": skills, "interests": interests,
               "missing": engine.analyse(career, skills)["missing"], "project": engine.CAREERS[career][2]}
    answer, source = ai.ask(question, profile)
    return jsonify(answer=answer, source=source)

@app.post("/api/resume")
def resume():
    text, upload = request.form.get("text", ""), request.files.get("file")
    if upload and upload.filename:
        name = upload.filename.lower()
        try:
            if name.endswith(".pdf"):
                text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(upload.read())).pages[:5])
            elif name.endswith(".txt"):
                text = upload.read().decode("utf-8", "ignore")
            else:
                return fail("Upload a PDF or TXT file.")
        except Exception:
            return fail("That PDF could not be read. Paste the text instead.")
    if len(text.split()) < 20:
        return fail("Not enough text found (need 20+ words). Scanned PDFs do not work.")
    career = request.form.get("career")
    if career not in engine.CAREERS:
        career = "Software Developer"
    return jsonify(career=career, **engine.check_resume(text[:30000], career))

@app.errorhandler(413)
def too_large(_):
    return fail("File is too large (limit 2 MB).", 413)

if __name__ == "__main__":
    app.run(port=int(os.getenv("PORT", 5000)), debug=False)
