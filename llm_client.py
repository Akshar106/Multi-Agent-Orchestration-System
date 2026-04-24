import os
import time
import requests
from dotenv import load_dotenv

load_dotenv()

REALLM_API_KEY = os.getenv("REALLM_API_KEY")
REALLM_URL     = os.getenv("REALLM_URL")
MODEL_NAME     = os.getenv("REALLM_MODEL_NAME")

HEADERS = {
    "Authorization": f"Bearer {REALLM_API_KEY}",
    "Content-Type":  "application/json",
}


def _validate_config():
    missing = [k for k in ["REALLM_API_KEY", "REALLM_URL", "REALLM_MODEL_NAME"]
               if not os.getenv(k)]
    if missing:
        raise EnvironmentError(f"Missing required env vars: {missing}")

_validate_config()


def _build_payload(system_prompt: str, user_prompt: str) -> dict:
    return {
        "model": MODEL_NAME,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user",   "content": user_prompt},
        ],
        "temperature": 0.1,
    }


def _parse_response(response: requests.Response) -> str | None:
    try:
        data      = response.json()
        message   = data["choices"][0]["message"]
        content   = (message.get("content")           or "").strip()
        reasoning = (message.get("reasoning_content") or "").strip()
        return content or reasoning or None
    except Exception as e:
        print(f"[llm_client] Failed to parse response: {e}")
        return None


def call_reallm(system_prompt: str, user_prompt: str,
                retries: int = 3) -> str | None:
    """
    Calls the ReaLLM API with exponential-backoff retry.

    Retries on:
      - requests.Timeout  (connect or read timeout)
      - HTTP 429          (rate limited)

    Returns None without raising so callers can fall back gracefully.
    """
    payload = _build_payload(system_prompt, user_prompt)

    for attempt in range(retries + 1):
        try:
            response = requests.post(
                REALLM_URL,
                headers=HEADERS,
                json=payload,
                timeout=(3.05, 20),   # (connect_timeout, read_timeout) seconds
            )
        except requests.Timeout:
            wait = min(2 ** attempt, 60)
            print(f"[llm_client] Timeout on attempt {attempt + 1}/{retries + 1}; "
                  f"retrying in {wait}s...")
            if attempt < retries:
                time.sleep(wait)
            continue
        except requests.ConnectionError as e:
            print(f"[llm_client] Connection error: {e}")
            return None

        if response.status_code == 200:
            return _parse_response(response)

        if response.status_code == 429:
            wait = min(2 ** attempt, 60)
            print(f"[llm_client] Rate-limited (429) on attempt {attempt + 1}/{retries + 1}; "
                  f"retrying in {wait}s...")
            time.sleep(wait)
            continue

        print(f"[llm_client] API error {response.status_code}: {response.text[:300]}")
        return None

    print(f"[llm_client] All {retries + 1} attempts failed.")
    return None
