from config import DB, MODEL
import chromadb
from functools import lru_cache
from document_processor import digest, extract
from retriever import tokens
from rank_bm25 import BM25Okapi


@lru_cache(maxsize=1)
def encoder():
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(MODEL, device="cpu")


def embed(texts):
    # One normalized vector per passage. Cosine similarity measures direction.
    return (
        encoder()
        .encode(texts, normalize_embeddings=True, show_progress_bar=False)
        .tolist()
    )


class Store:
    def __init__(self, path=DB):
        self.client = chromadb.PersistentClient(path=str(path))
        self.index = self.client.get_or_create_collection(
            "scopeguard", embedding_function=None, metadata={"hnsw:space": "cosine"}
        )
        self.reload()

    def reload(self):
        data = self.index.get(include=["documents", "metadatas"])
        self.rows = {
            uid: dict(id=uid, text=txt, **meta)
            for uid, txt, meta in sorted(
                zip(data["ids"], data["documents"], data["metadatas"])
            )
        }
        self.docs = {}
        for row in self.rows.values():
            self.docs.setdefault(
                row["doc"],
                dict(
                    name=row["name"],
                    pages=row["pages"],
                    skipped=row["skipped"],
                    chunks=0,
                ),
            )["chunks"] += 1
        corpus = [tokens(row["text"]) or ["_"] for row in self.rows.values()]
        self.bm = BM25Okapi(corpus) if corpus else None

    def add(self, data, name):
        if digest(data) in self.docs:
            return False
        ids, texts, metadata = zip(*extract(data, name, encoder()))
        self.index.upsert(
            ids=list(ids),
            documents=list(texts),
            metadatas=list(metadata),
            embeddings=embed(list(texts)),
        )
        self.reload()
        return True

    def delete(self, doc):
        if doc == "all":
            if self.rows:
                self.index.delete(ids=list(self.rows))
        elif doc in self.docs:
            self.index.delete(where={"doc": doc})
        else:
            raise ValueError("Unknown file.")
        self.reload()

    def semantic(self, q, n):
        return self.index.query(
            query_embeddings=embed([q]), n_results=n, include=["distances"]
        )["ids"][0]
