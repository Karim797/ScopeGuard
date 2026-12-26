from time import perf_counter
import prompts
from rag_pipeline import Features, Change, generate, retrieve, context, validate
from pydantic import BaseModel


def classify(store, feature):
    rows, ms = retrieve(store, feature, "hybrid")
    t = perf_counter()
    result = generate(
        prompts.CLASSIFY, dict(request=feature, evidence=context(rows)), Change
    )
    result.feature = feature
    result.sources = validate(result.sources, rows)
    if not result.sources:
        result.classification = "UNCLEAR"
        result.reason = "Insufficient evidence."
        result.action = "Ask the client for clarification."
    return dict(
        **result.model_dump(),
        rows=rows,
        retrieval_ms=ms,
        llm_ms=round((perf_counter() - t) * 1000)
    )


def analyze(store, message):
    features = generate(
        "Extract distinct requested features. Keep counts and qualifiers. Return one item per change.",
        message,
        Features,
    )
    if not 1 <= len(features.items) <= 8:
        raise ValueError("Please submit between one and eight changes.")
    return [classify(store, f) for f in features.items]


class Email(BaseModel):
    draft: str


def email(results, tone):
    if tone not in ["Professional", "Friendly", "Formal", "Assertive"] or not results:
        raise ValueError("Analyze a request first.")
    data = [{k: v for k, v in item.items() if k != "rows"} for item in results]
    return generate(
        "Write an editable "
        + tone
        + " client email explaining approved scope, extras, unclear points and next steps. No new commitments. Omit citation codes.",
        data,
        Email,
    ).draft
