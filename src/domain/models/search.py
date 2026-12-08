"""Value Objects (Models) для поисковой подсистемы."""

from __future__ import annotations

from enum import Enum
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


class SearchMode(str, Enum):
    LOCAL = "local"
    GLOBAL = "global"
    LOCAL_PPR = "local_ppr"
    HYBRID = "hybrid"


class RetrievedChunk(BaseModel):
    chunk_id: str
    text: str
    score: float = 0.0
    source_filename: Optional[str] = None
    chunk_index: int = 0
    start_page: int = 0
    end_page: int = 0
    headings: List[str] = Field(default_factory=list)


class RetrievedTriple(BaseModel):
    subject: str
    subject_type: str
    predicate: str
    object: str
    object_type: str
    score: float = 0.0


class RetrievedCommunity(BaseModel):
    community_id: int
    summary: str
    key_entities: List[str] = Field(default_factory=list)
    relevance_score: float = 0.0


class RetrievalResult(BaseModel):
    chunks: List[RetrievedChunk] = Field(default_factory=list)
    triples: List[RetrievedTriple] = Field(default_factory=list)
    communities: List[RetrievedCommunity] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)
