import io, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import app as web
import career_engine as engine

class PathwiseTests(unittest.TestCase):
    def setUp(self):
        os.environ["GEMINI_API_KEY"] = ""
        self.client = web.app.test_client()

    def test_home(self):
        self.assertEqual(self.client.get("/").status_code, 200)

    def test_plan(self):
        r = self.client.post("/api/plan", json={"skills": "Python, ML, statistics", "interests": "AI"}).get_json()
        self.assertEqual(r["gap"]["title"], "AI / Machine Learning Engineer")
        self.assertIn("deep learning", r["gap"]["missing"])
        self.assertTrue(r["roadmap"])

    def test_bad_input(self):
        for body in ({}, [1], {"skills": "", "interests": " "}):
            self.assertEqual(self.client.post("/api/plan", json=body).status_code, 400)
        r = self.client.post("/api/plan", json={"skills": 5, "interests": "web", "hours": "x", "career": []})
        self.assertEqual(r.status_code, 200)

    def test_whole_words(self):
        self.assertFalse(engine.has_term("ai", "painting"))
        self.assertFalse(engine.has_term("c", "C++ developer"))

    def test_chat_offline(self):
        r = self.client.post("/api/chat", json={"question": "Which project?", "career": "Data Analyst"}).get_json()
        self.assertIn("dashboard", r["answer"])
        self.assertIn("not AI", r["source"])

    def test_resume(self):
        text = "a@b.com Education Skills Python SQL Git Projects built an app used by 50 students github " * 3
        self.assertIn("python", self.client.post("/api/resume", data={"text": text}).get_json()["found"])
        bad = {"file": (io.BytesIO(b"x"), "cv.exe")}
        self.assertEqual(self.client.post("/api/resume", data=bad).status_code, 400)

    def test_no_match(self):
        self.assertEqual(self.client.post("/api/plan", json={"skills": "cooking"}).status_code, 400)
        r = self.client.post("/api/plan", json={"skills": "cooking", "career": "Web Developer"}).get_json()
        self.assertEqual(r["matches"], [])

    def test_c_counts(self):
        self.assertIn("c", engine.analyse("Software Developer", ["c"])["have"])

if __name__ == "__main__":
    unittest.main()
