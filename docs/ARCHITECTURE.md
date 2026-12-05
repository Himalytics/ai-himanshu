# Architecture

## Public request path

```mermaid
flowchart TD
    A[Browser question] --> B[Worker input boundary]
    B --> C{Credential status?}
    C -->|Yes| D[Reviewed fixed summary]
    C -->|No| E[Topic aliases and lexical ranking]
    E --> F[Bounded public context]
    F --> G[Workers AI]
    G --> H{Answer available?}
    H -->|Yes| I[Answer and source excerpts]
    H -->|No| J[Labeled evidence fallback]
    D --> I
```

Static assets are served by the asset binding. Only the selected API/health/owner-path prefixes invoke the Worker first. The public Worker has no database editing, document import, export, or owner-studio implementation.

`static/portfolio.json` is the canonical public content source. The build creates `cloudflare/public`; the Worker imports the built public JSON. It derives small source records for identity, career, education, skills, credentials, and each project. Explicit project aliases restrict candidate records before lexical ranking. Up to four source records are passed to inference, each bounded to 2,200 characters. Recent messages are bounded to four entries of 1,800 characters. Output is capped at 550 tokens.

The Worker uses `@cf/google/gemma-4-26b-a4b-it`. Model availability is a deployment dependency. The model identifier is source-configured rather than selected by a visitor.

## Local request path

```mermaid
flowchart TD
    A[Browser request] --> B[FastAPI boundary]
    B --> C[Confirmed and allowed records]
    C --> D{Reviewed status lookup?}
    D -->|Yes| E[Fingerprint-checked typed ledger]
    D -->|No| F[Topic-scoped FTS5 and BM25]
    F --> G[Bounded prompt to local Ollama]
    G --> H[Checked citation identifiers]
    E --> I[Answer and evidence]
    H --> I
```

SQLite stores records separately from search chunks. Sentence-aware chunks are roughly 1,200 characters with no overlap. FTS5 uses title-weighted BM25. Explicit topic aliases prevent a page's neighboring project from becoming evidence for the requested project. Public retrieval requires confirmed/public records; private retrieval still requires confirmation but can use private records. SQL performs those filters before model context is assembled.

A factual credential query uses the typed ledger before consuming a local request allowance. The ledger validates status enums, source availability, normalized text fingerprints, and exact normalized quote membership. A changed supporting source causes a needs-review response. This is source integrity checking, not verification with a credential vendor.

## Frontend state

The frontend uses static HTML/CSS and ES modules without a framework build. `takeDraft` captures and clears a validated question before the request starts. The send button blocks duplicate submissions. The textarea remains available for a newer draft. An error restores the original question only when the composer is empty. Successful answers never clear the newer draft.

Messages and limited model history are held in memory. Reloading clears that application conversation state. The browser, operating system, network service, or inference provider can have their own logging or retention behavior.

## Boundaries

- `owner_ui` is outside static assets. FastAPI gates its routes by private mode and Basic Auth.
- Cloudflare's build never copies `owner_ui`, `himanshu`, `private`, `.env`, or a database.
- Public summaries are readable public data, including through static asset requests. Prompt wording is not a privacy boundary.
- The local and public retrievers are different implementations. A test passing in one does not establish answer equivalence in the other.
- Inference failure becomes a labeled source lookup in the public Worker. A loss of the Worker itself can also make API lookup unavailable while static assets continue to load.
