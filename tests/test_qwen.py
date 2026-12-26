"""Exercise a real loopback HTTP transport with synthetic responses and no paid calls."""

import json
from threading import Thread
from http.server import BaseHTTPRequestHandler, HTTPServer
import pytest
import qwen
from rag_pipeline import Answer, generate, probe


@pytest.fixture
def endpoint(monkeypatch):
    requests = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            if self.headers.get("Authorization") != "Bearer test-token":
                self.send_error(401)
                return
            assert self.path == "/v1/chat/completions"
            payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            requests.append(payload)
            name = payload["response_format"]["json_schema"]["name"]
            content = (
                {"status": "ready"}
                if name == "Check"
                else {"answer": "test", "sources": ["S1"]}
            )
            self.send_response(200)
            self.end_headers()
            self.wfile.write(
                json.dumps(
                    {"choices": [{"message": {"content": json.dumps(content)}}]}
                ).encode()
            )

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        monkeypatch.setenv("LLM_PROVIDER", "qwen")
        monkeypatch.setenv("VLLM_PORT", str(server.server_port))
        monkeypatch.setenv("VLLM_API_KEY", "test-token")
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            yield requests
        finally:
            server.shutdown()
            worker.join()


def test_transport(endpoint):
    assert "valid structured" in probe()
    assert generate("Answer", {}, Answer).sources == ["S1"]
    assert endpoint[-1]["model"] == qwen.MODEL_ID
    assert endpoint[-1]["response_format"]["type"] == "json_schema"


def test_denied(endpoint, monkeypatch):
    monkeypatch.setenv("VLLM_API_KEY", "other")
    with pytest.raises(ValueError, match="401"):
        probe()


def test_local(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "local")
    assert "Local" in probe()


def test_retry(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "qwen")
    responses = iter(["bad json", '{"answer":"ok","sources":[]}'])
    monkeypatch.setattr(qwen, "complete", lambda *args: next(responses))
    assert generate("Question", {}, Answer).answer == "ok"


def test_ssh_setup(monkeypatch, tmp_path):
    import connect_gpu
    from types import SimpleNamespace

    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "serve_qwen.sh").write_text("echo ready")
    (tmp_path / ".env").write_text("VLLM_API_KEY=\n")
    monkeypatch.setattr(connect_gpu, "ROOT", tmp_path)
    monkeypatch.setenv("VAST_SSH_HOST", "203.0.113.5")
    monkeypatch.setenv("VAST_SSH_PORT", "12345")
    monkeypatch.setenv("VLLM_PORT", "18000")
    monkeypatch.setenv("VLLM_API_KEY", "")
    monkeypatch.setattr(connect_gpu.shutil, "which", lambda _: "ssh")

    def dry_run(args, input):
        key = (tmp_path / ".env").read_text().strip().split("=")[1]
        assert len(key) == 64 and key.encode() in input and key not in str(args)
        assert "127.0.0.1:18000:127.0.0.1:18000" in args
        assert "root@203.0.113.5" in args
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(connect_gpu.subprocess, "run", dry_run)
    with pytest.raises(SystemExit) as status:
        connect_gpu.main()
    assert status.value.code == 0
