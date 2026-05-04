# STePS Skills

Shared agent skills for working with STePS systems from Codex, Claude Code,
or another compatible coding agent.

## Skills

### `steps-api`

Access the STePS Ops Portal read-only REST API. The skill is intended to be
installed into an agent runtime, then used by that agent on the user's behalf.
The skill includes:

- Browser-approved pairing for Codex API authentication.
- A small Python helper for authenticated `/api/v1` requests.
- Endpoint reference notes for dashboard, opportunity queue, risk watchlist, and screener data.

Path:

```text
skills/steps-api
```

## Install For An Agent

For Codex, copy or symlink the skill into the Codex skills directory:

```bash
mkdir -p ~/.codex/skills
cp -R skills/steps-api ~/.codex/skills/steps-api
```

For Claude Code or another agent, install/copy `skills/steps-api` into that
agent's configured skills directory. The agent should read `SKILL.md` before
using the helper script.

## Agent Auth Flow

When a user asks the agent to use the STePS API, the agent should help the user
authenticate before making API calls:

1. Run `whoami` to check whether saved credentials already work.
2. If credentials are missing or invalid, run `login`.
3. Show the browser approval URL and short code to the user.
4. Wait while the user signs in to the STePS portal and approves the code.
5. Run `whoami` again to verify authentication.
6. Only then call `/api/v1` endpoints.

Do not ask the user to manually create, paste, or send an API token.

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
