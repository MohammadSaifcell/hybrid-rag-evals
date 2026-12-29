import asyncio
from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from rank_bm25 import BM25Okapi

from app.models import Chunk, Document
from app.config import settings
from app.services.embeddings import embeddings


def _tokens(text: str) -> list[str]:
    return text.lower().split()


_ranker = None


def _get_ranker():
    global _ranker

    if _ranker is None:
        from flashrank import Ranker
        _ranker = Ranker(model_name=settings.reranker_model)

    return _ranker


async def hybrid_retrieve(
    db: AsyncSession,
    question: str,
    organization_id: int,
) -> list[dict]:

    if not question or not question.strip():
        return []

    # BM25 retrieval restricted to the current organization.
    stmt = (
        select(Chunk, Document.filename)
        .join(Document, Chunk.document_id == Document.id)
        .where(Document.organization_id == organization_id)
    )

    rows = (await db.execute(stmt)).all()

    if not rows:
        return []

    chunks = [row[0] for row in rows]
    names = {row[0].id: row[1] for row in rows}

    corpus = [_tokens(chunk.content) for chunk in chunks]
    bm25 = BM25Okapi(corpus)

    bm25_scores = bm25.get_scores(_tokens(question))

    bm25_ranked = sorted(
        range(len(chunks)),
        key=lambda index: bm25_scores[index],
        reverse=True,
    )[:settings.top_k_bm25]

    bm25_rank = {
        chunks[index].id: rank + 1
        for rank, index in enumerate(bm25_ranked)
    }

    # Vector retrieval restricted to the same organization.
    query_vector = await embeddings.embed(
        question,
        task_type="RETRIEVAL_QUERY",
    )

    vector_stmt = (
        select(Chunk, Document.filename)
        .join(Document, Chunk.document_id == Document.id)
        .where(Document.organization_id == organization_id)
        .order_by(Chunk.embedding.cosine_distance(query_vector))
        .limit(settings.top_k_vector)
    )

    vector_rows = (await db.execute(vector_stmt)).all()

    vector_rank = {
        row[0].id: rank + 1
        for rank, row in enumerate(vector_rows)
    }

    # Reciprocal Rank Fusion.
    fused = defaultdict(float)

    for chunk_id, rank in bm25_rank.items():
        fused[chunk_id] += 1 / (settings.rrf_k + rank)

    for chunk_id, rank in vector_rank.items():
        fused[chunk_id] += 1 / (settings.rrf_k + rank)

    by_id = {chunk.id: chunk for chunk in chunks}

    candidate_ids = sorted(
        fused,
        key=fused.get,
        reverse=True,
    )[:max(settings.top_k_final * 4, 10)]

    results = [
        {
            "chunk_id": chunk_id,
            "document_name": names[chunk_id],
            "page_number": by_id[chunk_id].page_number,
            "content": by_id[chunk_id].content,
            "rrf_score": float(fused[chunk_id]),
        }
        for chunk_id in candidate_ids
    ]

    if settings.reranker_enabled and results:
        try:
            from flashrank import RerankRequest

            ranker = _get_ranker()

            request = RerankRequest(
                query=question,
                passages=[
                    {
                        "id": index,
                        "text": item["content"],
                        "meta": item,
                    }
                    for index, item in enumerate(results)
                ],
            )

            reranked = await asyncio.to_thread(
                ranker.rerank,
                request,
            )

            results = [
                {
                    **item["meta"],
                    "rerank_score": float(item["score"]),
                }
                for item in reranked[:settings.top_k_final]
            ]

        except Exception:
            results = results[:settings.top_k_final]

    else:
        results = results[:settings.top_k_final]

    return results