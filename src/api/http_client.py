"""Shared HTTP helper with timeouts, error mapping and an optional disk cache."""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import requests


class UpstreamError(RuntimeError):
    """Raised when an upstream API call fails or returns unusable data.

    The message names the host and path only, never the query string, so API
    keys passed as query parameters are not leaked into logs or responses.
    """


def _describe(url: str) -> str:
    """Return ``host/path`` for a URL, dropping the query string."""
    parts = urlsplit(url)
    return f"{parts.netloc}{parts.path}"


def _cache_path(cache_dir: Path, url: str, params: dict[str, Any] | None) -> Path:
    """Return the cache file for a request, keyed by a hash of URL and params."""
    key = json.dumps([url, sorted((params or {}).items())], default=str)
    return cache_dir / f"{hashlib.sha256(key.encode()).hexdigest()[:32]}.json"


def get_json(
    url: str,
    *,
    params: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    timeout: float = 15.0,
    cache_dir: Path | None = None,
    cache_ttl: int = 0,
    session: requests.Session | None = None,
) -> Any:
    """GET a URL and decode its JSON body.

    Args:
        url: Request URL.
        params: Query parameters.
        headers: Request headers.
        timeout: Connect/read timeout in seconds.
        cache_dir: If set, responses are cached here and reused while younger
            than ``cache_ttl`` seconds.
        cache_ttl: Cache lifetime in seconds.
        session: Optional ``requests.Session`` to send the request with.

    Returns:
        The decoded JSON body.

    Raises:
        UpstreamError: On network errors, timeouts, non-2xx responses or a
            body that is not valid JSON.
    """
    cache_file = _cache_path(cache_dir, url, params) if cache_dir else None
    if cache_file and cache_file.exists() and time.time() - cache_file.stat().st_mtime < cache_ttl:
        with cache_file.open() as fh:
            return json.load(fh)

    sender = session or requests
    try:
        response = sender.get(url, params=params, headers=headers, timeout=timeout)
    except requests.RequestException as exc:
        raise UpstreamError(f"Request to {_describe(url)} failed: {type(exc).__name__}") from None

    if not response.ok:
        detail = ""
        try:
            body = response.json()
            if isinstance(body, dict):
                error = body.get("error") if isinstance(body.get("error"), dict) else {}
                message = body.get("message") or error.get("detail")
                if message:
                    detail = f": {message}"
        except ValueError:
            pass
        raise UpstreamError(f"{_describe(url)} returned HTTP {response.status_code}{detail}")

    try:
        data = response.json()
    except ValueError:
        raise UpstreamError(f"{_describe(url)} returned a non-JSON body") from None

    if cache_file:
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        with cache_file.open("w") as fh:
            json.dump(data, fh)
    return data
