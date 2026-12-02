import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq

from models import StructuredAnalysis

load_dotenv()

GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
DEFAULT_TIMEOUT = float(os.getenv("LLM_TIMEOUT_SECONDS", "20.0"))


def is_configured() -> bool:
    return bool(os.getenv("GROQ_API_KEY", "").strip())


def get_structured_llm(timeout_seconds: float | None = None):
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GROQ_API_KEY is not set.")

    timeout = timeout_seconds or DEFAULT_TIMEOUT
    llm = ChatGroq(
        model=GROQ_MODEL,
        groq_api_key=api_key,
        temperature=0,
        request_timeout=timeout,
        max_retries=0,
    )
    return llm.with_structured_output(StructuredAnalysis)
