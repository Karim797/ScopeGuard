import re
from config import K, TOP, DEPTH


def tokens(text):
    return re.findall(r"[\w]+(?:[.,-]\w+)*", text.casefold())


def fuse(lists, k=K):
    # Rank fusion avoids mixing unrelated cosine and BM25 score scales.
    scores = {}
    for ranking in lists:
        for rank, uid in enumerate(dict.fromkeys(ranking), 1):
            scores[uid] = scores.get(uid, 0) + 1 / (k + rank)
    return sorted(scores, key=scores.get, reverse=True), scores


def search(store, q, mode="hybrid", top=TOP):
    if not store.rows:
        raise ValueError("Load PDFs in Knowledge base first.")
    if mode not in ("semantic", "keyword", "hybrid"):
        raise ValueError("Unknown search mode.")
    depth = min(DEPTH, len(store.rows))
    semantic = keyword = []
    if mode != "keyword":
        # Dense vectors can find paraphrases but may miss exact numbers.
        semantic = store.semantic(q, depth)
    if mode != "semantic":
        # BM25 rewards exact, distinctive terms, but can miss synonyms.
        terms = tokens(q)
        scores = store.bm.get_scores(terms)
        keyword = [
            uid
            for uid, s in sorted(zip(store.rows, scores), key=lambda x: -x[1])
            if s > 0
        ][:depth]
        # Tiny corpora can have nonpositive IDF for every matching word.
        if not keyword:
            keyword = [
                uid
                for uid, row in store.rows.items()
                if set(terms).intersection(tokens(row["text"]))
            ][:depth]
    ranking, scores = fuse([semantic, keyword])

    def rank(items, uid):
        return items.index(uid) + 1 if uid in items else None

    return [
        dict(
            store.rows[uid],
            semantic=rank(semantic, uid),
            keyword=rank(keyword, uid),
            rrf=round(scores[uid], 6) if mode == "hybrid" else None,
        )
        for uid in ranking[:top]
    ]
