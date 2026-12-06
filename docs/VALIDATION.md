# Validation

## December 6, 2026 UI revision

The redesigned public interface passes 69 automated tests (49 Python, 3 Markdown, and 17 hosting/state/asset tests), the Cloudflare build, and the deployment dry run. Twenty browser interaction groups cover display preferences, project exploration, keyboard navigation, résumé content, safe source citations, and composer success/failure behavior. Four page layouts and the display dialog were checked at 360, 390, 768, and 1440 px.

Automated accessibility checks cover both themes and both accent palettes. See the scope, screenshots, repeatable browser checks, and limitations in [UI review](UI_REVIEW.md). Chat responses in these browser checks are fixtures; they do not establish live inference performance or answer accuracy.

## Original source distribution

Prepared December 5, 2026 for the clean source distribution.

| Check | Observed result |
| --- | --- |
| Python tests | 49 passed |
| Restricted Markdown renderer | 3 passed |
| Public Worker and composer state | 11 passed |
| Total automated tests | 63 passed |
| Cloudflare build and Wrangler dry run | Passed with AI and static asset bindings; no publication |
| Offline retrieval fixture | 12 synthetic queries exercised; this is not a real-world benchmark |
| Clean local source smoke check | 32 public seed records, project-scoped UXLens evidence, reviewed credential response, resume delivery, public owner denial |

The new PDF tests verify that oversized extracted text is rejected before a record is saved and that allowed text is retained in full. Owner-route tests check authentication, public denial, and the asset allowlist.

The model integrations in automated tests are mocked. These tests validate application behavior, not a model's factual accuracy, latency, personality fidelity, or hiring outcomes. The source distribution was not used to retrain a model.

The owner separately reported successful live Cloudflare Q&A and tested the public website with the local server and Ollama off. That is evidence of a working hosted demo. It is not an independent uptime measurement or a load test.

Earlier development included desktop/mobile UI checks and a rendered two-page PDF review. The current source retains the PDF; the December 6 revision replaces the frontend. GitHub Actions completed successfully for the first source publication (commit `208777fb5f2ea6abd436cd99e9946f5aa1f714aa`). [Verified workflow run](https://github.com/Himalytics/ai-himanshu/actions/runs/47579867853).

## Publication scope

The source tree was assembled through an explicit file list. It includes application code, public summaries, a public resume, a previously prepared public-interface image, and synthetic test/setup records. Working databases, .env files, private exports, backup folders, original imported profile PDFs, and employer datasets are excluded.

The allowlisted Cloudflare build was checked independently of the local companion. A public build does not contain owner_ui, himanshu, or a local database.

See [Evaluation](EVALUATION.md) for the next answer-quality measurement. No independent answer-quality score is claimed for AI Himanshu.

