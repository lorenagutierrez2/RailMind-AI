import os

from dotenv import load_dotenv
from crewai import LLM


load_dotenv()


def get_llm() -> LLM:
    """Configura el modelo de lenguaje utilizado por los agentes."""

    return LLM(
        model=os.getenv(
            "LLM_MODEL", "ollama/llama3.1:8b"
        ),
        base_url=os.getenv(
            "OLLAMA_BASE_URL", "http://localhost:11434"
        ),
        temperature=0.1
    )