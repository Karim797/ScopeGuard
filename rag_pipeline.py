import os, json
from time import perf_counter
from functools import lru_cache
from typing import Literal
from pydantic import BaseModel, ValidationError
from google import genai
from google.genai import types
from google.genai.errors import APIError
from retriever import search
import prompts, qwen


class Answer(BaseModel):
    answer: str
    sources: list[str]


class Change(BaseModel):
    feature: str
    classification: Literal["IN_SCOPE", "OUT_OF_SCOPE", "PARTIALLY_COVERED", "UNCLEAR"]
    reason: str
    sources: list[str]
    risk: Literal["LOW", "MEDIUM", "HIGH"]
    action: str


class Features(BaseModel):
    items: list[str]


@lru_cache(maxsize=1)
def provider():
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise ValueError(
            "Set GEMINI_API_KEY in .env and restart for generative features."
        )
    client = genai.Client(
        api_key=key,
        http_options=types.HttpOptions(
            timeout=45000, retry_options=types.HttpRetryOptions(attempts=2)
        ),
    )
    model = os.getenv("GEMINI_MODEL")
    if not model:
        choices = [
            m.name.split("/")[-1]
            for m in client.models.list()
            if m.name
            and "flash" in m.name
            and m.name.endswith("flash")
            and "gemini" in m.name
            and "generateContent" in (m.supported_actions or [])
        ]
        if not choices:
            raise ValueError("Set GEMINI_MODEL to an available text model in .env.")
        model = sorted(choices)[-1]
    return client, model


def provider_mode():
    value = os.getenv("LLM_PROVIDER", "local").strip().lower()
    if value not in ("local", "qwen", "gemini"):
        raise ValueError("LLM_PROVIDER must be local, qwen or gemini.")
    return value


def model_label():
    if provider_mode() == "qwen":
        return "Qwen 2.5 · 7B"
    if provider_mode() == "gemini":
        return (
            provider()[1]
            if provider.cache_info().currsize
            else os.getenv("GEMINI_MODEL") or "Gemini Flash"
        )
    return "Local search only"


def generate(task, data, schema):
    # Shared prompts and schemas keep downstream decisions provider-independent.
    if provider_mode() == "local":
        raise ValueError(
            "Local search mode. Configure Qwen or Gemini in .env and restart."
        )
    if provider_mode() == "qwen":
        message = task + "\nDATA\n" + json.dumps(data, ensure_ascii=False)
        for _ in range(2):
            raw = qwen.complete(prompts.SYSTEM, message, schema)
            try:
                return schema.model_validate_json(raw)
            except ValidationError:
                continue
        raise ValueError("Qwen returned invalid JSON twice.")

    try:
        client, model = provider()
        for attempt in range(2):
            response = client.models.generate_content(
                model=model,
                contents=task + "\nDATA\n" + json.dumps(data, ensure_ascii=False),
                config=types.GenerateContentConfig(
                    system_instruction=prompts.SYSTEM,
                    response_mime_type="application/json",
                    response_json_schema=schema.model_json_schema(),
                ),
            )
            try:
                return schema.model_validate_json(response.text or "")
            except ValidationError:
                continue
    except APIError as e:
        raise ValueError(
            f"Gemini error {e.code}. Check key, model, quota or retry later."
        ) from None
    raise ValueError("Model returned invalid structured data twice. Retry.")


def context(rows):
    return {f"S{i}": r["text"] for i, r in enumerate(rows, 1)}


def validate(ids, rows):
    if not set(ids) <= set(context(rows)):
        raise ValueError("Unknown citation rejected. Retry analysis.")
    return list(dict.fromkeys(ids))


def retrieve(store, q, mode):
    start = perf_counter()
    rows = search(store, q, mode)
    return rows, round((perf_counter() - start) * 1000, 2)


def chat(store, q, mode, history):
    history = [str(h)[:500] for h in history[-4:]]
    # A short follow-up ("and the price?") borrows the previous question for retrieval.
    query = q
    if len(history) >= 2 and len(q.split()) <= 8:
        query = q + " " + history[-2][:150]
    rows, ms = retrieve(store, query, mode)
    out = dict(rows=rows, retrieval_ms=ms, sources=[], llm_ms=0)
    if not rows:
        return dict(out, answer="No matches. Try hybrid search.")
    if provider_mode() == "local":
        return dict(
            out,
            answer="Local search only. Open the passages below to review the evidence. Configure Qwen or Gemini for generated answers.",
        )
    t = perf_counter()
    result = generate(
        prompts.QA, dict(question=q, history=history, evidence=context(rows)), Answer
    )
    out.update(
        sources=validate(result.sources, rows),
        llm_ms=round((perf_counter() - t) * 1000),
    )
    return dict(
        out,
        answer=(
            result.answer
            if result.sources
            else "I could not find sufficient evidence in the uploaded documents to answer this question."
        ),
    )


def probe():
    if provider_mode() == "local":
        return "Local retrieval mode. No external model is selected."

    class Check(BaseModel):
        status: Literal["ready"]

    generate("Return status ready.", {}, Check)
    return model_label() + " responded with valid structured JSON."
