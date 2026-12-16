#!/usr/bin/env python3
"""Zero-dependency CLI starter for the Smithery MCP Servers Scraper Apify Actor.

Usage:
    export APIFY_TOKEN="apify_api_..."
    python3 python/fetch_smithery.py --url https://smithery.ai/ --max-results 10
    python3 python/fetch_smithery.py --url https://smithery.ai/ --csv servers.csv
    python3 python/fetch_smithery.py --dry-run
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import re
import sys
from typing import Any, Dict, List, Optional, Tuple
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen

ACTOR_ID = "benthepythondev~smithery-mcp-servers-scraper"
API_BASE = "https://api.apify.com/v2"
PRODUCT_URL = "https://apify.com/benthepythondev/smithery-mcp-servers-scraper"
TOKEN_URL = "https://console.apify.com/settings/integrations"
DEFAULT_URL = "https://smithery.ai/"
MAX_RESULTS_PER_URL = 1000
DEFAULT_MEMORY_MB = 1024
START_EVENT_USD = 0.00005
RESULT_EVENT_USD = 0.0025

INITIALS_RE = re.compile(r"^[A-Z0-9]{1,4}$")

CSV_COLUMNS = [
    "display_name",
    "server_slug",
    "server_owner",
    "title_clean",
    "listing_description",
    "title",
    "url",
    "description",
    "kind",
    "source",
    "index",
    "input_url",
    "source_url",
    "company",
]


def _clean_url(value: Any) -> str:
    text = str(value or "").strip()
    if not text:
        raise ValueError("url must not be empty")
    parsed = urlparse(text)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError(f"url must be an http or https URL: {value!r}")
    return text


def build_input(urls: Optional[List[str]] = None, max_results: int = 10) -> Dict[str, Any]:
    """Build the Actor input, deduplicating URLs and clamping maxResults."""
    raw = urls or [DEFAULT_URL]
    cleaned: List[str] = []
    seen = set()
    for item in raw:
        url = _clean_url(item)
        if url not in seen:
            seen.add(url)
            cleaned.append(url)
    if not cleaned:
        cleaned = [DEFAULT_URL]
    return {
        "searchUrls": cleaned,
        "maxResults": max(1, min(MAX_RESULTS_PER_URL, int(max_results))),
    }


def estimate_cap(actor_input: Dict[str, Any], memory_mb: int = DEFAULT_MEMORY_MB) -> float:
    """Worst-case Free-plan charge: start event plus every requested row."""
    urls = actor_input.get("searchUrls") or []
    max_rows = max(0, int(actor_input.get("maxResults", 0))) * max(1, len(urls))
    start_events = max(1, math.ceil(int(memory_mb) / 1024))
    return round(start_events * START_EVENT_USD + max_rows * RESULT_EVENT_USD, 6)


def build_run_url(
    max_charge_usd: Optional[float] = None,
    timeout_secs: Optional[int] = None,
    memory_mb: Optional[int] = None,
    api_base: str = API_BASE,
) -> str:
    params: Dict[str, Any] = {}
    if max_charge_usd is not None:
        params["maxTotalChargeUsd"] = f"{float(max_charge_usd):.5f}"
    if timeout_secs is not None:
        params["timeout"] = int(timeout_secs)
    if memory_mb is not None:
        params["memory"] = int(memory_mb)
    query = f"?{urlencode(params)}" if params else ""
    return f"{api_base}/acts/{ACTOR_ID}/run-sync-get-dataset-items{query}"


def parse_server_path(url: Any) -> Tuple[Optional[str], Optional[str]]:
    """Return (slug, owner) from a Smithery server URL.

    Paths look like /servers/exa or /servers/upstash/context7-mcp. The last
    segment is the server slug; an optional middle segment is the owner.
    """
    if not isinstance(url, str) or not url.strip():
        return None, None
    try:
        path = urlparse(url).path
    except ValueError:
        return None, None
    parts = [part for part in path.split("/") if part]
    if parts and parts[0].lower() == "servers":
        parts = parts[1:]
    if not parts:
        return None, None
    slug = parts[-1].strip().lower() or None
    owner = parts[-2].strip().lower() if len(parts) >= 2 else None
    return slug, owner


def split_title(title: Any, page_description: Any) -> Tuple[Optional[str], Optional[str]]:
    """Split the card description the Actor concatenates onto the listing title.

    The Actor builds title from an optional avatar-initials span, the h3 server
    name and the card paragraph with no separator. A card paragraph starts at a
    lower-to-upper boundary with no space and appears verbatim in the page
    description blob, so that boundary is used when it is found.
    """
    if not isinstance(title, str) or not title.strip():
        return None, None
    text = title.strip()
    blob = page_description if isinstance(page_description, str) else ""
    for index in range(1, len(text)):
        if text[index - 1].islower() and text[index].isupper():
            suffix = text[index:].strip()
            if len(suffix) >= 20 and suffix in blob:
                return text[:index].strip() or None, suffix or None
    return text, None


def display_name_from(title_clean: Optional[str], slug: Optional[str]) -> Optional[str]:
    """Remove an avatar-initials prefix when the card name ends with the slug."""
    if not title_clean:
        return None
    if slug and title_clean.lower().endswith(slug.lower()) and len(title_clean) > len(slug):
        prefix = title_clean[: len(title_clean) - len(slug)]
        if INITIALS_RE.match(prefix):
            return title_clean[len(prefix):]
    return title_clean


def normalize_row(row: Dict[str, Any]) -> Dict[str, Any]:
    """Keep every Actor field and add derived server and display fields."""
    out = dict(row)
    slug, owner = parse_server_path(out.get("url"))
    title_clean, listing_description = split_title(out.get("title"), out.get("description"))
    out["title_clean"] = title_clean
    out["listing_description"] = listing_description
    out["display_name"] = display_name_from(title_clean, slug)
    out["server_slug"] = slug
    out["server_owner"] = owner
    return out


def flatten_row(row: Dict[str, Any]) -> Dict[str, Any]:
    normal = normalize_row(row)
    flat: Dict[str, Any] = {}
    for column in CSV_COLUMNS:
        value = normal.get(column)
        if isinstance(value, list):
            value = "; ".join(str(item) for item in value)
        elif isinstance(value, dict):
            value = json.dumps(value, ensure_ascii=False)
        flat[column] = value
    return flat


def write_csv(rows: List[Dict[str, Any]], path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for row in rows:
            writer.writerow(flatten_row(row))


def fetch(
    actor_input: Dict[str, Any],
    token: str,
    max_charge_usd: Optional[float] = None,
    timeout_secs: Optional[int] = None,
    memory_mb: Optional[int] = None,
) -> List[Dict[str, Any]]:
    url = build_run_url(
        max_charge_usd=max_charge_usd,
        timeout_secs=timeout_secs,
        memory_mb=memory_mb,
    )
    body = json.dumps(actor_input).encode("utf-8")
    request = Request(
        url,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "starter-smithery-mcp-servers-scraper/1.0",
            "X-IE-Probe": "1",
        },
    )
    try:
        with urlopen(request, timeout=600) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        raise RuntimeError(f"Apify API returned HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"Could not reach the Apify API: {exc.reason}") from exc
    if not isinstance(payload, list):
        raise RuntimeError(f"Unexpected response from the Apify API: {str(payload)[:500]}")
    return payload


def summarize(rows: List[Dict[str, Any]]) -> str:
    if not rows:
        return "0 MCP servers returned"
    return f"{len(rows)} MCP server(s) returned"


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Fetch MCP servers from smithery.ai with the Smithery MCP Servers Scraper Apify Actor.",
        epilog=f"Actor page: {PRODUCT_URL}",
    )
    parser.add_argument("--url", action="append", dest="urls", default=None,
                        help=f"Source URL to scrape; repeat for several (default: {DEFAULT_URL})")
    parser.add_argument("--max-results", type=int, default=10,
                        help="Maximum rows per URL (1-1000, default 10)")
    parser.add_argument("--max-charge", type=float, default=None,
                        help="Apify maxTotalChargeUsd cap; defaults to the computed worst case")
    parser.add_argument("--timeout", type=int, default=None, help="Apify run timeout in seconds")
    parser.add_argument("--memory", type=int, default=DEFAULT_MEMORY_MB,
                        help="Apify run memory in MB (minimum 1024, default 1024)")
    parser.add_argument("--token", default=None,
                        help="Apify token (default: APIFY_TOKEN environment variable)")
    parser.add_argument("--output", default=None, help="Write the full JSON rows to this file")
    parser.add_argument("--csv", dest="csv_path", default=None, help="Write a flat CSV to this file")
    parser.add_argument("--dry-run", action="store_true",
                        help="Print the request without calling Apify")
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    if args.memory < 1024:
        print("Input error: --memory must be at least 1024", file=sys.stderr)
        return 2
    try:
        payload = build_input(urls=args.urls, max_results=args.max_results)
    except ValueError as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2
    computed_cap = estimate_cap(payload, args.memory)
    cap = args.max_charge if args.max_charge is not None else computed_cap
    if cap <= 0:
        print("Input error: --max-charge must be greater than 0", file=sys.stderr)
        return 2
    url = build_run_url(max_charge_usd=cap, timeout_secs=args.timeout, memory_mb=args.memory)
    if args.dry_run:
        print(json.dumps({
            "url": url,
            "input": payload,
            "max_total_charge_usd": cap,
            "estimated_max_charge_usd": computed_cap,
        }, indent=2))
        return 0
    token = args.token or os.environ.get("APIFY_TOKEN", "")
    if not token:
        print(f"Missing APIFY_TOKEN. Get a free token at {TOKEN_URL} and export APIFY_TOKEN.", file=sys.stderr)
        return 2
    try:
        rows = fetch(payload, token, max_charge_usd=cap, timeout_secs=args.timeout, memory_mb=args.memory)
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    normalized = [normalize_row(row) for row in rows]
    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            json.dump(normalized, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
    if args.csv_path:
        write_csv(normalized, args.csv_path)
    if args.output or args.csv_path:
        print(summarize(normalized), file=sys.stderr)
        if args.output:
            print(f"JSON: {args.output}", file=sys.stderr)
        if args.csv_path:
            print(f"CSV: {args.csv_path}", file=sys.stderr)
    else:
        print(json.dumps(normalized, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
