# STePS API Endpoint Reference

Base path: `/api/v1`

Authentication: `Authorization: Bearer <stps_...>`.

Do not pass tokens in query strings.

## Endpoints

Identity:

- `GET /api/v1/me`

Dashboard:

- `GET /api/v1/dashboard/freshness`
- `GET /api/v1/dashboard/portfolio-summary`
- `GET /api/v1/dashboard/reconciliation`
- `GET /api/v1/dashboard/diff`
- `GET /api/v1/dashboard/exceptions`
- `GET /api/v1/dashboard/known-gaps`
- `GET /api/v1/dashboard/run-status?runId=<uuid>`

Queues:

- `GET /api/v1/opportunity-queue`
- `GET /api/v1/risk-watchlist`

Screener:

- `GET /api/v1/screener/rows?limit=100&cursor=<cursor>&inRange=true`
- `GET /api/v1/screener/rows/{bhcRssd}/{bankRssd}?runId=<uuid>`

Spec:

- `GET /api/v1/openapi.json`

## Conventions

- Object endpoints return `{ "data": ... }`.
- List endpoints return `{ "data": [...], "page": { "nextCursor": null | string, "limit": number } }`.
- Errors return `{ "error": { "code": string, "message": string } }`.
- Fields are camelCase.
- Missing, malformed, unknown, revoked, expired, or inactive-user tokens return `401`.
- Invalid screener row path params and row misses return JSON `404` errors.

## Common Queries

Latest current user:

```bash
python3 ~/.codex/skills/steps-api/scripts/steps_api.py /api/v1/me
```

First 100 in-range screener rows:

```bash
python3 ~/.codex/skills/steps-api/scripts/steps_api.py /api/v1/screener/rows \
  --query limit=100 \
  --query inRange=true
```

Follow pagination:

```bash
python3 ~/.codex/skills/steps-api/scripts/steps_api.py /api/v1/screener/rows \
  --query limit=100 \
  --query cursor="$NEXT_CURSOR"
```
