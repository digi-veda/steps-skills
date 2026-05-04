#!/usr/bin/env python3
"""Call the STePS Ops Portal read-only API with a bearer token."""

from __future__ import annotations

import argparse
import json
import os
import stat
import sys
import time
import webbrowser
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urljoin
from urllib.request import Request, urlopen

CONFIG_PATH = Path.home() / ".config" / "steps-api" / "credentials.json"
DEFAULT_BASE_URL = "https://steps-dev.digi-veda.com"
DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36 Codex-STePS-API/1.0"
)


def parse_query(pairs: list[str]) -> dict[str, str]:
    query: dict[str, str] = {}
    for pair in pairs:
        if "=" not in pair:
            raise SystemExit(f"--query must be key=value, got: {pair}")
        key, value = pair.split("=", 1)
        if not key:
            raise SystemExit("--query keys cannot be empty")
        query[key] = value
    return query


def build_url(base_url: str, api_path: str, query: dict[str, str] | None = None) -> str:
    base = base_url.rstrip("/") + "/"
    path = api_path.lstrip("/")
    url = urljoin(base, path)
    if query:
        url = f"{url}?{urlencode(query)}"
    return url


def load_config() -> dict[str, str]:
    if not CONFIG_PATH.exists():
        return {}
    try:
        with CONFIG_PATH.open("r", encoding="utf-8") as handle:
            loaded = json.load(handle)
    except (OSError, json.JSONDecodeError):
        return {}
    return loaded if isinstance(loaded, dict) else {}


def save_config(config: dict[str, str | None]) -> None:
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.parent.chmod(0o700)
    with CONFIG_PATH.open("w", encoding="utf-8") as handle:
        json.dump(config, handle, indent=2, sort_keys=True)
        handle.write("\n")
    CONFIG_PATH.chmod(0o600)


def delete_config() -> None:
    try:
        CONFIG_PATH.unlink()
    except FileNotFoundError:
        return


def read_response(response) -> tuple[int, str]:
    body = response.read().decode("utf-8")
    return response.status, body


def print_body(body: str) -> None:
    try:
        parsed = json.loads(body)
    except json.JSONDecodeError:
        print(body)
        return
    print(json.dumps(parsed, indent=2, sort_keys=True))


def request_json(
    method: str,
    url: str,
    *,
    body: dict[str, object] | None = None,
    token: str | None = None,
    timeout: int = 30,
) -> tuple[int, dict[str, object]]:
    data = None if body is None else json.dumps(body).encode("utf-8")
    headers = {"Accept": "application/json", "User-Agent": DEFAULT_USER_AGENT}
    if body is not None:
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"

    request = Request(url, data=data, headers=headers, method=method)
    try:
        with urlopen(request, timeout=timeout) as response:
            status, text = read_response(response)
    except HTTPError as error:
        status = error.code
        text = error.read().decode("utf-8")

    try:
        parsed = json.loads(text) if text else {}
    except json.JSONDecodeError:
        parsed = {"raw": text}
    return status, parsed


def resolve_credentials(args: argparse.Namespace) -> tuple[str | None, str | None]:
    config = load_config()
    base_url = (
        getattr(args, "base_url", None)
        or os.environ.get("STEPS_API_BASE_URL")
        or config.get("base_url")
    )
    token = (
        getattr(args, "token", None)
        or os.environ.get("STEPS_API_TOKEN")
        or config.get("token")
    )
    return base_url, token


def require_credentials(args: argparse.Namespace) -> tuple[str, str]:
    base_url, token = resolve_credentials(args)
    if not base_url:
        print(f"Missing base URL. Run: steps_api.py login --base-url {DEFAULT_BASE_URL}", file=sys.stderr)
        raise SystemExit(2)
    if not token:
        print(f"Missing API token. Run: steps_api.py login --base-url {DEFAULT_BASE_URL}", file=sys.stderr)
        raise SystemExit(2)
    if not token.startswith("stps_"):
        print("API token should start with stps_.", file=sys.stderr)
        raise SystemExit(2)
    return base_url, token


def command_get(args: argparse.Namespace) -> int:
    base_url, token = require_credentials(args)
    url = build_url(base_url, args.path, parse_query(args.query))
    status, parsed = request_json("GET", url, token=token)
    print(json.dumps(parsed, indent=2, sort_keys=True))
    return 0 if 200 <= status < 300 else 1


