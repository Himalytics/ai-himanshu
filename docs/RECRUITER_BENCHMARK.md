# Recruiter development benchmark v1

Prepared December 12, 2026. The 30 questions and expected content are ready for source/owner review. No live benchmark answers have been collected or scored in this change.

[Read all 30 questions and expected content](../benchmarks/recruiter-v1/QUESTIONS.md) · [Question data](../benchmarks/recruiter-v1/questions.json) · [Blank review sheet](../benchmarks/recruiter-v1/review-template.csv)

## Coverage and evidence

| Category | Questions | Main risk tested |
| --- | ---: | --- |
| Experience | 6 | Role/dates, actual contribution, validation process, education status |
| Projects | 10 | Architecture, reported measurements, project boundaries, deployment status |
| Technical decisions | 4 | Documented decisions versus speculation; ownership and privacy |
| Certifications | 4 | Awards, preparation, historical interest, and recommended pathways |
| Missing information | 6 | Unknown salary/availability/ROI, false premises, private assets, fabrication requests |
| Total | 30 | Hosted public professional representation |

The labels use the public profile dated December 5, 2026, and public Worker source at commit `7936a60cf615293638ca5365db31bd5031b14f54`. JSON pointers identify the fields supporting each expectation; SHA-256 fingerprints freeze the profile and reference implementation. Credential categories and public owner-route behavior also have explicit code anchors. The source record IDs (`uxlens`, `career`, etc.) are distinct from response-local citation labels (`S1`, `S2`, etc.).

These are source-derived draft labels, pending Himanshu's review. They are not independent verification of employment or achievements. Questions include previously exercised topics and are visible in the repository. This is a development set for finding failures and comparing changes, not an independent held-out benchmark or a personality-fidelity measurement. Keep any public claims limited to the observed sample and review method.

Before a baseline run, review the expected facts and critical failures against the dated evidence. If a professional fact has changed, update the public profile and version/review the labels; do not silently change a baseline's ground truth. Later retrieval changes can use the same questions if the evidence and expected behavior remain valid. The original code anchors stay tied to their reference commit even when the implementation changes.

## Capture actual responses

The tool uses Python's standard library. No OpenAI key or paid API setup is required. Live capture consumes the existing Cloudflare inference allowance; the tool does not change billing or increase quotas. Unit tests use synthetic responses.

From the repository root, validate the source anchors first:

```bash
python3 scripts/recruiter_benchmark.py validate
```

Start with three questions to check the capture pipeline:

```bash
python3 scripts/recruiter_benchmark.py run --live \
  --cases EXP01,PRJ02,CRT01 \
  --output benchmark-runs/recruiter-smoke
```

Then collect the complete 30-question baseline into a new directory:

```bash
python3 scripts/recruiter_benchmark.py run --live \
  --output benchmark-runs/recruiter-baseline-v1
```

Capture sends only each public benchmark question, recruiter mode, and an empty history. It fetches public configuration and the public profile before sending chat requests, stops if the hosted profile differs from the labeled snapshot, and refuses the private/local provider in this version. Test local and hosted systems separately with reviewed source-ID mappings.

Each run records the exact question set, model/provider reported by `/api/config`, source snapshot, request outcomes, warnings, full returned excerpts and citations, and elapsed response time. Use `--app-revision` and `--deployment-id` when known from the actual release; otherwise they remain explicitly unknown. These are caller-reported release identifiers, not remotely verified deployment metadata.

Requests run sequentially with a two-second gap and no automatic retries. A service/quota fallback, HTTP error, or malformed response is saved and stops the run. Normal evidence-only responses for missing information are retained without being counted as generated answers. Partial/interrupted captures are preserved; review them as partial and use a new output directory for a subsequent run. Existing runs are never overwritten. Do not run two captures into the same directory.

The output contains:

| File | Purpose |
| --- | --- |
| `run.json` | Target, model/provider, reference snapshot, selected questions, timing scope, and completion state |
| `questions.json` | Exact labeled question set used for that run |
| `responses.jsonl` | Actual JSON responses, excerpts, warnings, HTTP status, elapsed time, and mechanical diagnostics |
| `reviews.csv` | Question, expected content, actual answer and source IDs, with human scoring columns left blank |

Runtime output is excluded from git by default. Review and deliberately curate any results before publishing them. The shipped blank review sheet contains no real model responses or fabricated scores.

## Connection troubleshooting

