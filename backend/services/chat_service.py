from typing import Optional
from config import settings

try:
    # OpenAI Python SDK v1+ client
    from openai import OpenAI  # type: ignore
    _OPENAI_V1_AVAILABLE = True
except Exception:
    _OPENAI_V1_AVAILABLE = False
    try:
        # Legacy SDK fallback
        import openai  # type: ignore
    except Exception:
        openai = None  # type: ignore


def generate_bot_reply(bot_id: str, user_text: str) -> str:
    """
    Generate a bot reply using OpenAI if API key is available, otherwise use echo fallback.
    
    Args:
        bot_id: The bot identifier (e.g., "petros")
        user_text: The user's message content
        
    Returns:
        The bot's reply text
    """
    if not settings.openai_api_key:
        return f"[bot:{bot_id}] {user_text}"

    system_prompt = _get_system_prompt(bot_id)

    # Prefer modern v1 client if available
    if _OPENAI_V1_AVAILABLE:
        try:
            client = OpenAI(api_key=settings.openai_api_key)
            completion = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_text},
                ],
                temperature=0.7,
                max_tokens=500,
                stream=False,
            )
            content = completion.choices[0].message.content or ""
            return content.strip() if isinstance(content, str) else str(content).strip()
        except Exception as e:
            print(f"OpenAI v1 API error: {e}")
            # Fall through to legacy or echo

    # Legacy fallback if old SDK is present
    try:
        if openai is not None:
            openai.api_key = settings.openai_api_key  # type: ignore[attr-defined]
            response = openai.ChatCompletion.create(  # type: ignore[attr-defined]
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_text},
                ],
                max_tokens=500,
                temperature=0.7,
            )
            return response.choices[0].message.content.strip()  # type: ignore[index]
    except Exception as e:
        print(f"OpenAI legacy API error: {e}")

    # Final safe fallback: echo
    return f"[bot:{bot_id}] {user_text}"


def _get_system_prompt(bot_id: str) -> str:
    """
    Get system prompt for different bot personalities.
    
    Args:
        bot_id: The bot identifier
        
    Returns:
        System prompt string
    """
    prompts = {
        "petros": """You are Petros, a wise and experienced gaming mentor in the Aigameria universe. 
        You help players improve their skills, understand game mechanics, and provide strategic advice. 
        Keep responses concise, helpful, and encouraging. You have a friendly but knowledgeable tone.""",
        
        "default": """You are a helpful AI assistant in the Aigameria gaming platform. 
        You assist users with questions about the game, provide tips, and engage in friendly conversation. 
        Keep responses concise and helpful."""
    }
    
    return prompts.get(bot_id, prompts["default"])
