# Structured JSON LLM App

Simple FastAPI app using LangChain (`langchain-groq` + `with_structured_output`) and Pydantic to return structured JSON from an LLM, and fail politely (`504`) when the API times out.

## Structure

- `src/ai_agent_intern_project/core/llm.py` — Loads `.env` and initializes `ChatGroq` with `.with_structured_output(StructuredAnalysis)`
- `src/ai_agent_intern_project/models.py` — Pydantic request and structured output schemas
- `src/ai_agent_intern_project/main.py` — FastAPI routes (`/health`, `/analyze`) and polite timeout/error handling

## Setup

```powershell
uv sync
Copy-Item .env.example .env
# Set GROQ_API_KEY in .env
```

## Run

```powershell
uv run ai-agent-intern-project
```

- Swagger UI: `http://127.0.0.1:8000/docs`
- Health check: `http://127.0.0.1:8000/health`

## Endpoints

### `POST /analyze`

```powershell
curl.exe -X POST http://127.0.0.1:8000/analyze `
  -H "Content-Type: application/json" `
  -d "{\"text\": \"Safari 18 checkout freezes since v2.4. Priya will check webhook logs.\"}"
```

To test polite timeout handling on a live request, pass a tiny `timeout_seconds`:

```powershell
curl.exe -X POST http://127.0.0.1:8000/analyze `
  -H "Content-Type: application/json" `
  -d "{\"text\": \"Hello world\", \"timeout_seconds\": 0.001}"
```

## Run Tests

```powershell
uv run python -m unittest discover -s tests -v
```
