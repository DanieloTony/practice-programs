from pydantic import BaseModel
from typing import List, Dict, Any

class SearchRequest(BaseModel):
    query: str
    top_k: int = 5

class SearchResult(BaseModel):
    document_id: str
    chunk_id: str
    score: float
    content: str
    metadata: dict

class SearchResponse(BaseModel):
    results: List[SearchResult]
