"""Модели ответов системы на вопрос пользователя."""

from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


class SourceReference(BaseModel):
    chunk_id: str
    filename: Optional[str] = None
    chunk_index: int = 0
    relevance: float = 0.0
    start_page: int = 0
    end_page: int = 0
    download_url: Optional[str] = None
    text: str


class AnswerResponse(BaseModel):
    answer: str
    retrieved_contexts: List[str] = Field(default_factory=list)
    sources: List[SourceReference] = Field(default_factory=list)
    search_mode: str = ""
    context_stats: Dict[str, Any] = Field(default_factory=dict)
