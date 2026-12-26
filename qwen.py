"""Use a local SSH tunnel or an explicitly configured HTTPS endpoint."""

import os
import requests
from urllib.parse import urlsplit

MODEL_ID = "Qwen/Qwen2.5-7B-Instruct"


def port():
    value = os.getenv("VLLM_PORT") or "18000"
    if not value.isdigit() or not 1024 <= int(value) <= 65535:
        raise ValueError("Set VLLM_PORT to a valid local port.")
    return int(value)


def base_url():
    url = os.getenv("VLLM_BASE_URL", "")
    if not url:
        return f"http://127.0.0.1:{port()}/v1"
    parsed = urlsplit(url)
    if not url.startswith("https://") or not parsed.hostname or parsed.username is not None:
        raise ValueError("VLLM_BASE_URL must start with https:// and contain a host without credentials.")
    return url.rstrip("/")


def complete(system, message, schema):
    key = os.getenv("VLLM_API_KEY", "").strip()
    if not key:
        raise ValueError("Run CONNECT_GPU.bat first, then restart ScopeGuard.")
    payload = {
        "model": MODEL_ID,
        "messages": [
            {
                "role": "system",
                "content": system + " Return JSON matching the requested schema.",
            },
            {"role": "user", "content": message},
        ],
        "temperature": 0,
        "max_tokens": 2048,
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": schema.__name__,
                "schema": schema.model_json_schema(),
            },
        },
    }
    try:
        with requests.Session() as session:
            session.trust_env = False
            r = session.post(
                base_url() + "/chat/completions",
                headers={"Authorization": "Bearer " + key},
                json=payload,
                timeout=(5, 150),
                allow_redirects=False,
            )
    except requests.RequestException:
        raise ValueError(
            "Cannot reach Qwen. Keep the SSH window open and wait for vLLM startup. Check VLLM_PORT."
        ) from None
    if r.status_code != 200:
        hint = {
            401: "Restart the tunnel and app with the same VLLM_API_KEY.",
            400: "Check context length and vLLM JSON schema support.",
            404: "Check the model ID and /v1 endpoint.",
        }
        raise ValueError(
            f"vLLM HTTP {r.status_code}. "
            + hint.get(r.status_code, "Inspect the GPU terminal.")
        )
    try:
        choice = r.json()["choices"][0]
        content = choice["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError):
        raise ValueError("Invalid response from vLLM.") from None
    if choice.get("finish_reason") == "length":
        raise ValueError("Generation reached its token limit. Try a smaller request.")
    return content or ""
