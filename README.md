# STePS Skills

Shared Codex skills for working with STePS systems.

## Skills

### `steps-api`

Access the STePS Ops Portal read-only REST API. The skill includes:

- Browser-approved pairing for Codex API authentication.
- A small Python helper for authenticated `/api/v1` requests.
- Endpoint reference notes for dashboard, opportunity queue, risk watchlist, and screener data.

Path:

```text
skills/steps-api
```

## Install Locally

Copy or symlink the skill into your Codex skills directory:

```bash
mkdir -p ~/.codex/skills
cp -R skills/steps-api ~/.codex/skills/steps-api
```

## Use The STePS API Skill

Start browser pairing:

```bash
python3 ~/.codex/skills/steps-api/scripts/steps_api.py login
```

The helper defaults to:

```text
https://steps-dev.digi-veda.com
```

After approval, credentials are stored at:

```text
~/.config/steps-api/credentials.json
```

Run a quick identity check:

```bash
python3 ~/.codex/skills/steps-api/scripts/steps_api.py whoami
```

Query the read-only API:

```bash
python3 ~/.codex/skills/steps-api/scripts/steps_api.py /api/v1/dashboard/freshness
python3 ~/.codex/skills/steps-api/scripts/steps_api.py /api/v1/screener/rows --query limit=10
```

Remove local credentials:

```bash
python3 ~/.codex/skills/steps-api/scripts/steps_api.py logout
```

Remove local credentials and revoke the current portal token:

```bash
python3 ~/.codex/skills/steps-api/scripts/steps_api.py logout --revoke
```

## Security Notes

- Do not put API tokens in URLs or query parameters.
- Use `Authorization: Bearer <token>` only.
- The helper stores the local credential file with mode `0600`.
- Environment variables still work: explicit `--token`, then `STEPS_API_TOKEN`, then saved credentials.
