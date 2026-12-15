"""Rule-based career matching, skill gaps, roadmap and resume checks."""
import re

# title: (skills in learning order, interest keywords, project idea)
CAREERS = {
    "AI / Machine Learning Engineer": (["python", "statistics", "data analysis", "machine learning", "deep learning", "git"], ["ai", "artificial intelligence", "machine learning", "data", "math"], "Train and demo a model that predicts student exam scores"),
    "Data Analyst": (["excel", "sql", "python", "statistics", "data visualization"], ["data", "business", "analytics", "math"], "Build a dashboard from a public dataset"),
    "Web Developer": (["html", "css", "javascript", "react", "git"], ["web", "design", "frontend", "websites"], "Build and deploy a responsive portfolio website"),
    "Software Developer": (["python", "java", "c", "data structures", "problem solving", "sql", "git"], ["coding", "software", "apps", "programming"], "Build a task manager with a database"),
    "Cybersecurity Analyst": (["networking", "linux", "python", "security"], ["security", "cybersecurity", "ethical hacking", "networks"], "Write a password-strength checker and a security report"),
    "Cloud / DevOps Engineer": (["linux", "git", "python", "cloud", "docker"], ["cloud", "devops", "automation", "systems"], "Containerise a web app and set up automatic tests"),
}
RESOURCES = {
    "python": "https://docs.python.org/3/tutorial/", "statistics": "https://www.khanacademy.org/math/statistics-probability",
    "machine learning": "https://developers.google.com/machine-learning/crash-course", "html": "https://developer.mozilla.org/docs/Web/HTML",
    "css": "https://developer.mozilla.org/docs/Web/CSS", "javascript": "https://developer.mozilla.org/docs/Web/JavaScript",
    "react": "https://react.dev/learn", "git": "https://git-scm.com/doc", "sql": "https://www.w3schools.com/sql/",
    "docker": "https://docs.docker.com/get-started/", "java": "https://dev.java/learn/",
}
ALIASES = {"js": "javascript", "ml": "machine learning", "dsa": "data structures", "c programming": "c", "html5": "html",
           "css3": "css", "reactjs": "react", "visualization": "data visualization", "cyber security": "security"}
ALL_SKILLS = sorted({s for c in CAREERS.values() for s in c[0]} | {"c", "communication"})

def normalise(text):
    items = [s.strip().lower() for s in re.split(r"[,;\n]", text) if s.strip()]
    return list(dict.fromkeys(ALIASES.get(s, s) for s in items))

def has_term(term, text):
    """Whole-word match, so 'ai' does not match 'painting' and 'c' does not match 'C++'."""
    return re.search(rf"(?<![\w+#]){re.escape(term)}(?![\w+#])", text.lower()) is not None

def analyse(title, skills):
    needed = CAREERS[title][0]
    have = [s for s in needed if s in skills]
    return {"title": title, "have": have, "missing": [s for s in needed if s not in skills],
            "readiness": round(100 * len(have) / len(needed))}

def recommend(skills, interests):
    ranked = []
    for title, (_, keywords, _) in CAREERS.items():
        result = analyse(title, skills)
        hits = sum(has_term(k, interests) for k in keywords)
        result["match"] = round(result["readiness"] * 0.7 + min(hits * 10, 30))
        ranked.append(result)
    return sorted(ranked, key=lambda r: r["match"], reverse=True)

def roadmap(title, skills, level, hours):
    missing = analyse(title, skills)["missing"]
    base = {"Beginner": 3, "Intermediate": 2, "Advanced": 1}.get(level, 3)
    weeks = max(1, round(base * 7 / max(1, min(hours, 40))))
    steps, start = [], 1
    def add(length, task, link=None):
        nonlocal start
        label = f"Week {start}" if length == 1 else f"Weeks {start}–{start + length - 1}"
        steps.append({"when": label, "task": task, "link": link})
        start += length
    for skill in missing:
        add(weeks, f"Learn {skill}: study the basics, then solve small exercises.", RESOURCES.get(skill))
    add(2, f"Project: {CAREERS[title][2]}.")
    add(1, "Publish it on GitHub, update your resume and apply for internships.")
    return steps

def check_resume(text, title):
    found = [s for s in ALL_SKILLS if has_term(s, text) or any(has_term(a, text) for a, b in ALIASES.items() if b == s)]
    needed = CAREERS[title][0]
    words = len(text.split())
    checks = [
        ("Email address", bool(re.search(r"[\w.+-]+@[\w-]+\.\w+", text))),
        ("Education section", has_term("education", text)),
        ("Skills section", has_term("skills", text)),
        ("Projects section", has_term("projects", text) or has_term("project", text)),
        ("Experience or internship", has_term("experience", text) or has_term("internship", text)),
        ("GitHub or LinkedIn link", bool(re.search(r"github|linkedin", text, re.I))),
        ("Numbers showing results", bool(re.search(r"\d+\s*%|\d+\+|\b\d+ (users|students|members|projects)", text, re.I))),
        ("Length 150–800 words", 150 <= words <= 800),
    ]
    matched = [s for s in needed if s in found]
    score = round(60 * sum(ok for _, ok in checks) / len(checks) + 40 * len(matched) / len(needed))
    return {"score": score, "words": words, "found": found, "missing": [s for s in needed if s not in found],
            "checks": [{"name": n, "ok": ok} for n, ok in checks]}
