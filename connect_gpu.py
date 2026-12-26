"""Start one remote inference process through the user's existing OpenSSH client."""

import os, re, secrets, subprocess, shutil
from pathlib import Path
from dotenv import set_key
from config import ROOT
from qwen import MODEL_ID, port


def main():
    host = os.getenv("VAST_SSH_HOST", "").strip()
    ssh_port = os.getenv("VAST_SSH_PORT", "").strip()
    if (
        not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9.-]*", host)
        or not ssh_port.isdigit()
        or not 1 <= int(ssh_port) <= 65535
    ):
        raise SystemExit(
            "Fill VAST_SSH_HOST (no root@) and VAST_SSH_PORT in .env first."
        )
    if not shutil.which("ssh"):
        raise SystemExit("Install Windows OpenSSH Client first.")
    key = os.getenv("VLLM_API_KEY", "").strip()
    if not key:
        key = secrets.token_hex(32)
        set_key(str(ROOT / ".env"), "VLLM_API_KEY", key, quote_mode="never")
    if not re.fullmatch(r"[A-Za-z0-9_-]{24,128}", key):
        raise SystemExit(
            "Leave VLLM_API_KEY blank for automatic setup or use a long alphanumeric token."
        )
    args = [
        "ssh",
        "-T",
        "-o",
        "ExitOnForwardFailure=yes",
        "-o",
        "ServerAliveInterval=30",
        "-L",
        f"127.0.0.1:{port()}:127.0.0.1:18000",
        "-p",
        ssh_port,
    ]
    identity = os.getenv("VAST_SSH_KEY", "").strip()
    if identity:
        args.extend(["-i", str(Path(identity).expanduser())])
    args.extend(["root@" + host, "bash -s"])
    script = (ROOT / "scripts" / "serve_qwen.sh").read_text(encoding="utf8")
    # Send the fresh service token over SSH stdin, never as a command-line argument.
    prefix = f"export VLLM_API_KEY={key}\nexport SG_MODEL={MODEL_ID}\n"
    print(
        "Keep this terminal open. Wait for application startup, then restart ScopeGuard.",
        flush=True,
    )
    raise SystemExit(subprocess.run(args, input=(prefix + script).encode()).returncode)


if __name__ == "__main__":
    main()
