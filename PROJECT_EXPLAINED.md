# From a PDF to a reviewed change

## 1. Indexing

Think of RAG as an open-book task. The index locates relevant passages. A language model reads the selected evidence and writes a response. Updating an agreement means replacing indexed text. We do not train or fine-tune model weights. Fine-tuning can change style or behavior, but changing prices and source traceability favor retrieval.

In document_processor.py, digest identifies duplicate bytes even after a rename. extract reads each page with PyMuPDF, flattens whitespace and uses the embedding tokenizer to estimate passage lengths. A 200-token target gives headroom under MiniLM's 256-token limit. Up to 30 overlapping tokens can preserve a condition spanning a split. It can also repeat evidence and increase storage. The sample pages are short enough for one chunk each. A long page produces several. No chunk overlaps the next page. The ID joins file hash, page and local chunk index. Page metadata uses PDF order starting at one.

## 2. Embedding and persistence

vector_store.encoder loads MiniLM once per process. The transformer produces contextual token representations, which the model pools into a 384-number sentence embedding. embed normalizes each vector. Cosine similarity is the dot product divided by both vector lengths. For normalized [1,0] and [0.8,0.6], similarity is 0.8. Cosine distance is 0.2. Store.semantic asks Chroma for the nearest vectors. Store.add upserts records. Store.reload rebuilds the in-memory lexical index from persistent records after startup or mutation. Store.delete removes matching IDs. No separate database server runs.

## 3. Ranking

retriever.tokens keeps terms such as 3,000 together. BM25 emphasizes rare query words with diminishing returns for repetition and a correction for document length. It can miss synonyms. In a tiny corpus, nonpositive scores can suppress exact matches, so search falls back to lexical matches if the entire positive list is empty. Semantic retrieval can match paraphrases but overlook an exact number.

search gets up to ten candidates per enabled method. fuse combines their one-based ranks. A clause second in dense search and first in BM25 earns 1/62 + 1/61, about 0.03252. A passage first in just one earns about 0.01639. A missing rank contributes zero. These are ranking scores, never probabilities. Five passages reach the prompt. In single-method mode the same ordering is preserved.

## 4. Walkthrough

Ask “How much does another payment gateway cost?” The lexical search can match gateway. MiniLM connects another provider to an additional gateway. In the observed browser run, Pricing_and_Addons.pdf page 2 ranked first. The text says each additional gateway costs 3,000 EGP. context assigns S1 to that passage for this request only. In local mode the browser displays the ranked passages directly.

In Gemini mode, provider opens a Gemini client. generate sends the system rules from prompts.py, the question, recent history and evidence as JSON data. Gemini generates a structured answer token by token. Pydantic checks the schema. validate rejects source keys outside the current evidence. Python maps S1 back to the filename and page. An expected answer is “Each extra gateway costs 3,000 EGP.” A genuine citation can still be misinterpreted. Read the passage before accepting the conclusion. History helps with short follow-ups but can introduce irrelevant terms.

## 5. Multi-step generation

scope_analyzer.analyze requests a list of changes, then classify retrieves evidence separately for each. One combined search could let payment clauses crowd out dashboard clauses. Inclusion requires support. Exclusion requires an explicit limit or exclusion. Partial coverage needs both a supported and unsupported component with evidence. Missing or inconsistent evidence calls for clarification. Prices in the optional catalog do not imply inclusion. email uses the reviewed analysis to draft an editable response. Risk is a qualitative model judgment.

conflict_detector.scan checks all passages in batches of ten. Only exact quoted substrings with valid keys proceed. The comparison stage groups related facts in its prompt input and proposes conflicting pairs. Python requires two different file IDs. A changed start condition might explain different dates, so the reviewer checks both. Extracted facts may be incomplete.

## 6. Serving and evaluation

config.py loads environment settings. app.py serves HTML and handles POST requests under /api. The browser sends JSON or multipart files. Flask dispatches the Python functions and returns JSON. A lock serializes access to one workspace. The latest analysis is held in memory. static/script.js renders safe text and basic bold formatting. No credentials are needed in JavaScript.

evaluation.py defines questions and reference phrases. For first-hit ranks 1, 2 and miss, Hit@5 is 2/3 and MRR@5 is (1 + 0.5 + 0)/3 = 0.5. The live classifier uses exact label matches divided by eight. Citation coverage counts cases with a citation. Invalid IDs fail validation. A stronger follow-up study would independently label unseen projects and have reviewers judge whether the sources support each claim.


## 7. What changed for Qwen?

The retrieval pipeline still runs on the laptop. The function generate in rag_pipeline.py reads LLM_PROVIDER. In qwen mode, qwen.complete sends the same instructions and evidence as a chat request through localhost. SSH forwards the local port to a private vLLM service on the GPU instance. vLLM runs pretrained Qwen weights and constrains the result with the JSON schema from Pydantic. The laptop checks the returned JSON and citation IDs. We run inference without training. In local mode, there is no network call for generation. In gemini mode the Gemini SDK handles generation.

Read only retriever.search, rag_pipeline.chat, qwen.complete and scope_analyzer.classify for the first walkthrough. Installation, SSH and UI code can wait.
