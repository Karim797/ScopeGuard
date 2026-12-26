from time import perf_counter
from retriever import search
from config import ROOT
from document_processor import digest

# Each label identifies a specific clause, not just the correct filename.
CASES = [
    ("What is the total project cost?", "50,000 EGP"),
    ("When is the final installment payable?", "30% at handover"),
    ("Who supplies product photos?", "approved photographs"),
    ("How many working days does the proposal allow?", "30 working days"),
    ("What is the contractual delivery deadline?", "45 working days"),
    ("How long is post-launch support in the proposal?", "60 days"),
    ("Contract maintenance period", "30 days from production"),
    ("How many design revisions are included?", "Two design revisions"),
    ("How much does another round of feedback cost?", "1,500 EGP"),
    ("WhatsApp chatbot price", "9,000 EGP"),
    ("Cost of another payment provider", "3,000 EGP"),
    ("Can we build a native mobile application?", "native mobile application"),
    ("Who has permission to update fulfillment?", "Store managers"),
    ("Does the catalog offer category filters?", "category filters"),
    ("What happens when payment fails?", "Failed payments"),
    ("Do customers need an account to browse?", "before signing in"),
    ("Which checkout options are included?", "Cash on delivery"),
    ("What if inventory runs out?", "out-of-stock"),
    ("What tests are needed for an extra gateway?", "retry test"),
    ("Does the dashboard support forecasts?", "sales forecasting"),
    ("Where do we report defects?", "support inbox"),
    ("Who pays platform usage fees?", "Platform usage fees"),
]
LABELS = [
    ("Basic admin dashboard", "IN_SCOPE"),
    ("A second payment gateway", "OUT_OF_SCOPE"),
    ("A native mobile application", "OUT_OF_SCOPE"),
    ("Cash on delivery", "IN_SCOPE"),
    (
        "An admin dashboard including both order tracking and advanced analytics",
        "PARTIALLY_COVERED",
    ),
    ("Loyalty points for returning buyers", "UNCLEAR"),
    ("Spanish translation", "UNCLEAR"),
    ("WhatsApp chatbot", "OUT_OF_SCOPE"),
]


def evaluate(store, live=False):
    if set(store.docs) != {
        digest(p.read_bytes()) for p in (ROOT / "sample_documents").glob("*.pdf")
    }:
        raise ValueError(
            "Use the four demo PDFs alone for comparable results. Your files were left unchanged."
        )
    if live:
        from scope_analyzer import classify

        tests = []
        for q, label in LABELS:
            out = classify(store, q)
            tests.append(
                dict(
                    question=q,
                    expected=label,
                    actual=out["classification"],
                    cited=bool(out["sources"]),
                    sources=out["sources"],
                )
            )
        return dict(
            tests=tests,
            accuracy=sum(t["expected"] == t["actual"] for t in tests) / len(tests),
            citation_coverage=sum(t["cited"] for t in tests) / len(tests),
        )
    search(store, "warm up")
    results = []
    for mode in ("keyword", "semantic", "hybrid"):
        tests = []
        for q, needle in CASES:
            start = perf_counter()
            rows = search(store, q, mode)
            ms = (perf_counter() - start) * 1000
            rank = next(
                (
                    i
                    for i, r in enumerate(rows, 1)
                    if needle.lower() in r["text"].lower()
                ),
                0,
            )
            tests.append(dict(question=q, evidence=needle, rank=rank, ms=round(ms, 2)))
        n = len(tests)
        results.append(
            dict(
                mode=mode,
                hit=sum(t["rank"] > 0 for t in tests) / n,
                mrr=sum(1 / t["rank"] for t in tests if t["rank"]) / n,
                ms=sum(t["ms"] for t in tests) / n,
                tests=tests,
            )
        )
    return results


if __name__ == "__main__":
    import json
    from vector_store import Store

    print(json.dumps(evaluate(Store()), indent=2))
