# Engineering decisions

## Separate local ownership from public delivery

The owner needs document imports, corrections, and private context. A recruiter needs a stable public page and bounded Q&A. The local FastAPI application and public Worker have separate data paths and capabilities. The public build is an allowlist of assets rather than a copy of a private project directory.

Tradeoff: public content is a deliberate snapshot, so it does not automatically reflect every correction in the owner's database. That separation prevents an ordinary private edit from silently becoming public.

## Two retrieval implementations

SQLite FTS5/BM25 provides inspectable local storage and retrieval without a vector service. The small public corpus uses JavaScript lexical ranking and explicit topic aliases. This keeps the hosted path small and avoids a second database service.

Tradeoff: lexical matching is weaker on paraphrases. A future embedding or reranking system needs its own labeled evaluation and operating budget; adding one is not itself evidence of improved answer quality.

## Project boundaries before ranking

Early examples mixed UXLens with a neighboring development-environment exercise. Explicit topic metadata and aliases now restrict the relevant candidates before ranking. Regression fixtures include a misleading page title and an archived neighboring description.

Tradeoff: alias coverage needs maintenance. Ambiguous or unseen project names can fall back to general lexical retrieval, so generation still needs evidence constraints and source inspection.

## Deterministic credential status

A missing award is not proof that no award exists. Preparation is not the same as a recommendation or historical interest. Factual status queries therefore use reviewed categories without model generation. The local implementation also checks the backing source fingerprints and quotations.

Tradeoff: these records are snapshots. The owner must review source changes; there is no automatic vendor verification.

## Visible fallback

When public inference is unavailable, return matching source excerpts with an evidence label. Do not present those excerpts as a generated answer or secretly switch to a paid provider.

Tradeoff: provider or Worker request limits can still make the API unavailable. The static resume and project catalog are separate assets.

## Simple frontend and composer state

A small ES-module interface is sufficient for the portfolio, filters, project dialogs, restricted Markdown, and chat. The original composer cleared only after inference. Clearing at submission fixes that delay, while keeping newer draft text avoids a second state-loss bug.

## No personality-training claim

The application uses reviewed professional context, retrieval, prompts, and explicit source boundaries. It does not train a model on a person's identity or claim to be the person. This makes the project's behavior easier to explain and evaluate.
