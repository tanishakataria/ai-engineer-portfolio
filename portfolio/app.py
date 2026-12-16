from pathlib import Path
from datetime import date
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from .rag import RAG
from .chat import Chat
from .ml import InferencePipeline
from .events import Events
from .llm import ProviderError

ROOT=Path(__file__).resolve().parent.parent
app=FastAPI(title="AI Engineering Portfolio",version="1.0.0")
rag=RAG(); rag.ingest("firm_policy.txt",(ROOT/"sample_data/firm_policy.txt").read_text())
chat=Chat(); ml=InferencePipeline(); events=Events()
app.mount("/static",StaticFiles(directory=ROOT/"static"),name="static")

@app.exception_handler(ProviderError)
async def provider_error(request:Request,exc:ProviderError):
    return JSONResponse({"detail":str(exc)},status_code=502)
@app.exception_handler(ValueError)
async def value_error(request:Request,exc:ValueError):
    return JSONResponse({"detail":str(exc)},status_code=400)
@app.exception_handler(PermissionError)
async def permission_error(request:Request,exc:PermissionError):
    return JSONResponse({"detail":str(exc)},status_code=403)

class Question(BaseModel):
    question:str=Field(min_length=1,max_length=2000)
class Document(BaseModel):
    name:str=Field(min_length=1,max_length=120)
    text:str=Field(min_length=1,max_length=30000)
class Message(BaseModel):
    session:str=Field(min_length=1,max_length=80)
    message:str=Field(min_length=1,max_length=2000)
class Samples(BaseModel):
    samples:list[list[float]]=Field(min_length=1,max_length=100)
class Credentials(BaseModel):
    username:str=Field(max_length=80)
    password:str=Field(max_length=200)
class Event(BaseModel):
    title:str=Field(min_length=1,max_length=120)
    date:date
def bearer(authorization):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401,"Bearer token required.")
    return authorization[7:]

@app.get("/")
def home(): return FileResponse(ROOT/"static/index.html")
@app.get("/api/health")
def health(): return {"status":"ok"}
@app.post("/api/rag/ingest")
def ingest(doc:Document): return {"chunks":rag.ingest(doc.name,doc.text)}
@app.post("/api/rag/ask")
def ask(q:Question): return rag.answer(q.question)
@app.post("/api/chat")
def converse(msg:Message): return chat.ask(msg.session,msg.message)
@app.get("/api/ml/metrics")
def metrics(): return ml.metrics
@app.post("/api/ml/predict")
def predict(s:Samples): return {"predictions":ml.predict(s.samples)}
@app.post("/api/auth/login")
def login(c:Credentials): return {"token":events.login(c.username,c.password)}
@app.get("/api/events")
def list_events(authorization:str|None=Header(default=None)): return {"events":events.list(bearer(authorization))}
@app.post("/api/events",status_code=201)
def add_event(e:Event,authorization:str|None=Header(default=None)): return {"id":events.add(bearer(authorization),e.title,e.date.isoformat())}
@app.post("/api/events/{event_id}/register")
def register(event_id:int,authorization:str|None=Header(default=None)): events.register(bearer(authorization),event_id); return {"registered":True}
