#!/usr/bin/env python3
"""Fetch live GitHub stats for Bhupendrakumar20 and regenerate assets/stats.svg."""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "Bhupendrakumar20")
TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()
OUTPUT_PATH = Path(__file__).resolve().parent.parent / "assets" / "stats.svg"

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    repositories(privacy: PUBLIC, ownerAffiliations: OWNER) {
      totalCount
    }
    pullRequests {
      totalCount
    }
    issues {
      totalCount
    }
    contributionsCollection {
      totalCommitContributions
    }
  }
}
""".strip()


def _headers() -> dict[str, str]:
    headers = {
        "User-Agent": f"{USERNAME}-profile-stats",
        "Accept": "application/vnd.github+json",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    return headers


def _http_json(url: str, data: bytes | None = None) -> dict:
    req = urllib.request.Request(url, data=data, headers=_headers(), method="POST" if data else "GET")
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_stats() -> dict[str, int]:
    if TOKEN:
        payload = json.dumps({"query": GRAPHQL_QUERY, "variables": {"login": USERNAME}}).encode("utf-8")
        result = _http_json("https://api.github.com/graphql", data=payload)
        if "errors" in result:
            raise RuntimeError(f"GraphQL error: {result['errors']}")
        user = result["data"]["user"]
        return {
            "prs": int(user["pullRequests"]["totalCount"]),
            "issues": int(user["issues"]["totalCount"]),
            "repos": int(user["repositories"]["totalCount"]),
            "commits": int(user["contributionsCollection"]["totalCommitContributions"]),
        }

    # Unauthenticated fallback (public repos/PRs/issues only)
    user = _http_json(f"https://api.github.com/users/{USERNAME}")
    prs = _http_json(f"https://api.github.com/search/issues?q=author:{USERNAME}+type:pr")["total_count"]
    issues = _http_json(f"https://api.github.com/search/issues?q=author:{USERNAME}+type:issue")["total_count"]
    return {
        "prs": int(prs),
        "issues": int(issues),
        "repos": int(user["public_repos"]),
        "commits": 0,
    }


def render_svg(stats: dict[str, int]) -> str:
    updated = datetime.now(timezone.utc).strftime("%b %d, %Y")
    # Progress arc out of 277px circumference (scales smoothly toward 100 PRs)
    circumference = 277
    ratio = min(max(stats["prs"] / 100.0, 0.08), 1.0)
    dash = round(circumference * ratio)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 495 195" width="495" height="195" role="img" aria-label="Bhupendra Kumar GitHub Stats">
  <defs>
    <linearGradient id="bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#0d1117"/>
      <stop offset="100%" stop-color="#111827"/>
    </linearGradient>
    <linearGradient id="accent" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#38bdf8"/>
      <stop offset="50%" stop-color="#818cf8"/>
      <stop offset="100%" stop-color="#34d399"/>
    </linearGradient>
    <linearGradient id="ring" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#38bdf8"/>
      <stop offset="100%" stop-color="#34d399"/>
    </linearGradient>
  </defs>

  <rect width="495" height="195" rx="10" fill="url(#bg)" stroke="#30363d" stroke-width="1"/>
  <rect x="24" y="20" width="42" height="3" rx="1.5" fill="url(#accent)"/>

  <!-- Header -->
  <text x="24" y="44" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="18" font-weight="700" fill="#38bdf8">
    Bhupendra's GitHub Stats
  </text>

  <!-- Stats Rows -->
  <g font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="13.5">
    <circle cx="32" cy="78" r="4" fill="#34d399"/>
    <text x="46" y="82.5" font-weight="600" fill="#c9d1d9">Total Pull Requests</text>
    <text x="280" y="82.5" font-weight="700" fill="#f0f6fc" text-anchor="end">{stats["prs"]}</text>

    <circle cx="32" cy="108" r="4" fill="#38bdf8"/>
    <text x="46" y="112.5" font-weight="600" fill="#c9d1d9">Total Issues</text>
    <text x="280" y="112.5" font-weight="700" fill="#f0f6fc" text-anchor="end">{stats["issues"]}</text>

    <circle cx="32" cy="138" r="4" fill="#818cf8"/>
    <text x="46" y="142.5" font-weight="600" fill="#c9d1d9">Public Repositories</text>
    <text x="280" y="142.5" font-weight="700" fill="#f0f6fc" text-anchor="end">{stats["repos"]}</text>

    <circle cx="32" cy="168" r="4" fill="#f2cc60"/>
    <text x="46" y="172.5" font-weight="600" fill="#c9d1d9">Commits (last year)</text>
    <text x="280" y="172.5" font-weight="700" fill="#f0f6fc" text-anchor="end">{stats["commits"]}</text>
  </g>

  <!-- Right Metric Ring -->
  <g transform="translate(396, 108)">
    <circle r="44" fill="none" stroke="#21262d" stroke-width="6"/>
    <circle r="44" fill="none" stroke="url(#ring)" stroke-width="6" stroke-linecap="round" stroke-dasharray="{dash} {circumference}" transform="rotate(-90)"/>
    <text y="-2" text-anchor="middle" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif" font-size="24" font-weight="800" fill="#f0f6fc">{stats["prs"]}</text>
    <text y="16" text-anchor="middle" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif" font-size="11" font-weight="600" fill="#8b949e">PRs</text>
  </g>

  <text x="475" y="182" text-anchor="end" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif" font-size="9.5" fill="#6e7681">
    Auto-updated · {updated}
  </text>
</svg>
"""


def main() -> int:
    try:
        stats = fetch_stats()
    except (urllib.error.URLError, RuntimeError, KeyError, json.JSONDecodeError) as exc:
        print(f"Failed to fetch GitHub stats: {exc}", file=sys.stderr)
        return 1

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(render_svg(stats), encoding="utf-8")
    print(f"Updated {OUTPUT_PATH} with {stats}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
