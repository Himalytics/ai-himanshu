# Operation and deployment

## Public deployment

From `cloudflare/`, use `npm ci`, `npm test`, and `npm run check`. The final check is a Wrangler deployment dry run. To publish an authorized copy, sign into the correct account with `npx wrangler login`, then run `npm run deploy`.

The existing live address is https://ai-himanshu.himalytics.workers.dev. The user verified live Q&A after stopping their local server and Ollama. This is a functional demo check, not an uptime or load-test result.

The public deployment is manual. CI runs tests and a dry run; it has no deployment credentials and does not publish changes automatically. Changing the source or committing to GitHub does not automatically update the live site under this workflow.

The public build reads only the canonical root `static/` assets. Review those public summaries and the resume PDF before deploying. Never replace that step with a copy of a working private database or source document directory.

## Free-tier behavior

Cloudflare's documented Workers Free plan includes 100,000 dynamic requests per day and a 10 ms CPU limit per invocation. Static asset requests are free and unlimited under the documented pricing. Workers AI has a daily allocation of 10,000 Neurons, shared across the account and reset at 00:00 UTC. These rules and model access can change.

This repository does not guarantee an unlimited free service, a fixed number of messages per allowance, or a strict per-visitor quota. The Worker bounds inputs and output size; it is not complete bot protection. Keep the account on Workers Free if that is the intended budget and check account usage before changing billing settings. The default code has no paid-provider fallback.

If inference fails, chat returns labeled source excerpts. If the Worker request allowance itself is exhausted, the API can also be unavailable. The static portfolio is served separately.

## Local workspace

Run Uvicorn on 127.0.0.1 for personal use. The configuration script creates a local `.env` and, in private mode, an ignored `private/` workspace. The private owner studio uses Basic Auth and is not a multi-user identity service. A remote private deployment needs HTTPS and a deliberately designed access boundary.

Use the owner export or the included restore script for your own backups. No working database or private export is supplied in this repository. Do not use a local private database as a public instance's data path.

The public seed is loaded once into a fresh local database. Editing the seed file is not a migration of an existing database. Keep private records intact and use explicit record review/export workflows for changes.

## Official references

- https://developers.cloudflare.com/workers/platform/pricing/
- https://developers.cloudflare.com/workers-ai/platform/pricing/
- https://developers.cloudflare.com/workers-ai/get-started/workers-wrangler/
- https://developers.cloudflare.com/workers/static-assets/

Provider details were checked during the December 5, 2026 setup. Recheck them when changing the deployment.
