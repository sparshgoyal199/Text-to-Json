import asyncio
from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
import groq
import httpx
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, ValidationError

from core.llm import DEFAULT_TIMEOUT, GROQ_MODEL, get_structured_llm, is_configured
from models import AnalyzeRequest

FRONTEND_DIR = Path(__file__).resolve().parent / "frontend"

app = FastAPI(title="Structured JSON LLM App")
app.mount("/frontend", StaticFiles(directory=FRONTEND_DIR), name="frontend")

SYSTEM_PROMPT = (
    "You are a precise data extraction assistant. "
    "Analyze the user's text and extract the structured fields accurately."
)


@app.get("/")
async def serve_ui():
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "configured": is_configured(),
        "model": GROQ_MODEL,
        "timeout_seconds": DEFAULT_TIMEOUT,
    }


@app.post("/analyze")
async def analyze_text(request: AnalyzeRequest):
    text = request.text.strip()
    if not text:
        return JSONResponse(
            status_code=400,
            content={
                "status": "error",
                "error": "invalid_input",
                "message": "Input text cannot be empty.",
            },
        )

    timeout_seconds = request.timeout_seconds or DEFAULT_TIMEOUT

    try:
        structured_llm = get_structured_llm(timeout_seconds=timeout_seconds)
    except RuntimeError:
        return JSONResponse(
            status_code=503,
            content={
                "status": "error",
                "error": "missing_api_key",
                "message": "GROQ_API_KEY is not set. Add it to your .env file and try again.",
            },
        )

    try:
        messages = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=text),
        ]
        result = await asyncio.wait_for(
            structured_llm.ainvoke(messages),
            timeout=timeout_seconds,
        )
        data = result.model_dump() if isinstance(result, BaseModel) else result
        return {
            "status": "ok",
            "model": GROQ_MODEL,
            "data": data,
        }

    except (groq.APITimeoutError, httpx.TimeoutException, TimeoutError, asyncio.TimeoutError):
        return JSONResponse(
            status_code=504,
            content={
                "status": "error",
                "error": "llm_timeout",
                "message": (
                    f"The AI service timed out after {timeout_seconds:g}s. "
                    "Please try again in a moment."
                ),
                "retryable": True,
            },
        )
    except groq.RateLimitError:
        return JSONResponse(
            status_code=429,
            content={
                "status": "error",
                "error": "rate_limited",
                "message": "The AI service is temporarily busy. Please wait a moment and try again.",
                "retryable": True,
            },
        )
    except (groq.APIError, ValidationError):
        return JSONResponse(
            status_code=502,
            content={
                "status": "error",
                "error": "upstream_error",
                "message": "Could not get a valid structured response from the AI service. Please try again.",
                "retryable": True,
            },
        )
    except Exception:
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "error": "internal_error",
                "message": "Something went wrong while processing your request. Please try again.",
                "retryable": True,
            },
        )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)