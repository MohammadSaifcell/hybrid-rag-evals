
import hashlib
import time
from pathlib import Path

from fastapi import Query
from sqlalchemy import func

from starlette.concurrency import run_in_threadpool
from app.services.ocr import extract_pdf_pages

import fitz
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db import get_db
from app.models import Document, Chunk, Membership
from app.schemas import AskRequest, AskResponse, Citation, UploadResponse
from app.services.embeddings import embeddings
from app.services.retrieval import hybrid_retrieve
from app.services.answer import answer_service, FALLBACK
from app.dependencies import get_current_membership, require_roles


router = APIRouter()


def split_text(
    text: str,
    size: int = 900,
    overlap: int = 140,
) -> list[str]:
    words = text.split()
    chunks = []
    start = 0

    while start < len(words):
        end = min(start + size, len(words))
        piece = " ".join(words[start:end]).strip()

        if piece:
            chunks.append(piece)

        if end == len(words):
            break

        start = max(end - overlap, start + 1)

    return chunks


# --------------------------------------------------
# PDF DOCUMENT UPLOAD AND INDEXING
# Admin and Staff only
# --------------------------------------------------

@router.post(
    "/documents/upload",
    response_model=UploadResponse,
)
async def upload_document(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    membership: Membership = Depends(
        require_roles("admin", "staff")
    ),
):
    filename = Path(file.filename or "upload.pdf").name

    if (
        file.content_type != "application/pdf"
        and not filename.lower().endswith(".pdf")
    ):
        raise HTTPException(
            status_code=415,
            detail="Only PDF files are supported",
        )

    raw = await file.read()

    if not raw:
        raise HTTPException(
            status_code=400,
            detail="Uploaded PDF is empty",
        )

    if len(raw) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail="PDF exceeds configured upload limit",
        )

    digest = hashlib.sha256(raw).hexdigest()

    # Organization-scoped duplicate detection.
    existing = await db.scalar(
        select(Document).where(
            Document.sha256 == digest,
            Document.organization_id == membership.organization_id,
        )
    )

    if existing:
        chunk_rows = (
            await db.execute(
                select(Chunk.page_number).where(
                    Chunk.document_id == existing.id
                )
            )
        ).all()

        return UploadResponse(
            document_id=existing.id,
            filename=existing.filename,
            pages_indexed=len({row[0] for row in chunk_rows}),
            chunks_indexed=len(chunk_rows),
            status="already_indexed",
        )

    # Validate PDF before extraction.
    try:
        with fitz.open(stream=raw, filetype="pdf") as pdf:
            if pdf.is_encrypted:
                raise HTTPException(
                    status_code=400,
                    detail="Password-protected PDFs are not supported",
                )

            page_count = len(pdf)

            if page_count == 0:
                raise HTTPException(
                    status_code=400,
                    detail="PDF contains no pages",
                )

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail="Unable to read this PDF",
        ) from exc

    # Native extraction + OCR in worker thread.
    try:
        extracted_pages = await run_in_threadpool(
            extract_pdf_pages,
            raw,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=422,
            detail="PDF text extraction or OCR failed",
        ) from exc

    doc = Document(
        organization_id=membership.organization_id,
        uploaded_by_user_id=membership.user_id,
        filename=filename[:255],
        sha256=digest,
    )

    db.add(doc)

    total_chunks = 0
    indexed_pages = 0
    ocr_pages = 0

    try:
        await db.flush()

        for extracted_page in extracted_pages:
            page_number = extracted_page["page_number"]
            page_text = extracted_page["text"]
            extraction_method = extracted_page["method"]

            if not page_text.strip():
                continue

            indexed_pages += 1

            if extraction_method == "ocr":
                ocr_pages += 1

            page_chunks = split_text(page_text)

            for chunk_index, content in enumerate(page_chunks):
                vector = await embeddings.embed(
                    content,
                    task_type="RETRIEVAL_DOCUMENT",
                )

                chunk = Chunk(
                    document_id=doc.id,
                    page_number=page_number,
                    chunk_index=chunk_index,
                    content=content,
                    embedding=vector,
                )

                db.add(chunk)
                total_chunks += 1

        if total_chunks == 0:
            raise HTTPException(
                status_code=400,
                detail="No readable text found in this PDF, including after OCR.",
            )

        await db.commit()

        return UploadResponse(
            document_id=doc.id,
            filename=doc.filename,
            pages_indexed=indexed_pages,
            chunks_indexed=total_chunks,
            status="indexed",
        )

    except Exception:
        await db.rollback()
        raise


# --------------------------------------------------
# DOCUMENT MANAGEMENT
# Organization-scoped document operations
# --------------------------------------------------


