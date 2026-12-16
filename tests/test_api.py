import os, tempfile, unittest
from pathlib import Path
from fastapi.testclient import TestClient
DB=tempfile.TemporaryDirectory()
os.environ["PORTFOLIO_DB"]=str(Path(DB.name)/"test.db")
os.environ["LLM_PROVIDER"]="offline"
from portfolio.app import app
client=TestClient(app)

class TestPortfolio(unittest.TestCase):
    def token(self, user="member"):
        r=client.post("/api/auth/login",json={"username":user,"password":"DemoPass123!"})
        self.assertEqual(r.status_code,200)
        return {"Authorization":"Bearer "+r.json()["token"]}
    def test_home_health(self):
        self.assertIn("Applied AI Systems",client.get("/").text)
        self.assertEqual(client.get("/api/health").json(),{"status":"ok"})
    def test_rag(self):
        r=client.post("/api/rag/ask",json={"question":"How long after purchase should expense receipts be submitted?"})
        self.assertEqual(r.status_code,200);self.assertIn("30 days",r.json()["answer"]);self.assertTrue(r.json()["sources"])
        r=client.post("/api/rag/ingest",json={"name":"sample","text":"The project codeword is zebrapiano."})
        self.assertEqual(r.json()["chunks"],1)
        self.assertIn("zebrapiano",client.post("/api/rag/ask",json={"question":"project codeword"}).json()["answer"])
    def test_chat(self):
        self.assertIn("RAG",client.post("/api/chat",json={"session":"abc","message":"What is RAG?"}).json()["answer"])
        self.assertIn("What is RAG?",client.post("/api/chat",json={"session":"abc","message":"Remember my previous message?"}).json()["answer"])
    def test_ml(self):
        self.assertGreater(client.get("/api/ml/metrics").json()["accuracy"],.8)
        p=client.post("/api/ml/predict",json={"samples":[[5.1,3.5,1.4,.2],[6.3,3.3,6,2.5]]}).json()["predictions"]
        self.assertEqual(p[0]["label"],"setosa");self.assertEqual(len(p),2)
        self.assertEqual(client.post("/api/ml/predict",json={"samples":[[1,2]]}).status_code,400)
    def test_auth(self):
        self.assertEqual(client.get("/api/events").status_code,401)
        member=self.token()
        self.assertEqual(client.post("/api/events",headers=member,json={"title":"Test","date":"2027-01-15"}).status_code,403)
        admin=self.token("admin")
        r=client.post("/api/events",headers=admin,json={"title":"Test","date":"2027-01-15"})
        self.assertEqual(r.status_code,201);event=r.json()["id"]
        for _ in range(2):
            self.assertEqual(client.post(f"/api/events/{event}/register",headers=member).status_code,200)
        rows=client.get("/api/events",headers=member).json()["events"]
        self.assertEqual(sum(x["registered"] for x in rows if x["id"]==event),1)
        self.assertEqual(client.get("/api/events",headers={"Authorization":"Bearer invalid"}).status_code,403)

if __name__=="__main__": unittest.main()
