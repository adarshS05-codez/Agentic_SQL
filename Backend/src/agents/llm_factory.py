import logging
from src.config.settings import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


def get_llm(max_tokens: int = 700, temperature: float = 0.1):
    """Selects and returns the first configured LLM client in priority order:
    1. Groq (free, fast inference)
    2. Google Gemini (free fallback)
    3. OpenAI (paid fallback)
    Returns None if no API key is configured so deterministic fallbacks can run.
    """
    # Step 1: Try Groq Cloud first via its OpenAI-compatible endpoint
    if settings.GROQ_API_KEY and settings.GROQ_API_KEY.startswith("gsk_"):
        try:
            from langchain_openai import ChatOpenAI
            return ChatOpenAI(
                model="openai/gpt-oss-120b",
                api_key=settings.GROQ_API_KEY,
                base_url="https://api.groq.com/openai/v1",
                temperature=temperature,
                max_tokens=max_tokens,
            )
        except Exception as e:
            logger.warning(f"Failed to initialize Groq LLM: {e}")

    # Step 2: Fall back to Google Gemini if configured
    if settings.GEMINI_API_KEY and len(settings.GEMINI_API_KEY) > 10:
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
            return ChatGoogleGenerativeAI(
                model="gemini-1.5-flash",
                google_api_key=settings.GEMINI_API_KEY,
                temperature=temperature,
                max_output_tokens=max_tokens,
            )
        except Exception as e:
            logger.warning(f"Failed to initialize Gemini LLM: {e}")

    # Step 3: Fall back to OpenAI if configured
    if settings.OPENAI_API_KEY and settings.OPENAI_API_KEY.startswith("sk-"):
        try:
            from langchain_openai import ChatOpenAI
            return ChatOpenAI(
                model="gpt-4o-mini",
                api_key=settings.OPENAI_API_KEY,
                temperature=temperature,
                max_tokens=max_tokens,
            )
        except Exception as e:
            logger.warning(f"Failed to initialize OpenAI LLM: {e}")

    return None


def run_specialist_loop(
    system_prompt: str,
    user_prompt: str,
    tools: list,
    max_steps: int = 3,
    max_tokens: int = 550,
) -> str:
    """Runs a bounded LangGraph agent -> ToolNode -> agent loop for specialist nodes.
    Caps tool hops (`max_steps`) and output length (`max_tokens`) to stay within free-tier limits.
    """
    from langchain_core.messages import SystemMessage, HumanMessage, ToolMessage
    from langgraph.prebuilt import ToolNode

    # Step 1: Initialize the LLM; return empty string if no API key is available
    llm = get_llm(max_tokens=max_tokens, temperature=0.1)
    if llm is None:
        return ""

    # Step 2: Bind only this specialist's allowed tools and create a LangGraph ToolNode executor
    llm_with_tools = llm.bind_tools(tools)
    tool_node = ToolNode(tools)
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_prompt),
    ]

    # Step 3: Alternate between LLM reasoning and tool execution up to `max_steps` iterations
    for _ in range(max_steps):
        ai_msg = llm_with_tools.invoke(messages)
        messages.append(ai_msg)

        # If the LLM did not request any tool call, we already have its final response
        if not getattr(ai_msg, "tool_calls", None):
            return (ai_msg.content or "").strip()

        # Execute requested tool(s) via LangGraph ToolNode and append tool outputs
        tool_result = tool_node.invoke({"messages": [ai_msg]})
        for tm in tool_result.get("messages", []):
            if isinstance(tm, ToolMessage):
                messages.append(tm)

    # Step 4: Force one final plain-text synthesis if max tool steps were reached
    final_msg = llm.invoke(messages)
    return (final_msg.content or "").strip()
