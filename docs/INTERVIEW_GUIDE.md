# Explaining the project in an interview

## A short explanation

I built AI Himanshu as a professional portfolio with cited Q&A. The private companion uses FastAPI, SQLite FTS5/BM25, and local Ollama inference. The public version runs on a Cloudflare Worker with curated public summaries and Workers AI. I separated credential-status lookups from generative answers, kept source excerpts visible, and built regression checks for project boundaries, audience filtering, stale evidence, failed inference, and chat draft preservation.

## Technical discussion prompts

| Question | Evidence in this repository |
| --- | --- |
| How do you stop unrelated project details entering an answer? | Topic metadata and aliases in `himanshu/store.py`; named-project regressions in `tests/test_scoped_retrieval.py`; public alias filtering in `cloudflare/src/worker.js`. |
| Why use deterministic status lookup? | `himanshu/credential_status.py` and its source-fingerprint tests; explicit categories prevent recommendations becoming claimed credentials. |
| How do local and hosted execution differ? | Separate rows in the README and separate request paths in `docs/ARCHITECTURE.md`. The hosted model/retriever does not promise local answer parity. |
| How do you keep private context out of the website? | Server audience filters and private route gating locally; a separate allowlisted Cloudflare build with no database or owner endpoints. |
| What was the chat bug? | `static/chat-state.js` captures and clears at submission. A newer draft is preserved while an answer is pending or an older request fails. |
| What have you actually evaluated? | Automated mocked-model behavior, offline synthetic retrieval checks, visual PDF/UI checks from development, and a user-run live deployment check. There is no independently labeled production answer-quality benchmark. |
| What would you improve next? | Build a held-out professional-question evaluation, measure citation support and abstention, inspect retrieval misses, then compare embeddings/reranking against the lexical baseline. |

## Resume wording

Built and deployed a source-grounded AI portfolio with a FastAPI/SQLite local companion, Cloudflare-hosted public inference, cited project Q&A, and reviewed credential-status responses.

A stronger future result needs measured evidence. Do not reuse UXLens's 80%/90% academic retrieval figures as this project's performance, or present passing mocked tests as a model accuracy score.
