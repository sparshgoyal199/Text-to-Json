# Structured JSON Text Analyzer

A FastAPI web application powered by **LangChain (`langchain-groq`)** and **Pydantic** that converts unstructured text into strict, schema-validated JSON—and fails politely with HTTP `504` when the LLM API times out.

## Features

- **Structured JSON Output**: Uses `ChatGroq` with `.with_structured_output(StructuredAnalysis)` to extract:
  - `title` — short headline summarizing the text
  - `category` — `bug_report`, `feature_request`, `meeting_notes`, `support_ticket`, or `other`
  - `sentiment` — `positive`, `neutral`, `negative`, or `mixed`
  - `summary` — concise 1–2 sentence overview
  - `key_points` — list of extracted takeaways
  - `action_items` — list of tasks with `task`, `owner`, and `priority` (`low`, `medium`, `high`)
- **Polite Timeout Handling**: Configures `request_timeout`, disables SDK retries (`max_retries=0`), and enforces `asyncio.wait_for(...)`. Timeouts return HTTP `504` with a clean, retryable JSON error (`llm_timeout`) instead of crashing.
- **Responsive Web UI**: Plain HTML, CSS, and JavaScript interface served at `/` with sample inputs, readable & raw JSON views, and a **Test Timeout** button.

## Project Structure

```text
.
├── core/
│   ├── __init__.py
│   └── llm.py          # Loads .env and initializes ChatGroq + with_structured_output
├── frontend/
│   ├── index.html      # UI explaining accepted inputs and extracted JSON fields
│   ├── style.css       # Responsive dark-slate styling
│   └── app.js          # API calls, tabs, sample inputs, and preview rendering
├── tests/
│   └── test_app.py     # Unit tests for structured JSON, timeouts, UI, and health check
├── main.py             # FastAPI app and routes (/, /health, /analyze)
├── models.py           # Pydantic request and structured output schemas
├── pyproject.toml      # Project metadata and uv dependencies
└── README.md
```

## Setup

1. Install dependencies with `uv`:

   ```powershell
   uv sync
   ```

2. Add your Groq API key to `.env` in the project root:

   ```env
   GROQ_API_KEY=your_groq_api_key_here
   GROQ_MODEL=openai/gpt-oss-20b
   LLM_TIMEOUT_SECONDS=20.0
   ```

## Run the App

```powershell
uv run python main.py
```

Or run Uvicorn directly:

```powershell
uv run uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

Then open:

- **Web UI**: `http://127.0.0.1:8000/`
- **Swagger Docs**: `http://127.0.0.1:8000/docs`
- **Health Check**: `http://127.0.0.1:8000/health`

## API Usage

### `POST /analyze`

**Structured JSON request:**

```powershell
curl.exe -X POST http://127.0.0.1:8000/analyze `
  -H "Content-Type: application/json" `
  -d "{\"text\": \"Safari 18 checkout freezes since v2.4. Priya will check webhook logs today.\"}"
```

**Test polite timeout (`504`) on a live request:**

```powershell
curl.exe -X POST http://127.0.0.1:8000/analyze `
  -H "Content-Type: application/json" `
  -d "{\"text\": \"Summarize this meeting note.\", \"timeout_seconds\": 0.001}"
```

Example timeout response (`HTTP 504`):

```json
{
  "status": "error",
  "error": "llm_timeout",
  "message": "The AI service timed out after 0.001s. Please try again in a moment.",
  "retryable": true
}
```

## Run Tests

```powershell
uv run python -m unittest discover -s tests -v
```
