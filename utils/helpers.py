import os
import re
import secrets
import string
import requests
from config import OPENROUTER_API_KEY, AI_CHAT_MODEL


def is_valid_url(url: str) -> bool:
    pattern = re.compile(
        r"^(https?://)?([\w\-]+\.)+[\w]{2,}(/[\w\-./?%&=]*)?$"
    )
    return bool(pattern.match(url))


def generate_password(length: int = 16) -> str:
    chars = string.ascii_letters + string.digits + "!@#$%^&*()"
    return "".join(secrets.choice(chars) for _ in range(length))


def openrouter_chat(messages: list, model: str = AI_CHAT_MODEL) -> str:
    """Send messages to OpenRouter and return the assistant reply."""
    if not OPENROUTER_API_KEY:
        return "⚠️ OpenRouter API key not configured."
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": messages,
    }
    try:
        resp = requests.post(
            "[openrouter.ai](https://openrouter.ai/api/v1/chat/completions)",
            headers=headers,
            json=payload,
            timeout=30,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]
    except Exception as e:
        return f"⚠️ AI Error: {str(e)}"


def shorten_url(long_url: str) -> str:
    """Use TinyURL free API (no key needed)."""
    try:
        resp = requests.get(
            f"[tinyurl.com](https://tinyurl.com/api-create.php?url={long_url})",
            timeout=10
        )
        if resp.status_code == 200:
            return resp.text.strip()
    except Exception:
        pass
    return long_url


def search_movie(title: str, api_key: str) -> dict:
    try:
        resp = requests.get(
            f"[omdbapi.com](http://www.omdbapi.com/?t={title}&apikey={api_key}&plot=short)",
            timeout=10
        )
        data = resp.json()
        if data.get("Response") == "True":
            return data
    except Exception:
        pass
    return {}


def remove_background(image_bytes: bytes, api_key: str) -> bytes | None:
    """Call remove.bg API."""
    try:
        resp = requests.post(
            "[api.remove.bg](https://api.remove.bg/v1.0/removebg)",
            files={"image_file": ("image.png", image_bytes)},
            data={"size": "auto"},
            headers={"X-Api-Key": api_key},
            timeout=30,
        )
        if resp.status_code == 200:
            return resp.content
    except Exception:
        pass
    return None


def translate_text(text: str, target_lang: str) -> str:
    """Use MyMemory free translation API."""
    try:
        resp = requests.get(
            "[api.mymemory.translated.net](https://api.mymemory.translated.net/get)",
            params={"q": text, "langpair": f"en|{target_lang}"},
            timeout=10,
        )
        data = resp.json()
        return data["responseData"]["translatedText"]
    except Exception as e:
        return f"Translation error: {e}"


def generate_ai_image(prompt: str, api_key: str) -> bytes | None:
    """Generate image via Stability AI."""
    if not api_key:
        return None
    try:
        resp = requests.post(
            "[api.stability.ai](https://api.stability.ai/v1/generation/stable-diffusion-xl-1024-v1-0/text-to-image)",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            json={
                "text_prompts": [{"text": prompt, "weight": 1}],
                "cfg_scale": 7,
                "height": 1024,
                "width": 1024,
                "samples": 1,
                "steps": 30,
            },
            timeout=60,
        )
        if resp.status_code == 200:
            import base64
            data = resp.json()
            img_b64 = data["artifacts"][0]["base64"]
            return base64.b64decode(img_b64)
    except Exception:
        pass
    return None
