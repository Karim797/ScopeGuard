from pydantic import BaseModel
from rag_pipeline import context, generate


class Fact(BaseModel):
    topic: str
    source: str
    quote: str


class Facts(BaseModel):
    facts: list[Fact]


class Pair(BaseModel):
    left: str
    right: str
    topic: str
    explanation: str
    severity: str
    action: str


class Conflicts(BaseModel):
    conflicts: list[Pair]


def scan(store):
    if len(store.docs) < 2 or len(store.rows) > 80:
        raise ValueError(
            "Scan needs at least two PDFs and supports up to 80 chunks per run."
        )
    rows = list(store.rows.values())
    facts = {}
    for start in range(0, len(rows), 10):
        batch = rows[start : start + 10]
        evidence = context(batch)
        result = generate(
            "Extract short verbatim clauses on delivery, fees, support, revisions, payments, inclusions and exclusions. Preserve conditions and numbers. One source key per fact.",
            evidence,
            Facts,
        )
        for f in result.facts:
            if (
                f.source in evidence
                and f.quote.strip()
                and f.quote in evidence[f.source]
            ):
                row = batch[int(f.source[1:]) - 1]
                facts[f"F{len(facts)+1}"] = dict(
                    topic=f.topic, quote=f.quote, doc=row["doc"], row=row
                )
    if len({f["doc"] for f in facts.values()}) < 2:
        raise ValueError("Too few verifiable quotations to compare the files.")
    ordered = sorted(facts, key=lambda k: facts[k]["topic"])
    pairs = generate(
        "Find incompatible terms across different documents only. Compare like conditions. Do not confuse add-ons with base scope. Use F keys for left and right. Recommend clarification, never decide precedence.",
        {k: {a: facts[k][a] for a in ("topic", "quote", "doc")} for k in ordered},
        Conflicts,
    )
    output = []
    for item in pairs.conflicts:
        a, b = facts.get(item.left), facts.get(item.right)
        if a and b and a["doc"] != b["doc"]:
            output.append(
                dict(
                    **item.model_dump(),
                    rows=[dict(f["row"], text=f["quote"]) for f in (a, b)],
                )
            )
    return output