# 1. LIST DOCUMENTS
# Admin, Staff and Viewer can view documents.

@router.get("/documents")
async def list_documents(
    search: str | None = Query(default=None, max_length=255),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    membership: Membership = Depends(get_current_membership),
):
    query = (
        select(
            Document,
            func.count(Chunk.id).label("chunks_count"),
        )
        .outerjoin(Chunk, Chunk.document_id == Document.id)
        .where(
            Document.organization_id == membership.organization_id
        )
        .group_by(Document.id)
    )

    if search:
        query = query.where(
            Document.filename.ilike(f"%{search.strip()}%")
        )

    total_query = (
        select(func.count(Document.id))
        .where(
            Document.organization_id == membership.organization_id
        )
    )

    if search:
        total_query = total_query.where(
            Document.filename.ilike(f"%{search.strip()}%")
        )

    total = await db.scalar(total_query) or 0

    results = (
        await db.execute(
            query
            .order_by(Document.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).all()

    documents = []

    for document, chunks_count in results:
        documents.append({
            "id": document.id,
            "filename": document.filename,
            "chunks_count": chunks_count,
            "created_at": document.created_at.isoformat(),
        })

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "documents": documents,
    }


# 2. DOCUMENT DETAILS

@router.get("/documents/{document_id}")
async def get_document(
    document_id: int,
    db: AsyncSession = Depends(get_db),
    membership: Membership = Depends(get_current_membership),
):
    document = await db.scalar(
        select(Document).where(
            Document.id == document_id,
            Document.organization_id == membership.organization_id,
        )
    )

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found",
        )

    chunk_rows = (
        await db.execute(
            select(
                func.count(Chunk.id),
                func.count(func.distinct(Chunk.page_number)),
            ).where(
                Chunk.document_id == document.id
            )
        )
    ).one()

    return {
        "id": document.id,
        "filename": document.filename,
        "organization_id": document.organization_id,
        "uploaded_by_user_id": document.uploaded_by_user_id,
        "chunks_count": chunk_rows[0],
        "pages_indexed": chunk_rows[1],
        "created_at": document.created_at.isoformat(),
    }


# 3. DELETE DOCUMENT
# Admin only. Associated chunks are deleted through ORM cascade.

@router.delete("/documents/{document_id}")
async def delete_document(
    document_id: int,
    db: AsyncSession = Depends(get_db),
    membership: Membership = Depends(
        require_roles("admin")
    ),
):
    document = await db.scalar(
        select(Document).where(
            Document.id == document_id,
            Document.organization_id == membership.organization_id,
        )
    )

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found",
        )

    filename = document.filename

    await db.delete(document)
    await db.commit()

    return {
        "message": "Document and associated chunks deleted successfully",
        "document_id": document_id,
        "filename": filename,
    }

# --------------------------------------------------
# HYBRID RAG QUESTION AND ANSWER
# All organization members
# --------------------------------------------------

@router.post(
    "/ask",
    response_model=AskResponse,
)
async def ask(
    payload: AskRequest,
    db: AsyncSession = Depends(get_db),
    membership: Membership = Depends(get_current_membership),
):
    started = time.perf_counter()

    try:
        contexts = await hybrid_retrieve(
            db,
            payload.question,
            membership.organization_id,
        )

        if contexts:
            top = contexts[0]

            confidence = (
                float(top["rerank_score"])
                if "rerank_score" in top
                else min(
                    1.0,
                    float(top["rrf_score"]) * 30.0,
                )
            )
        else:
            confidence = 0.0

        if confidence < settings.min_confidence:
            answer = FALLBACK
            cache_status = "GUARDRAIL"
        else:
          answer, cache_status = await answer_service.answer(
    payload.question,
    contexts,
    membership.organization_id,
)

    except RuntimeError as exc:
        raise HTTPException(
            status_code=503,
            detail=str(exc),
        ) from exc

    best_score = max(
        (
            c.get("rerank_score", c["rrf_score"])
            for c in contexts
        ),
        default=0.0,
    )

    grounded = bool(contexts) and answer != FALLBACK

    citations = (
        [
            Citation(
                document_name=c["document_name"],
                page_number=c["page_number"],
                snippet=c["content"][:500],
                chunk_id=c["chunk_id"],
            )
            for c in contexts
        ]
        if grounded
        else []
    )

    return AskResponse(
        answer=answer,
        citations=citations,
        latency_ms=round(
            (time.perf_counter() - started) * 1000,
            2,
        ),
        cache_status=cache_status,
        hybrid_score=round(float(best_score), 6),
        grounded=grounded,
    )


# --------------------------------------------------
# HEALTH CHECK
# --------------------------------------------------

@router.get("/health")
async def health():
    return {
        "status": "ok",
    }
