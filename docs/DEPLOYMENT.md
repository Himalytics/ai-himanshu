# Deploy the public portfolio to Cloudflare Workers

The public portfolio at https://ai-himanshu.himalytics.workers.dev uses the Worker and Wrangler configuration in `hosting/` and the public assets in `static/`.

From the repository root, use Node.js 22.12 or newer:

```bash
cd hosting
npm ci
npm test
npm run check
```

The build recreates `hosting/public/` from eight allowlisted files in `static/` and generates security headers. Review the public portfolio JSON and résumé PDF before publishing. Keep private records, databases, credentials, source documents, backups, and the owner studio outside the public package.

CI installs the locked dependencies, runs the asset and Worker tests with mocked inference, and bundles the Worker with a Wrangler dry run. It requires no Cloudflare credentials. The Python job also uploads the synthetic retrieval evaluation as a CI artifact.

For a manual release, sign in with `npx wrangler login` and verify the intended account with `npx wrangler whoami`. To publish your own copy, update the public content in `static/` and set the Worker name in `hosting/wrangler.jsonc`. From `hosting/`, run:

```bash
npm run deploy
npm run smoke -- https://YOUR-WORKER-URL
```

Without a URL argument, `npm run smoke` targets the existing public portfolio. It checks the homepage, résumé PDF, and a generated answer with a UXLens source. An evidence fallback fails the chat check. The smoke test makes one live Workers AI request and can consume the account's inference allowance.
