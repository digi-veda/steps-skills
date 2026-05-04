---
name: steps-api
description: Access the STePS Ops Portal read-only REST API. Use when Codex needs to authenticate through browser pairing, query STePS operational data through /api/v1 endpoints, inspect dashboard freshness/portfolio/reconciliation data, fetch opportunity or risk queues, read screener rows/details, retrieve the OpenAPI spec, or help form curl/API calls using a saved or environment-provided API token.
---

# STePS API

Use this skill to access the STePS Ops Portal read-only `/api/v1` API with a saved or user-provided API token.

## Safety

- Never ask for or place tokens in URLs or query parameters.
- Use only `Authorization: Bearer <token>`.
- Prefer environment variables over inline tokens:
  - `STEPS_API_BASE_URL`, for example `https://steps-dev.digi-veda.com`
  - `STEPS_API_TOKEN`, a plaintext token beginning with `stps_`
- Treat API tokens as secrets. Do not write them to files, logs, docs, or final answers.
- Credential precedence is explicit `--token`, then `STEPS_API_TOKEN`, then the saved config at `~/.config/steps-api/credentials.json`.
- If credentials are missing, run `python3 ~/.codex/skills/steps-api/scripts/steps_api.py login` and let the user approve the browser pairing flow. The helper defaults to `https://steps-dev.digi-veda.com`; pass `--base-url` only for another deployment.
- The API is read-only. Do not attempt write, refresh, admin, OAuth, or query-param-token workflows.
- `logout --revoke` is allowed only to revoke the current bearer token via `/api/codex/tokens/current/revoke`.

## Quick Start

Use the bundled helper for direct reads:

```bash
python3 ~/.codex/skills/steps-api/scripts/steps_api.py login
python3 ~/.codex/skills/steps-api/scripts/steps_api.py whoami
python3 ~/.codex/skills/steps-api/scripts/steps_api.py /api/v1/me
python3 ~/.codex/skills/steps-api/scripts/steps_api.py /api/v1/dashboard/freshness
python3 ~/.codex/skills/steps-api/scripts/steps_api.py /api/v1/screener/rows --query limit=100 --query inRange=true
python3 ~/.codex/skills/steps-api/scripts/steps_api.py logout --revoke
```

Equivalent curl shape:

```bash
curl -sS "$STEPS_API_BASE_URL/api/v1/me" \
  -H "Authorization: Bearer $STEPS_API_TOKEN" \
  -H "Accept: application/json"
```

## Workflow

1. Confirm saved credentials exist with `steps_api.py whoami`; if missing, run `steps_api.py login`.
2. Choose the endpoint from `references/endpoints.md`; fetch `/api/v1/openapi.json` for the exact current schema if needed.
3. Call the API with the helper script or `curl`.
4. Parse responses using the API conventions:
   - Object endpoints return `{ "data": ... }`
   - List endpoints return `{ "data": [...], "page": { "nextCursor": ..., "limit": ... } }`
   - Errors return `{ "error": { "code": "...", "message": "..." } }`
5. For paginated screener rows, follow `page.nextCursor` until it is `null`.

## Resources

- `scripts/steps_api.py`: small CLI for authenticated GET requests.
- `references/endpoints.md`: endpoint list, parameters, and response conventions.
