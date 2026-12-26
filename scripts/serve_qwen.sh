#!/usr/bin/env bash
set -eu
: "${VLLM_API_KEY:?Use connect_gpu.py}"
: "${SG_MODEL:?Missing model}"
nvidia-smi --query-gpu=name,memory.free --format=csv
if ! command -v vllm >/dev/null; then
  echo "Installing vLLM in a separate environment on this rented GPU."
  command -v uv >/dev/null || python3 -m pip install uv
  export PATH="$HOME/.local/bin:$PATH"
  test -x "$HOME/sg-env/bin/python" || uv venv --python 3.11 "$HOME/sg-env"
  . "$HOME/sg-env/bin/activate"
  command -v vllm >/dev/null || uv pip install 'vllm>=0.11,<1' --torch-backend=auto
fi
exec vllm serve "$SG_MODEL" --host 127.0.0.1 --port 18000 --dtype half --max-model-len 8192 --max-num-seqs 1 --gpu-memory-utilization 0.90 --enforce-eager
