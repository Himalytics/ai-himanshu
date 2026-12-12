# AI Himanshu

**A deployed, source-grounded AI portfolio built by Himanshu Jadaun.**

[Live portfolio](https://ai-himanshu.himalytics.workers.dev) · [Resume](static/Himanshu_Jadaun_Resume.pdf) · [Architecture](docs/ARCHITECTURE.md) · [Engineering decisions](docs/DECISIONS.md) · [Validation](docs/VALIDATION.md)

AI Himanshu lets recruiters explore my experience, projects, and technical decisions through a resume, a project catalog, and cited conversational answers. Its public application runs on Cloudflare Workers and Workers AI. A Python/FastAPI companion supports local Ollama inference and a separate owner workspace for reviewing source material.

The project emphasizes evidence and operating boundaries: project-specific retrieval, explicit credential categories, visible source excerpts, an honest evidence fallback, and a private editing surface that the public deployment does not contain. It uses retrieval and prompting; it does not fine-tune a model or reproduce a human identity.

![AI Himanshu portfolio interface](docs/images/portfolio.png)

[Interactive UI review and screenshots](docs/UI_REVIEW.md)

## What runs where

| Path | Retrieval and inference | Knowledge and controls |
| --- | --- | --- |
| Public website | JavaScript lexical ranking and explicit topic aliases; Cloudflare Workers AI | Curated public portfolio summaries; fixed reviewed credential-status responses; read-only API |
| Local companion | SQLite FTS5/BM25 and topic scoping; Ollama with Qwen3 8B when enabled | Reviewed records, status/audience filters, source-backed credential ledger, private owner studio |

The public website continues to work while the local server and Ollama are off. The hosted and local models, retrievers, and context are different; answer parity is not claimed.

## Features

- Midnight/daylight/system themes, cyan/violet accents, and reduced-motion preferences.
- Searchable project catalog with scope/status filters, saved projects, grid/list views, and side-by-side comparison.
- Interactive project details, expandable resume, skill-to-project navigation, PDF download, and print view.
- Ctrl/⌘ K navigation and responsive mobile controls.
- Clickable source citations and an evidence drawer; excerpts are collapsed by default.
- Optional conversation download and copy-answer controls.
- Named-project boundaries that reduce accidental mixing of adjacent project descriptions.
- Credential states that distinguish documented awards, preparation, historical interest, exploration, and recommendations.
- A composer that clears at submission, preserves a newer draft during inference, and offers recovery after failure.
- A public evidence fallback when inference is unavailable.
- A private FastAPI owner studio with record review, imports, export, and password protection.
- A long-PDF guard that rejects oversized extracted text instead of silently truncating it.

## Run the public application locally

Use Node.js 22.12 or newer and npm.

```bash
cd hosting
npm ci
npm test
npm run check
```

`npm test` builds the static files and runs mocked Worker tests. `npm run check` performs a deployment dry run. Neither invokes an AI model or publishes a site.

For an interactive public-interface preview with actual Workers AI, use `npx wrangler dev` after signing into your own Cloudflare account. Workers AI inference runs remotely and consumes the account's allowance even during local development. Use the local Python evidence mode below for an offline model-free preview.

## Run the Python companion

Requirements: Python 3.12. Run these commands from the repository root, in a separate checkout from any existing private workspace:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn himanshu.main:app --reload --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000. Defaults are public, read-only evidence mode. No model is called. The shipped public seed contains curated portfolio summaries and a reviewed credential-status ledger.

For local generation, install and open Ollama, pull `qwen3:8b`, then run:

```bash
ollama pull qwen3:8b
python scripts/configure.py
```

Choose public mode to use the shipped public seed, or private mode to create your own password-protected workspace. Restart Uvicorn after changing configuration. In private mode the owner tools are at `/studio`; the initial private seed is deliberately minimal and includes a clearly labeled synthetic preference. Import and review your own material before using it as personal context.

This is the no-paid-API setup. Public Cloudflare inference has a provider allowance; local Ollama uses your own machine's compute.

## Run checks

From the repository root:

```bash
python -m unittest discover -s tests -v
node --test tests/test_markdown.mjs
python scripts/evaluate.py --output evaluation_results.json
```

For the public Worker:

```bash
cd hosting
npm ci
npm test
npm run check
```

The [30-question recruiter development benchmark](docs/RECRUITER_BENCHMARK.md) adds source-anchored expected content, manual review criteria, and opt-in hosted response capture. Its live responses have not yet been scored.

Model calls in the automated tests are mocked. The tiny synthetic retrieval fixture is a regression check, not a real-world accuracy benchmark. UXLens's separate academic evaluation is not an AI Himanshu benchmark. See [Validation](docs/VALIDATION.md).

## Publish your own copy

See the [Cloudflare deployment guide](docs/DEPLOYMENT.md) for release and smoke-test commands. [Operations](docs/OPERATIONS.md) covers account limits and local workspace management.

This source distribution is self-contained. The earlier incremental update ZIPs are installation history, not dependencies.

## Code map

| Path | Responsibility |
| --- | --- |
| `hosting/src/worker.js` | Public API, bounded input/context, lexical retrieval, reviewed credential response, inference and evidence fallback |
| `hosting/build.mjs` | Allowlisted public asset build |
| `static/` | Canonical frontend, public summaries, and public resume PDF |
| `himanshu/main.py` | FastAPI routes, private authentication, input validation, import guard, chat orchestration |
| `himanshu/store.py` | SQLite records, sentence-aware chunks, FTS5/BM25, audience filters and local request counters |
| `himanshu/credential_status.py` | Typed source-backed facts, proof fingerprints, and deterministic credential responses |
| `himanshu/engine.py` | Bounded prompts, local model integration, citation identifier validation |
| `owner_ui/` | Private record-management interface; not included in the Cloudflare build |
| `data/` | Curated public seed and synthetic private setup example |
| `tests/` and `hosting/tests/` | Automated regression checks with mocked inference |
| `docs/` | Architecture, decisions, data model, validation, operation, and interview notes |

## Scope and limits

This is a working portfolio demo. Citation IDs can be checked mechanically; factual entailment still requires review. Lexical ranking can miss paraphrases, fixed status records can become stale, and free hosted inference has quotas. The application does not make employment commitments, expose employer source code, inspect private accounts, or act externally on the user's behalf.

The public repo includes application code, published professional summaries, and synthetic fixtures. It contains no private knowledge database, source profile PDF, employer datasets, private conversation exports, or runtime credentials.

## Related work

- [UXLens](https://github.com/Himalytics/UXLens): academic HCI guidance prototype with semantic retrieval and local generation.
- [Retail Wireless Data Science Lab](https://github.com/Himalytics/wireless-data-science): separate public-data modeling and evaluation studies.

Author: [Himanshu Jadaun](https://www.linkedin.com/in/himanshu-j-38311512b/) · [GitHub](https://github.com/Himalytics)

