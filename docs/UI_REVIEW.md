# Interactive portfolio UI

Prepared December 6, 2026. This revision is ready for visual review before merging and releasing it to the production Worker.

The portfolio now opens in midnight navy with cyan and violet accents. The redesign covers the overview, project explorer, résumé, chat, dialogs, and mobile navigation.

## Explore the changes

| Area | Visitor controls |
| --- | --- |
| Display | Midnight, daylight, or system appearance; cyan or violet accent focus; reduced motion; default source expansion |
| Projects | Search, discipline/scope/status filters, sorting, grid/list layout, saved projects, and comparison of two or three projects |
| Project details | Documented approach, results and limits, full stack, confirmed source/demo links, and a contextual question for chat |
| Résumé | Expandable experience, all original bullets, education with planned study labeled, skill-to-project search, PDF download, and print view |
| Chat | Clear-on-submit composer, safe Markdown, source citation buttons and evidence drawer, copy answer, optional conversation download, and failure recovery |
| Navigation | Mobile menu, Ctrl/⌘ K page/project search, arrow-key selection, Enter to open, Escape to close, and `/` to focus project search |
| Overview | Interactive explanation of the real hosted and local execution paths |

Display settings and saved project IDs persist in browser storage when allowed. Comparison selection and conversations remain in memory. Conversation download runs only when requested. The public visitor interface does not show owner controls or mode/suggested-question tiles.

The résumé PDF and professional claims are retained. The only public-data addition is the confirmed source-repository link for AI Himanshu. This is a frontend revision; it does not change retrieval, inference configuration, authentication, or private records.

## Screenshots

Desktop overview:

![Midnight overview](images/portfolio.png)

Project explorer:

![Project explorer](images/ui-v2/explorer.png)

Display controls:

![Theme and display controls](images/ui-v2/display.png)

Mobile overview:

![Mobile overview](images/ui-v2/mobile.png)

## Validation

- 49 Python application tests, 3 restricted Markdown tests, and 17 hosting/state/asset tests passed: 69 total.
- The Cloudflare allowlisted build and Wrangler deployment dry run passed. Two new scripts are explicitly included in the allowlist.
- Browser regression checks cover 20 interaction groups, including successful/failed chat draft handling, persistence, comparison limits, keyboard operation, résumé content, citation safety, blocked browser storage, and public owner-control hiding.
- All four pages and the display dialog fit 360, 390, 768, and 1440 px viewports without document-level horizontal scrolling.
- Automated accessibility scans cover all four pages in both themes and both accent palettes, plus the default display dialog. These automated scans do not establish complete accessibility compliance or replace assistive-technology testing.
- Browser chat tests use intercepted fixture responses and the local evidence-mode server. They do not call a model, measure live latency, or validate generated-answer accuracy.

[Browser checks](images/ui-v2/browser-checks.json) · [Automated accessibility checks](images/ui-v2/accessibility-checks.json)

## Local review

The existing Python preview serves the same frontend without paid inference:

```bash
python -m uvicorn himanshu.main:app --host 127.0.0.1 --port 8000
```

Use a separate public checkout with the documented default configuration. Open http://127.0.0.1:8000 and review each page, the display panel, and a project detail. For the hosted build checks:

```bash
cd hosting
npm ci
npm test
npm run check
```

Optional repeatable browser checks from the repository root:

```bash
python -m pip install playwright
python -m playwright install chromium
python scripts/check_ui.py
```

`UI_BROWSER_EXECUTABLE` can select an already installed Chromium executable. `UI_SINGLE_PROCESS=1` is only for restricted execution environments that require it. The check script starts its own temporary local server/database, intercepts chat responses, and writes screenshots and a check report under `docs/images/ui-v2/`.

Release after visual review using the existing [deployment procedure](DEPLOYMENT.md). A pull request or successful dry run does not itself publish a new production version.
