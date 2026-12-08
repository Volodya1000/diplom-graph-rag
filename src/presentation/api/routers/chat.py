import time
import uuid

from dishka.integrations.fastapi import FromDishka, inject
from fastapi import APIRouter, HTTPException

from src.domain.models.search import SearchMode
from src.config.app_settings import AppSettings
from src.application.use_cases.answer_question import AnswerQuestionUseCase
from src.presentation.api.schemas.chat import (
    ChatChoice,
    ChatCompletionRequest,
    ChatCompletionResponse,
    ChatMessage,
    Usage,
)

router = APIRouter(prefix="/v1/chat", tags=["Chat"])


@router.post("/completions", response_model=ChatCompletionResponse)
@inject
async def create_chat_completion(
    request: ChatCompletionRequest,
    use_case: FromDishka[AnswerQuestionUseCase],
    config: FromDishka[AppSettings],
):
    user_message = next(
        (m.content for m in reversed(request.messages) if m.role == "user"),
        "",
    )
    if not user_message:
        raise HTTPException(status_code=422, detail="No user message found")

    response = await use_case.execute(
        question=user_message,
        mode=request.search_mode or SearchMode.HYBRID,
        top_k=request.top_k or 10,
        system_prompt="\n\n".join(m.content for m in request.messages if m.role == "system") or None,
        temperature=request.temperature,
    )

    return ChatCompletionResponse(
        id=f"chatcmpl-{uuid.uuid4().hex[:12]}",
        created=int(time.time()),
        model=request.model,
        choices=[
            ChatChoice(
                index=0,
                message=ChatMessage(role="assistant", content=response.answer),
            ),
        ],
        usage=Usage(),
        sources=[s.model_dump() for s in response.sources],
        context_stats=response.context_stats,
        retrieved_contexts=response.retrieved_contexts,
        generation_model=config.llm.model_name,
    )
