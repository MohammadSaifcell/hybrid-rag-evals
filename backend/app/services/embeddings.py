import asyncio

from google import genai
from google.genai import types
from openai import AsyncOpenAI

from app.config import settings


class EmbeddingService:
    def __init__(self):
        self.google = (
            genai.Client(api_key=settings.gemini_api_key)
            if settings.gemini_api_key
            else None
        )

        self.openai = (
            AsyncOpenAI(api_key=settings.openai_api_key)
            if settings.openai_api_key
            else None
        )

    async def embed(
        self,
        text: str,
        task_type: str = "RETRIEVAL_QUERY"
    ) -> list[float]:

        if not text or not text.strip():
            raise ValueError("Cannot generate embedding for empty text")

        if settings.embedding_provider.lower() == "openai":
            if not self.openai:
                raise RuntimeError("OPENAI_API_KEY is not configured")

            result = await self.openai.embeddings.create(
                model=settings.openai_embedding_model,
                input=text,
                dimensions=settings.embedding_dimensions
            )

            vector = result.data[0].embedding

        else:
            if not self.google:
                raise RuntimeError("GEMINI_API_KEY is not configured")

            result = await asyncio.to_thread(
                self.google.models.embed_content,
                model=settings.google_embedding_model,
                contents=text,
                config=types.EmbedContentConfig(
                    task_type=task_type,
                    output_dimensionality=settings.embedding_dimensions
                )
            )

            vector = result.embeddings[0].values

        if len(vector) != settings.embedding_dimensions:
            raise ValueError(
                f"Embedding dimension mismatch: expected "
                f"{settings.embedding_dimensions}, got {len(vector)}"
            )

        return vector


embeddings = EmbeddingService()