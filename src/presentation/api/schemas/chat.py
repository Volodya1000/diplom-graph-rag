from pydantic import BaseModel, Field

from src.domain.models.search import SearchMode


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatCompletionRequest(BaseModel):
    model: str = "graphrag-hybrid"
    search_mode: SearchMode | None = None
    messages: list[ChatMessage]
    temperature: float | None = Field(default=None, ge=0, le=2)
    top_k: int = Field(default=10, ge=1, le=100)


class ChatChoice(BaseModel):
    index: int
    message: ChatMessage
    finish_reason: str = "stop"


class Usage(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


class ChatCompletionResponse(BaseModel):
    id: str
    object: str = "chat.completion"
    created: int
    model: str
    choices: list[ChatChoice]
    usage: Usage
    sources: list[dict] = Field(default_factory=list)
    context_stats: dict = Field(default_factory=dict)
    retrieved_contexts: list[str] = Field(default_factory=list)
    generation_model: str = ""
