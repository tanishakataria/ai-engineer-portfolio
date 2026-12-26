# Applied AI Systems — Engineering Portfolio

Four independently testable portfolio demonstrations in a shared Python/FastAPI project. This is a **new demonstration implementation**, not a record of prior employment, deployments or production usage.

[Watch the 50-second demo video](demo/AI_Engineer_Portfolio_Demo.mp4) · [View verified sample API outputs](demo/sample-output.json).

## Retail & payments data science

[Explore the Retail Loyalty & Payments Analytics portfolio](retail-loyalty-analytics/README.md): rewards-rule simulation, SQL settlement reconciliation and an interactive monthly program dashboard, using reproducible synthetic transactions.

## PHP & WordPress web development

[Explore the new Web Development Portfolio](web-development-portfolio/README.md): responsive custom WordPress theme, inquiry-management plugin with authenticated REST endpoints, and standalone PHP/MySQL inquiry manager. These are AI-assisted source demonstrations; runtime testing is pending.

## Quick start

Requires Python 3.11+.

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux (instead):
source .venv/bin/activate
pip install -r requirements.txt
python -m uvicorn portfolio.app:app --host 127.0.0.1 --port 8000
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000) for the interactive dashboard. Open [/docs](http://127.0.0.1:8000/docs) for Swagger API documentation. No paid API key is needed for the default mode.

## Projects and demo scenarios

| Project | Demo | Actual implementation |
|---|---|---|
| RAG document intelligence | Ask when expense receipts are due, retrieve evidence or index a custom sample | Text chunking with overlap, hashed vector representations, cosine similarity, ranked source evidence, optional Chroma |
| Conversational AI | Ask about RAG, AI agents or invoices, then ask what your last message was | Session history and optional OpenAI/Gemini calls; deterministic offline fallback |
| ML data and inference pipeline | View held-out metrics and classify flowers | Reproducible data split, preprocessing, logistic regression, held-out evaluation and vectorized batch inference |
| Secure event management | Sign in as member/admin, register for an event, test role restriction | REST endpoints, password hashing, signed expiring JWTs, role enforcement, SQLite, duplicate-safe registration |

The accounting policies bundled here are fictional sample data, not financial advice or a real organization's policies. No real client data should be used.

### Demo workflow

1. **RAG:** Ask "When should expense receipts be submitted?" The answer should mention 30 days. Inspect source text and similarity scores. Ask about an unrelated topic to see the insufficient-evidence response (hashed vectors can occasionally collide).
2. **Chat:** Send "What is an AI agent?" and then "Remember my previous message?" The browser session retains recent turns.
3. **ML:** Use the default measurements (5.1, 3.5, 1.4, 0.2 cm); the prediction should be setosa with class probabilities.
4. **Events:** Sign in as member with the demo password below. Register for the example event, then try creating an event and observe the permission error. Sign in as admin to create an event.

Demo credentials (local-only; do not expose this server publicly):

| Account | Password | Permission |
|---|---|---|
| member | DemoPass123! | View and register |
| admin | DemoPass123! | View, register, create |

## Architecture

```mermaid
flowchart LR
  UI[Browser dashboard] --> API[FastAPI REST API]
  API --> RAG[Document ingestion and vector retrieval]
  API --> CHAT[Chat history]
  API --> ML[Preprocessing and classifier]
  API --> AUTH[JWT verification and role checks]
  RAG --> LLM[Optional OpenAI or Gemini]
  CHAT --> LLM
  AUTH --> DB[(SQLite events)]
```

## Optional real model APIs

Configure environment variables in your shell before starting the app. Do not commit secrets, include keys in screenshots, or submit private documents.

```powershell
# Windows PowerShell
$env:LLM_PROVIDER="openai"
$env:OPENAI_API_KEY="your-key-here"
```

```bash
# macOS/Linux
export LLM_PROVIDER=openai
export OPENAI_API_KEY="your-key-here"
```

Alternatively set `LLM_PROVIDER=gemini` and `GEMINI_API_KEY`. Model names can be overridden with `OPENAI_MODEL` and `GEMINI_MODEL`. The adapters use HTTPS JSON requests, timeouts and bounded retries for rate limits and transient failures. API usage may incur charges. Provider adapters are included but real-provider integration has not been tested with credentials.

For optional Chroma vector storage, install `chromadb` and set `VECTOR_BACKEND=chroma`. This path is optional and untested in the delivery runtime. Default retrieval is scikit-learn hashed vector similarity; the default is not a neural embedding model.

## Run via Docker

```bash
docker build -t applied-ai-portfolio .
docker run --rm -p 127.0.0.1:8000:8000 applied-ai-portfolio
```

Docker setup is supplied; a Docker build was not run in the delivery environment.

## Run tests and ML CLI

```bash
python -m unittest discover -s tests -v
python -m portfolio.ml --sample 5.1 3.5 1.4 0.2
```

Five automated test groups cover health/dashboard, retrieval and indexing, conversation history, evaluation and batch inference, authentication/authorization and idempotent registration.

## API examples

```bash
curl -X POST http://127.0.0.1:8000/api/rag/ask -H "Content-Type: application/json" -d '{"question":"When should expense receipts be submitted?"}'
curl http://127.0.0.1:8000/api/ml/metrics
curl -X POST http://127.0.0.1:8000/api/ml/predict -H "Content-Type: application/json" -d '{"samples":[[5.1,3.5,1.4,0.2]]}'
```

## Production hardening roadmap

This demo is not a production deployment. Before serving customers, replace shared demo credentials with an identity provider, require HTTPS, add tenant isolation, document quotas, session expiry and rate limiting, persist document indexes and chat state, use managed PostgreSQL, add monitoring and secrets management, and evaluate retrieval relevance and LLM unsupported claims. Add security and load tests. The CV's original Django/Firebase/React/MongoDB, PostgreSQL and PyTorch stack is not reproduced here: this portfolio version uses FastAPI, SQLite and scikit-learn with a plain browser UI for one-command local demonstration.

## Upload to GitHub

Create a new empty repository named `ai-engineer-portfolio` on your GitHub account. From the extracted directory:

```bash
git init
git add .
git commit -m "Add runnable AI engineering portfolio demos"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/ai-engineer-portfolio.git
git push -u origin main
```

You can instead upload the files through GitHub's web interface. Do not upload the virtual environment, API keys or local database. GitHub Pages cannot host the Python backend; use a suitable Python hosting service for a public live demo after securing the application.
