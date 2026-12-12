import logging

from langchain_litellm import ChatLiteLLM
from langchain_core.output_parsers import StrOutputParser
from app.settings import settings

logger = logging.getLogger(__name__)

class LLM():
    try:
        # Primary model
        primary = ChatLiteLLM(model=settings.primary_model,temperature=0)
        # Fallbacks (any LangChain-compatible model)
        fallback_1 = ChatLiteLLM(model=settings.fallback_model_1, temperature=0.2)
        fallback_2 = ChatLiteLLM(model=settings.fallback_model_2, temperature=0.2)

        # LangChain's .with_fallbacks() chains them together
        robust_llm = primary.with_fallbacks([fallback_1, fallback_2])
        llm_string = robust_llm | StrOutputParser()
    except Exception:
        logger.exception("Failed to initialize LLM models.")
        raise

llm_client=LLM()

