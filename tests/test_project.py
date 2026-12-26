import os

os.environ["LLM_PROVIDER"] = "local"
import io
from tempfile import TemporaryDirectory

sandbox = TemporaryDirectory(ignore_cleanup_errors=True)
os.environ["SG_DB"] = sandbox.name
os.environ["GEMINI_API_KEY"] = ""
import pytest
import app
from config import ROOT
from retriever import fuse, search
from vector_store import Store
from rag_pipeline import Change, validate, provider
from pydantic import ValidationError
from evaluation import evaluate
import scope_analyzer as scope
import conflict_detector as conflict


@pytest.fixture(scope="module")
def store():
    for path in (ROOT / "sample_documents").glob("*.pdf"):
        app.store.add(path.read_bytes(), path.name)
    return app.store


def test_rrf():
    ranking, scores = fuse([["a", "b"], ["b", "c"]])
    assert ranking[0] == "b" and scores["b"] == 1 / 62 + 1 / 61


def test_citation():
    with pytest.raises(ValueError):
        validate(["S4"], [{"text": "one"}])


def test_invalid_change():
    with pytest.raises(ValidationError):
        Change.model_validate(dict(classification="YES"))


def test_missing_key():
    with pytest.raises(ValueError, match="GEMINI_API_KEY"):
        provider()


def test_metadata(store):
    assert len(store.docs) == 4
    assert all(
        row["page"] >= 1 and row["page"] <= row["pages"] for row in store.rows.values()
    )


def test_persistent(store):
    assert Store().docs == store.docs


def test_duplicate(store):
    f = next((ROOT / "sample_documents").glob("*.pdf"))
    assert not store.add(f.read_bytes(), "renamed.pdf")


@pytest.mark.parametrize("mode", ["semantic", "keyword", "hybrid"])
def test_retrieval(store, mode):
    assert any(
        "3,000" in row["text"]
        for row in search(store, "additional payment gateway", mode)
    )


def test_benchmark(store):
    assert len(evaluate(store)[0]["tests"]) == 22


def test_routes(store):
    c = app.app.test_client()
    assert c.get("/").status_code == 200
    assert c.post("/api/delete", json={"doc": "all"}).status_code == 403
    h = {"X-ScopeGuard": "local"}
    r = c.post("/api/chat", json={"q": "payment"}, headers=h)
    assert r.json["result"]["rows"]
    assert c.post("/api/analyze", json={"q": "dashboard"}, headers=h).status_code == 400


def test_mock_change(store, monkeypatch):
    def fake(task, data, schema):
        if schema == scope.Features:
            return schema(items=["basic dashboard"])
        if schema == scope.Email:
            return schema(draft="Hello")
        return schema(
            feature="basic dashboard",
            classification="IN_SCOPE",
            reason="included",
            sources=["S1"],
            risk="LOW",
            action="Confirm",
        )

    monkeypatch.setattr(scope, "generate", fake)
    results = scope.analyze(store, "basic dashboard")
    assert results[0]["classification"] == "IN_SCOPE"
    assert scope.email(results, "Formal") == "Hello"


def test_mock_conflict(store, monkeypatch):
    def fake(task, data, schema):
        if schema == conflict.Facts:
            return schema(
                facts=[
                    dict(source=k, topic="timeline", quote=phrase)
                    for k, v in data.items()
                    for phrase in ("30 working days", "45 working days")
                    if phrase in v
                ]
            )
        return schema(
            conflicts=[
                dict(
                    left="F1",
                    right="F2",
                    topic="timeline",
                    severity="high",
                    action="ask",
                    explanation="dates differ",
                )
            ]
        )

    monkeypatch.setattr(conflict, "generate", fake)
    assert len(conflict.scan(store)) == 1


def test_delete_and_restore(store):
    doc = next(iter(store.docs))
    f = ROOT / "sample_documents" / store.docs[doc]["name"]
    store.delete(doc)
    assert all(row["doc"] != doc for row in store.rows.values())
    assert store.bm.corpus_size == len(store.rows)
    c = app.app.test_client()
    r = c.post(
        "/api/upload",
        headers={"X-ScopeGuard": "local"},
        data={"files": (io.BytesIO(f.read_bytes()), f.name)},
    )
    assert doc in r.json["docs"]


def test_comparison(store):
    c = app.app.test_client()
    r = c.post(
        "/api/compare", json={"q": "extra gateway"}, headers={"X-ScopeGuard": "local"}
    )
    assert set(r.json["result"]) == {"keyword", "semantic", "hybrid"}
    assert r.json["result"]["hybrid"][0]["rrf"] > 0


@pytest.mark.parametrize("body", [["not", "an", "object"], {"q": "hi", "history": 5}])
def test_bad_body(body):
    r = app.app.test_client().post(
        "/api/chat", json=body, headers={"X-ScopeGuard": "local"}
    )
    assert r.status_code == 400


def test_password_protection(monkeypatch):
    import secrets

    password = secrets.token_urlsafe()
    monkeypatch.setenv("SG_PASSWORD", password)
    monkeypatch.setattr(app, "PASSWORD", app.check_startup())
    client = app.app.test_client()
    denied = client.get("/")
    assert denied.status_code == 401
    assert denied.headers["WWW-Authenticate"].startswith("Basic ")
    assert client.get("/", auth=("user", "wrong")).status_code == 401
    assert client.get("/", auth=("user", password)).status_code == 200
    headers = {"X-ScopeGuard": "local"}
    assert client.post("/api/status", headers=headers).status_code == 401
    assert client.post("/api/status", headers=headers, auth=("user", password)).status_code == 200


@pytest.mark.parametrize("provider", ["qwen", "gemini"])
def test_wsgi_requires_password(monkeypatch, provider):
    monkeypatch.setenv("LLM_PROVIDER", provider)
    monkeypatch.delenv("SG_PASSWORD", raising=False)
    monkeypatch.delenv("HOST", raising=False)
    with pytest.raises(RuntimeError, match="SG_PASSWORD"):
        app.check_startup()


def test_vllm_https(monkeypatch):
    monkeypatch.setenv("VLLM_BASE_URL", "http://example.org/v1")
    with pytest.raises(ValueError, match="https://"):
        app.check_startup()
    monkeypatch.setenv("VLLM_BASE_URL", "https://example.org/v1/")
    assert app.qwen.base_url() == "https://example.org/v1"
