from functools import lru_cache

from langchain_groq import ChatGroq

from ..config import settings


@lru_cache
def get_llm() -> ChatGroq:
    return ChatGroq(
        model=settings.GROQ_MODEL,
        api_key=settings.GROQ_API_KEY,
        temperature=0,
    )
