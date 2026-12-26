from config import ROOT, MODEL
import os
import hmac
import qwen
from threading import RLock
from time import perf_counter
from flask import Flask, request, render_template, jsonify
from werkzeug.exceptions import HTTPException
from vector_store import Store
from rag_pipeline import chat, probe, model_label, provider_mode
from retriever import search
from scope_analyzer import analyze, email
from conflict_detector import scan
from evaluation import evaluate

def check_startup():
    qwen.base_url()
    host = os.getenv("HOST", "127.0.0.1").strip().lower()
    # A WSGI server can bind independently of HOST. Treat imported apps as public.
    public = (
        __name__ != "__main__"
        or host not in {"localhost", "127.0.0.1", "::1"}
        or bool(os.getenv("RAILWAY_ENVIRONMENT_ID") or os.getenv("RAILWAY_PUBLIC_DOMAIN"))
    )
    password = os.getenv("SG_PASSWORD", "")
    if password and not password.strip():
        raise RuntimeError("SG_PASSWORD cannot be whitespace.")
    if public and provider_mode() != "local" and not password:
        raise RuntimeError("Set SG_PASSWORD before serving a model publicly.")
    return password


PASSWORD = check_startup()
app = Flask(__name__)
app.config.update(
    MAX_CONTENT_LENGTH=20 * 1024 * 1024, TRUSTED_HOSTS=(os.getenv("SG_TRUSTED_HOSTS", "").split(",") if os.getenv("SG_TRUSTED_HOSTS") else None)
)
store = Store()
lock = RLock()
last = []


@app.before_request
def require_password():
    if not PASSWORD:
        return
    auth = request.authorization
    if auth and auth.type == "basic" and hmac.compare_digest(
        (auth.password or "").encode("utf-8"), PASSWORD.encode("utf-8")
    ):
        return
    return "Authentication required", 401, {
        "WWW-Authenticate": 'Basic realm="ScopeGuard", charset="UTF-8"'
    }


@app.get("/")
def home():
    return render_template("index.html")


@app.errorhandler(Exception)
def handle(e):
    if isinstance(e, HTTPException):
        return jsonify(error=e.description), e.code
    if isinstance(e, ValueError):
        return jsonify(error=str(e)[:250]), 400
    print("Operation failed:", type(e).__name__)
    return (
        jsonify(
            error="Operation failed. Check dependencies, model download, network or provider settings."
        ),
        500,
    )


@app.post("/api/<action>")
def api(action):
    global last
    if request.headers.get("X-ScopeGuard") != "local":
        return jsonify(error="Local interface required"), 403
    d = request.get_json(silent=True) or {}
    if not isinstance(d, dict):
        raise ValueError("Send a JSON object.")
    if not isinstance(d.get("history", []), list):
        raise ValueError("History must be a list.")
    q = str(d.get("q", "")).strip()
    if action in ("chat", "analyze", "compare") and not 0 < len(q) <= 3000:
        raise ValueError("Enter up to 3,000 characters.")
    with lock:
        start = perf_counter()
        result = None
        if action in ("demo", "upload", "delete"):
            last = []
            if action == "delete":
                store.delete(d.get("doc"))
            else:
                files = (
                    [
                        (p.read_bytes(), p.name)
                        for p in sorted((ROOT / "sample_documents").glob("*.pdf"))
                    ]
                    if action == "demo"
                    else [
                        (f.read(), f.filename) for f in request.files.getlist("files")
                    ]
                )
                if not files:
                    raise ValueError("Select files first.")
                result = []
                for data, name in files:
                    try:
                        result.append(
                            name
                            + (
                                " indexed"
                                if store.add(data, name)
                                else " already indexed"
                            )
                        )
                    except ValueError as exc:
                        result.append(name + " — " + str(exc))
        elif action == "probe":
            result = probe()
        elif action == "compare":
            result = {
                method: search(store, q, method, top=3)
                for method in ("keyword", "semantic", "hybrid")
            }
        elif action == "chat":
            result = chat(store, q, d.get("mode", "hybrid"), d.get("history", []))
        elif action == "analyze":
            if not store.rows:
                raise ValueError("Load PDFs first.")
            last = []
            last = analyze(store, q)
            result = last
        elif action == "email":
            result = email(last, d.get("tone"))
        elif action == "scan":
            result = scan(store)
        elif action == "evaluate":
            result = evaluate(store, d.get("live", False))
        elif action != "status":
            raise ValueError("Unknown action.")
        return jsonify(
            result=result,
            docs=store.docs,
            chunks=len(store.rows),
            ms=round((perf_counter() - start) * 1000),
            embedding=MODEL.split("/")[-1],
            model=model_label(),
        )


if __name__ == "__main__":
    print("Open http://127.0.0.1:5000")
    app.run(host=os.getenv("HOST", "127.0.0.1"), port=int(os.getenv("PORT", "5000")), debug=False)