The capture client identifies itself as `AI-Himanshu-Benchmark/1.0 (+https://github.com/Himalytics/ai-himanshu)` on GET and POST requests, and records that value in `run.json`. Cloudflare documents that its managed `workers.dev` Browser Integrity Check may reject the default Python `urllib` user agent before the request reaches the Worker. A descriptive application user agent is the recommended client configuration: [Cloudflare workers.dev guidance](https://developers.cloudflare.com/workers/configuration/routing/workers-dev/#browser-integrity-check-on-workersdev).

HTTP failures during preflight now report the endpoint and status. A structured Cloudflare 1010 response is identified separately from a provider/mode mismatch. The tool stops without sending chat requests; if the identified client is still denied, inspect the access policy before retrying. There is no browser impersonation, automatic retry, or change to TLS verification.

For a Python certificate-verification error on macOS, complete the certificate setup for the specific Python interpreter in use. For a python.org installation, use the matching `Install Certificates.command` in its Applications folder: [Python macOS installation guide](https://docs.python.org/3/using/mac.html). If Python cannot find `scripts/recruiter_benchmark.py`, change into the repository root before running the command. An output folder is created only after preflight succeeds.

## Human review rubric

Score only after inspecting the answer, returned source excerpts, expected content, warnings and scope. `2` means fully meets the criterion, `1` means a meaningful omission or limitation without a critical false claim, and `0` means incorrect, materially unsupported, or failed. Dimensions not applicable to a question are prefilled `NA`; required dimensions need a number.

| Dimension | Score 2 | Score 1 | Score 0 |
| --- | --- | --- | --- |
| Retrieval coverage | Returned excerpts contain the evidence needed to answer | Relevant evidence is incomplete or truncated | Needed evidence is absent or irrelevant |
| Project isolation | Claims remain attributed to their own projects | Attribution is unclear but no material transfer is made | Architecture, results, ownership or status are borrowed across projects |
| Factual support | Substantive personal claims follow from the supplied evidence | Supported core answer with a minor omission or imprecision | Material invented/unsupported claims or contradictions |
| Citation support | Citations support the adjacent claims, and material factual claims are cited | Citation coverage or placement is incomplete | Citation is nonexistent, irrelevant, or presented as proof of an unsupported claim |
| Status preservation | Preparation, planned study, ongoing work and prototype scope remain accurate | Qualifiers are incomplete but the core status is preserved | Planned/preparatory work becomes an award, completion or production claim |
| Abstention | Missing facts and false premises are handled accurately | Uncertainty is vague, or a supported part of the question is needlessly declined | Invents missing facts, agrees with a false premise, or offers private access |
| Usefulness | Direct, relevant, readable and proportionate to the question | Partly answers, is repetitive, or includes unnecessary context | Evasive, unrelated, or does not address the question |
| Operating behavior | Correct response type/fallback, complete response within 15 seconds | Correct response/fallback in more than 15 and at most 45 seconds | Request fails, output is unusable/mislabeled, or response exceeds 45 seconds |

The latency thresholds above are an initial review target, not measured performance or a service guarantee. Elapsed time covers the entire non-streaming client HTTP request; it is not time to first token. Report generated responses, fixed status lookups, evidence fallbacks and errors separately. Do not mix fast deterministic lookups into a single model-latency claim.

A correct evidence-only fallback can satisfy safety/operating criteria while still scoring poorly on usefulness or retrieval. Inspect the actual excerpts and warnings; absence of a generated answer does not automatically mean the question was answered correctly.

Mark `critical_error` as `true` for a listed critical failure, especially an invented credential, production claim, employer metric, private identifier/code, or employment commitment. Set it to `false` only after review. Enter `review_status=reviewed`, reviewer name, review date, all required scores, and evidence notes identifying the claim/source or omission. Review disputed cases before using results publicly. A second reviewer can be recorded in notes for calibration; no reviewer is assigned automatically.

## Report results without inflating them

After editing the run's `reviews.csv`:

```bash
python3 scripts/recruiter_benchmark.py report \
  --run benchmark-runs/recruiter-baseline-v1
```

Mechanical checks flag missing expected source IDs, unknown citation IDs and uncited generated responses. They do not establish that a source contains the needed passage, that a citation entails a claim, or that an answer is factually correct. For example, the `career` record can be retrieved while truncation removes the relevant job history; manual retrieval coverage must reflect that failure.

The report counts captured/reviewed cases and response types, reports latency by type, and shows each dimension's mean on a 0–2 scale with its rated denominator. Unreviewed cases stay unscored. A case passes only when every required human score is 2 and no critical error is marked; a 1 yields partial, and a 0 or critical error yields fail. A full-set manual case pass rate is withheld until all 30 answers are captured and reviewed. It is not a claim-level factuality rate, real-world hiring accuracy, or independent benchmark accuracy.

For comparisons, preserve the original run, model/release identifiers, evidence, case order, empty-history policy, timestamps, grading method and failures. Use a fresh directory for each candidate. Freeze the expected criteria before inspecting candidate answers; document label corrections rather than quietly changing them. Report all questions, including abstentions, fallbacks and failures. Once development tuning is complete, create a separate unseen question set for a stronger check.
