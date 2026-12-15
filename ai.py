"""AI mentor: Google Gemini when GEMINI_API_KEY is set, otherwise a built-in guide."""
import json, os, urllib.request

def offline_answer(question, profile):
    q = question.lower()
    career, missing = profile["career"], profile["missing"]
    nxt = missing[0] if missing else "an advanced project"
    if "resume" in q:
        return "Keep it to one page. List projects with what you built, the tools and a measurable result. Add your GitHub link."
    if "interview" in q:
        return f"For {career} interviews, practise explaining one project clearly, revise fundamentals and do mock interviews."
    if "project" in q:
        return f"Build this: {profile['project']}. Start small, commit to GitHub often and write a clear README."
    if "intern" in q:
        return "Finish one strong project, tailor your resume to each role, and apply through company career pages and your college placement cell."
    return f"Your target is {career}. The most useful next step is to work on {nxt}, then apply it in a small project."

def ask(question, profile):
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key:
        return offline_answer(question, profile), "Built-in guide (not AI)"
    model = os.getenv("GEMINI_MODEL", "gemini-flash-latest")
    prompt = ("You are a concise, encouraging career mentor for students. Answer in under 150 words in plain text. "
              "Do not promise jobs. Student profile: " + json.dumps(profile) + "\nQuestion: " + question)
    request = urllib.request.Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        data=json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode(),
        headers={"Content-Type": "application/json", "x-goog-api-key": key})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            parts = json.load(response)["candidates"][0]["content"]["parts"]
        return "".join(p.get("text", "") for p in parts), "Gemini AI"
    except Exception as error:  # network, quota, bad key or unexpected reply
        print("Gemini request failed:", type(error).__name__, getattr(error, "code", ""))
        return offline_answer(question, profile), "Built-in guide (AI unavailable)"
