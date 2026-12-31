# ScopeGuard AI

A client asks for a second payment gateway. Is it included, and what will it cost?

ScopeGuard searches the project agreement, technical requirements and pricing sheets for the clauses that answer each part of the question. The reviewer can check the source pages before approving changes or sending a draft reply.

[Windows setup in Egyptian Arabic](START_HERE_AR.md) · [How the code works](PROJECT_EXPLAINED.md) · [Retrieval results](retrieval_results.json)

![ScopeGuard with the NovaMart documents indexed](preview.png)

## Try the NovaMart demo

Load the four [sample PDFs](sample_documents) and select **Hybrid search**. Local mode shows the matching passages. Connect Qwen or Gemini for generated responses and cross-document analysis.

| View | What to try | What to verify |
| --- | --- | --- |
| AI assistant | How much does a second payment gateway cost? | The first gateway is included. Each additional gateway costs 3,000 EGP. Check page 2 of both the technical requirements and the pricing sheet. |
| Scope analyzer | Request category filters and a native mobile app in one message. | The catalog includes category filters. The contract excludes native app development. |
| Conflict detector | Compare the proposal with the contract. | The proposal specifies 30 working days for delivery. The contract specifies 45. A reviewer must resolve the discrepancy. |
| Evaluation | Run Compare retrieval. | Compare the ranks of supporting passages across 22 questions. Classification accuracy is a separate test. |

## Windows quick start

1. Extract the entire ZIP to a short writable path such as C:\Projects\ScopeGuard-AI. Install 64-bit Python 3.11 or 3.12 with the Python launcher.
2. Run START_WINDOWS.bat in the extracted folder. It creates a virtual environment, installs packages once and creates a blank .env without overwriting existing credentials. Allow internet access, several GB of disk space and time for PyTorch and the initial Hugging Face model download.
3. Open http://127.0.0.1:5000 and press **Load demo PDFs**. Search and the retrieval benchmark work without Gemini. The first indexing request can take several minutes.
4. For **Qwen on Vast.ai**, follow START_HERE_AR.md. Configure direct SSH in .env, run CONNECT_GPU.bat and restart the app with LLM_PROVIDER=qwen. Use Test connection to verify actual structured generation. No account API token is needed.
5. For **Gemini** set LLM_PROVIDER=gemini. For generated answers, scope review, conflict comparison, email drafts and live classification, get a key from [Google AI Studio](https://aistudio.google.com/apikey). Open .env in VS Code, set GEMINI_API_KEY and restart the server. GEMINI_MODEL can be left empty for automatic Flash selection or set to an exact compatible model ID available to your account. Usage limits and charges depend on your account.
6. Keep the terminal open. Stop with Ctrl+C. Do not share .env or chroma_db.

### Manual PowerShell alternative

~~~powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (!(Test-Path .env)) {Copy-Item .env.example .env}
.\.venv\Scripts\python.exe app.py
~~~

Run the following separately in the project folder after installation.

~~~powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe evaluation.py
~~~

The benchmark expects only the four supplied PDFs already indexed. The UI supports JSON export. To regenerate the fictional PDFs run scripts/generate_demo_pdfs.py with the same interpreter. Rebuilding changes their file hashes. Use a fresh index for regenerated files. Set SG_DB to a new folder before starting to keep existing projects separate.

## Pipeline

~~~mermaid
flowchart TD
  A[PDF pages] --> B[Overlapping chunks]
  B --> C[MiniLM and ChromaDB]
  B --> D[BM25]
  C --> E[Reciprocal rank fusion]
  D --> E
  E --> F[Top five passages]
  F --> G[Qwen or Gemini with Pydantic]
  G --> H[Validated source IDs]
~~~

The local search path stops at the ranked passages. Scope analysis repeats retrieval per requested change. Conflict review scans every indexed chunk in batches and checks exact quotations before comparing facts. The server keeps the latest analysis in memory for drafting. Editing or deleting documents clears it. The browser retains only temporary chat state.

## Evidence and evaluation

The included retrieval_results.json contains actual CPU measurements on the 13-page fictional case. Each of 22 labeled questions has a distinctive reference phrase. A hit requires the phrase in the top five. MRR@5 averages reciprocal first-hit rank, counting misses as zero. Mean retrieval time includes encoding after warm-up and excludes generation.

| Search | Hit@5 | MRR@5 |
|---|---:|---:|
| BM25 | 100% | 0.902 |
| MiniLM | 100% | 0.826 |
| Hybrid | 100% | 0.932 |

This small, authored benchmark tests passage ranking only. It cannot establish general accuracy. The separate live evaluation uses eight changes, reports exact classification accuracy and citation coverage, and requires your key. Unknown citation IDs are rejected. Neither citation presence nor valid IDs establish that a claim follows from a passage.

## Boundaries and troubleshooting

- The Docker image listens on all interfaces and the app has no login. The `X-ScopeGuard` header only blocks simple cross-site requests. Do not expose the container publicly without authentication in front of it.

- Text PDFs only. No OCR. Check skipped pages. Each upload is limited to 20 MB total, 100 pages and 500 chunks per file. Conflict review accepts up to 80 chunks. Larger scans may exceed provider quotas.
- Keep one project per index. No login or separation across tabs. The built-in Flask server is for localhost only. Chroma stores extracted text and vectors on disk. Use fictional or authorized data. The selected provider receives questions, relevant passages, short chat history, or all chunks for a conflict scan. Prompt instructions and validation reduce risk but cannot guarantee correctness. Review every decision and draft.
- Model download issues? Check access to Hugging Face or set EMBED_MODEL to an existing local copy of sentence-transformers/all-MiniLM-L6-v2. Keep the same embedding model for a given index.
- An API error may require an explicit GEMINI_MODEL, quota reset or correct key. Search without a key by setting LLM_PROVIDER=local and restarting. The demo contains no prewritten generated answers.
- Tested on Linux with Python 3.12, CPU MiniLM and Chromium. Windows startup was prepared separately. Neither a paid GPU nor a live Gemini account was used for packaging. Model-dependent unit tests use mocks.


## GPU edition

![Compare the three ranking methods](comparison.png)

Compare evidence runs three searches for one question locally. It highlights the winning hybrid passage wherever it appears in the three shortlists. Click any entry for its original text. Use “What happens when payment fails?” for a live demo. Test connection sends a tiny schema-constrained request without project documents. The header indicates configuration only.

The optional GPU launcher needs a Linux instance with direct root SSH, Bash, nvidia-smi, a compatible NVIDIA driver, Python and internet access. Use a fresh PyTorch instance with no other inference server. It uses an installed vLLM or installs it via uv in a remote virtual environment. The automatic install depends on available wheels and host driver compatibility. Check the terminal for errors. Do not run this script on a shared or unrelated machine.

- [Vast SSH forwarding](https://docs.vast.ai/guides/instances/storage/data-movement)
- [vLLM API](https://docs.vllm.ai/en/stable/serving/online_serving/openai_compatible_server/)
- [Qwen weights](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct)

Qwen uses an 8,192-token total window with a 2,048-token output budget. Prefer the included short demo documents. Large fact lists or long multilingual prompts can exceed this budget. An unreachable Qwen server raises an error. There is no silent fallback to an external provider. End the rental separately in Vast after saving your work.
