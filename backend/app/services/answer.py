
import asyncio
import hashlib

from google import genai
from cachetools import TTLCache

from app.config import settings


FALLBACK = (
    "I don't have enough verified context in the uploaded "
    "documents to answer this."
)

SYSTEM_INSTRUCTION = (
    "You are a document-grounded assistant. Answer ONLY using "
    "the supplied source excerpts. "
    "Do not use outside knowledge, infer missing facts, or invent values. "
    "If the excerpts do not directly support the answer, reply exactly: "
    + FALLBACK + " "
    "Cite supporting excerpts using [S1], [S2] labels. "
    "Do not diagnose or recommend treatment. "
    "For medical reports, explain what the document states, and remind "
    "users that interpretation and clinical decisions belong to a "
    "qualified healthcare professional."
)

_cache = TTLCache(
    maxsize=settings.cache_maxsize,
    ttl=settings.cache_ttl_seconds,
)


class AnswerService:

    def __init__(self):
        self.client = (
            genai.Client(api_key=settings.gemini_api_key)
            if settings.gemini_api_key
            else None
        )

    async def answer(
        self,
        question: str,
        contexts: list[dict],
        organization_id: int,
    ) -> tuple[str, str]:

        # Organization-specific cache key.
        cache_data = (
            f"org:{organization_id}|"
            f"question:{question.strip().lower()}|"
            f"chunks:{'|'.join(str(c['chunk_id']) for c in contexts)}"
        )

        key = hashlib.sha256(
            cache_data.encode("utf-8")
        ).hexdigest()

        if key in _cache:
            return _cache[key], "HIT"

        if not self.client:
            raise RuntimeError(
                "GEMINI_API_KEY is not configured"
            )

        if not contexts:
            return FALLBACK, "FRESH"

        source_text = "\n\n".join(
            (
                f"[S{i + 1}] {c['document_name']} "
                f"page {c['page_number']}: {c['content']}"
            )
            for i, c in enumerate(contexts)
        )

        prompt = (
            f"QUESTION:\n{question}\n\n"
            f"VERIFIED SOURCE EXCERPTS:\n{source_text}"
        )

        response = await asyncio.to_thread(
            self.client.models.generate_content,
            model=settings.gemini_model,
            contents=prompt,
            config={
                "system_instruction": SYSTEM_INSTRUCTION,
                "temperature": 0.1,
            },
        )

        answer = (response.text or "").strip()

        if not answer:
            answer = FALLBACK

        _cache[key] = answer

        return answer, "FRESH"


answer_service = AnswerService()
