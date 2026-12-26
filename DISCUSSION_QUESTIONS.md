# 34 viva questions with short answers

1. **What is scope creep?** Expansion beyond agreed deliverables without a corresponding agreement on time, cost or scope.
2. **What is original here?** The system decomposes client requests and checks each against project evidence before drafting a response.
3. **Did you train an LLM?** No. I integrated pretrained MiniLM and configurable Qwen or Gemini with retrieval and validation.
4. **What is RAG?** Retrieval supplies relevant external text to a generator at inference time.
5. **Why avoid fine-tuning for contracts?** Changing clauses can be reindexed and traced to pages without updating weights.
6. **Why split documents?** Each vector represents a focused passage within the encoder limit.
7. **Why overlap?** It reduces lost context at boundaries while increasing duplication.
8. **What is a token?** A tokenizer unit, sometimes just part of a word.
9. **What is an embedding?** A learned numerical representation of text meaning.
10. **Why MiniLM?** Compact English embeddings and practical CPU inference.
11. **Why Chroma?** Persistent nearest-neighbor retrieval plus text and source metadata.
12. **What does cosine measure?** Alignment of vector directions.
13. **What is BM25?** A lexical ranking method accounting for rarity, term repetition and passage length.
14. **When can lexical search win?** Queries containing distinctive codes or exact contract wording.
15. **Why combine two rankers?** Their failure modes differ.
16. **Why RRF?** It combines rank positions without treating the raw scores as comparable.
17. **What does k=60 do?** It smooths rank differences. It is a configurable heuristic.
18. **Why top five?** A manageable context budget. Tune it on held-out cases.
19. **How are sources assigned?** Python attaches short IDs to retrieved chunks and resolves returned IDs.
20. **Can valid citations still be misleading?** Yes. A real clause may be unrelated or interpreted incorrectly.
21. **Why Pydantic?** It checks required fields, data types and allowed labels.
22. **Why independent retrieval?** Every change gets a separate evidence budget.
23. **Is a missing feature excluded?** Missing evidence is unclear unless a specific exclusion or limit applies.
24. **How do you detect conflict?** Extract verified quotes, compare conditions and require different files.
25. **How is prompt injection addressed?** Treat evidence as untrusted, isolate instructions, constrain output and give the model no action tools. Residual risk remains.
26. **What leaves the laptop?** With generation enabled, prompts and relevant text, including batches of all passages during conflict scans.
27. **What does Hit@5 measure?** The fraction of questions with reference evidence in the first five results.
28. **How does MRR differ?** It rewards earlier first hits. A rank-two match contributes 0.5.
29. **Why avoid claiming 100% answer accuracy?** Retrieval hits on a small authored dataset do not test generated answers or generalization.
30. **What would you improve next?** Evaluate unseen agreements, add OCR and test multilingual encoders with Arabic evidence.

31. **Why use a rented GPU?** Qwen has about 7.61 billion parameters. Half-precision weights take roughly 15.2 GB before buffers and the attention cache. A 24 GB card gives room for a short single-user request.
32. **What is vLLM?** A model-serving engine that accepts the chat request and runs inference on the GPU.
33. **Why an SSH tunnel?** The model can listen on the remote loopback interface and the laptop can access it through an encrypted connection without publishing the inference port.
34. **Why compare retrieval before generation?** It separates a missing clause from a model that misread a retrieved clause.