def command_whoami(args: argparse.Namespace) -> int:
    args.path = "/api/v1/me"
    args.query = []
    return command_get(args)


def command_login(args: argparse.Namespace) -> int:
    base_url = args.base_url or DEFAULT_BASE_URL

    start_url = build_url(base_url, "/api/codex/pairing/start")
    status, started = request_json(
        "POST",
        start_url,
        body={"clientName": args.client_name},
    )
    if status != 200:
        print(json.dumps(started, indent=2, sort_keys=True), file=sys.stderr)
        return 1

    user_code = str(started["userCode"])
    verification_url = str(started["verificationUriComplete"])
    device_code = str(started["deviceCode"])
    interval = int(started.get("interval", 5))
    expires_in = int(started.get("expiresIn", 600))

    print(f"Open this URL to approve Codex API access:\n{verification_url}")
    print(f"Code: {user_code}")
    if not args.no_browser:
        webbrowser.open(verification_url)

    token_url = build_url(base_url, "/api/codex/pairing/token")
    deadline = time.monotonic() + expires_in
    while time.monotonic() < deadline:
        time.sleep(interval)
        poll_status, polled = request_json(
            "POST",
            token_url,
            body={"deviceCode": device_code},
        )
        if poll_status == 202:
            print("Waiting for approval...")
            continue
        if poll_status == 200:
            now = datetime.now(timezone.utc).isoformat()
            save_config(
                {
                    "base_url": args.base_url.rstrip("/"),
                    "created_at": now,
                    "expires_at": polled.get("expiresAt"),
                    "token": polled.get("token"),
                    "token_id": polled.get("tokenId"),
                    "user_email": polled.get("userEmail"),
                }
            )
            mode = stat.S_IMODE(CONFIG_PATH.stat().st_mode)
            if mode != 0o600:
                CONFIG_PATH.chmod(0o600)
            print(f"Saved credentials to {CONFIG_PATH}")
            return 0
        print(json.dumps(polled, indent=2, sort_keys=True), file=sys.stderr)
        return 1

    print("Pairing timed out before approval.", file=sys.stderr)
    return 1


def command_logout(args: argparse.Namespace) -> int:
    base_url, token = resolve_credentials(args)
    if args.revoke:
        if not base_url or not token:
            print("No saved or provided credentials to revoke.", file=sys.stderr)
            return 2
        status, parsed = request_json(
            "POST",
            build_url(base_url, "/api/codex/tokens/current/revoke"),
            token=token,
        )
        if status != 200:
            print(json.dumps(parsed, indent=2, sort_keys=True), file=sys.stderr)
            return 1

    delete_config()
    print("Logged out.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command")

    login = subparsers.add_parser("login", help="Pair Codex through the browser.")
    login.add_argument("--base-url", default=DEFAULT_BASE_URL, help=f"Portal base URL. Defaults to {DEFAULT_BASE_URL}.")
    login.add_argument("--client-name", default="Codex", help="Client name shown in the portal.")
    login.add_argument("--no-browser", action="store_true", help="Print the approval URL without opening a browser.")
    login.set_defaults(func=command_login)

    whoami = subparsers.add_parser("whoami", help="Show the authenticated API principal.")
    whoami.add_argument("--base-url", help="Portal base URL.")
    whoami.add_argument("--token", help="API token. Avoid passing this inline.")
    whoami.set_defaults(func=command_whoami)

    logout = subparsers.add_parser("logout", help="Remove saved credentials.")
    logout.add_argument("--base-url", help="Portal base URL.")
    logout.add_argument("--token", help="API token. Avoid passing this inline.")
    logout.add_argument("--revoke", action="store_true", help="Revoke the current token before removing it locally.")
    logout.set_defaults(func=command_logout)

    return parser


def build_get_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", help="API path, for example /api/v1/me")
    parser.add_argument("--base-url", help="Portal base URL. Defaults to env or saved config.")
    parser.add_argument("--token", help="API token. Defaults to env or saved config.")
    parser.add_argument(
        "--query",
        action="append",
        default=[],
        help="Query parameter as key=value. Repeat for multiple params.",
    )
    return parser


def main() -> int:
    commands = {"login", "whoami", "logout"}
    if len(sys.argv) > 1 and sys.argv[1] in commands:
        parser = build_parser()
        args = parser.parse_args()
        return args.func(args)
    args = build_get_parser().parse_args()
    return command_get(args)


if __name__ == "__main__":
    raise SystemExit(main())
