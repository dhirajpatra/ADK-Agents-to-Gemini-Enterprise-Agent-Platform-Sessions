import os
from google.adk.models.lite_llm import LiteLlm

def get_agent_model():
    if os.getenv("USE_LOCAL_OLLAMA", "FALSE").upper() == "TRUE":
        return LiteLlm(
            model=os.getenv("LOCAL_OLLAMA_MODEL", "ollama_chat/qwen3.5:2b-q4_K_M")
        )
    return os.getenv("MODEL", "gemini-2.5-flash")