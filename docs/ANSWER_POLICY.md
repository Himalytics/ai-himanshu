# Public answer policy

The public Worker reports `answer_policy_version` in `/api/config`. The response-capture tool stores that value in `run.json`, alongside the model, frozen question-set hash and optional application/deployment revisions. Older deployments report `unknown`; the policy label is an implementation identifier, not a quality score.

## Factual lookups

Direct public-access questions return an application-policy source and the existing AI Himanshu project summary without invoking inference. The policy describes the curated, read-only visitor interface and denied owner routes. It is derived from the Worker routes and asset allowlist, rather than presented as a personal-profile quote. Public/local comparisons still use generation with the policy included as evidence. Questions about another project's upload capabilities do not inherit AI Himanshu's access rules.

Factual credential questions select relevant reviewed categories instead of returning every pathway. Recruiter wording questions remain status lookups, while explicit preparation advice and exam requirements use the model path. Missing verified award records do not establish that no credentials were earned. The dated ledger preserves preparation goals, historical preparation, explored interests and recommended pathways as distinct categories.

## Generated answers

Named projects retain source isolation. Requests that explicitly mention both CarrierLens and customer identifiers or internal inventory counts retrieve both relevant summaries. Project context presents results and scope before implementation detail, preserving ownership, completed phases, ongoing enhancements and code-sharing restrictions.

The generation instructions ask for the requested facts first, comparison status and ownership before tool lists, and documented sample sizes, tests, misses and limitations when discussing evaluation. Validation checks and valid citation IDs must not be described as guarantees of correctness. Possible engineering tradeoffs must be distinguished from a documented personal decision.

The model, generation limits, request bounds, evidence fallback and public asset allowlist remain in place. These changes apply to the hosted Worker; the separate local companion has its own retrieval and generation path.

## Verification and measurement

Node regression tests exercise lookup routing, source selection, evidence ordering, request bounds, denied owner routes and the actual generation input using synthetic model fixtures. Python tests check policy-version capture and permit an implementation change while keeping the profile and benchmark labels frozen. These tests do not establish factual accuracy of live model output.

After deployment, rerun the unchanged 30-question development benchmark into a new output directory. Confirm the policy version and record the deployed revision, then review substantive claims, citations, completeness, status and latency. Retain failures and partial runs. Keep captured responses and review results private unless separately approved for publication. Improvement on this development set is not a held-out generalization result; prepare additional unseen questions before making broader quality claims.
