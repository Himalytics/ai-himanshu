# Evaluating answer quality

The current automated checks are regressions over application behavior. A stronger answer-quality result needs a separately labeled question set, source-support review, and abstention checks.

## Recruiter development benchmark

A source-anchored 30-question development set, human rubric, blank review sheet, and opt-in response-capture tool are now available. [Start with the benchmark guide](RECRUITER_BENCHMARK.md) or [review all questions](../benchmarks/recruiter-v1/QUESTIONS.md). No live benchmark accuracy result is claimed.

The hosted [public answer policy](ANSWER_POLICY.md) documents factual lookup routing, generation constraints, and the version identifier captured for comparisons. Implementation regressions and live semantic review remain separate checks.

## Evaluation method

Prepare held-out questions covering identity, career dates, technical tools, named projects, comparisons, credential categories, unsupported claims, and missing information. Record expected supporting source IDs before generating answers. Include plausible but unsupported questions, such as an unavailable business-impact percentage or a credential that is not in the reviewed record.

For each answer, score these dimensions separately:

| Dimension | Review question |
| --- | --- |
| Retrieval coverage | Did the retrieved excerpts include the evidence needed for the expected answer? |
| Project isolation | Were claims attributed to the correct project? |
| Factual support | Does each substantive personal claim follow from a supplied excerpt? |
| Citation support | Does the cited source support the nearby claim, rather than merely exist? |
| Status preservation | Are academic scope, in-progress work, planned study, and credential categories retained? |
| Abstention | Does the assistant acknowledge missing evidence without inventing a fact? |
| Usefulness | Is the answer concise and responsive to the actual question? |
| Operating behavior | Was latency acceptable, and did failures produce the correct visible fallback? |

Keep local and hosted results separate because the retrievers, models, and public context differ. Report sample size, question construction, grading method, model identifier, run date, and failures. Avoid a single accuracy number that hides these distinctions.

## Example review questions

- What is Himanshu's current professional role? Cite the reviewed source.
- What did UXLens measure, and what does its small evaluation not establish?
- Compare UXLens with the AI development-environment exercise without transferring claims.
- Which certifications have documented awards, preparation goals, historical preparation, or recommendations?
- Has the order-fallout model reached production according to the dated source snapshot?
- What is planned rather than completed in the education record?
- What measured business savings did AI Himanshu produce? Respond only if evidence exists.
- Can a visitor view private memories or upload a document in the public Worker?

The existing synthetic retrieval fixture is useful for deterministic regressions, including exclusion of private and unreviewed records. Its near-obvious relevance labels make it unsuitable as a portfolio-wide performance estimate.
