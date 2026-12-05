# Data model

## Local records

Each record has an ID, title, body, category, source, review status, audience, update date, topic, and aliases. Allowed review states are review, confirmed, and archived. Only confirmed records can enter model context. Public mode additionally requires public audience.

Records retain full source text. Search chunks have a record ID, position, and body, and feed a separate FTS5 table. Reindexing rebuilds search structures without rewriting record text. The local limits table stores global request counts in minute/day buckets. It is not a distributed limiter.

The PDF endpoint accepts text PDFs below its byte/page limits. More than 20,000 extracted characters is rejected before saving; the endpoint does not silently keep only the first part. Multi-record long-document migration is an owner workflow, not an automatic public-upload feature.

## Credential ledger

The local ledger records an as-of date, coverage proof, and typed facts. Each fact contains a credential name, aliases, status, explanatory note, and proof. Proofs reference the source record, SHA-256 of normalized full source text, and a quote. Status enums distinguish documented awards, preparation goals, historical preparation, explored pathways, recommendations, and unconfirmed claims.

The shipped ledger is derived from the already public status summary. The private operational ledger and original imported profile pages are not included.

## Public portfolio

`static/portfolio.json` contains professional summary fields, experience, skills, education, profile links, and project descriptions. A project has a stable ID, area, kind, status, summary, approach, results/scope, and stack. Some projects include a verified public repository URL. A repository URL is not inferred for employer-associated work.

The JSON and resume PDF are separate published artifacts. Changing the JSON does not regenerate the PDF. Public status and source dates should be reviewed together when updating either.
