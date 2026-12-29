from pydantic import BaseModel, Field

class Citation(BaseModel):
    document_name: str
    page_number: int
    snippet: str
    chunk_id: int

class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=4000)

class AskResponse(BaseModel):
    answer: str
    citations: list[Citation]
    latency_ms: float
    cache_status: str
    hybrid_score: float
    grounded: bool

class UploadResponse(BaseModel):
    document_id: int
    filename: str
    pages_indexed: int
    chunks_indexed: int
    status: str
