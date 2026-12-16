---
name: smithery-mcp-servers-scraper-starter
description: Fetch MCP server listings from smithery.ai directory, search or category pages with the Smithery MCP Servers Scraper Apify Actor, returning structured rows with title, server URL, description, source fields and derived display_name, server_slug, server_owner, title_clean and listing_description fields. Use for MCP marketplace research, Smithery server discovery, competitor directory tracking and CSV exports of MCP servers.
---

# Smithery MCP Servers Scraper Starter

## What this skill does

This skill runs the public [Smithery MCP Servers Scraper Apify Actor](https://apify.com/benthepythondev/smithery-mcp-servers-scraper) and returns structured rows for public MCP server listings on smithery.ai. Each row carries `title`, `url`, `description`, `kind`, `source`, `index`, `input_url` and `source_url`, plus `company` when exposed, and the starter adds `display_name`, `server_slug`, `server_owner`, `title_clean` and `listing_description`. No smithery.ai account, login or browser is needed.

Use it when a task asks for MCP servers from smithery.ai, directory or category exports, or repeated snapshots to compare new and removed listings. Do not use it for private pages or authenticated Smithery APIs: the Actor reads public listing pages only. Titles can concatenate avatar initials, server name and card paragraph, and `description` can contain text from several cards.

## Setup

1. Get an Apify API token from [Apify Console](https://console.apify.com/settings/integrations) and export it as `APIFY_TOKEN`.
2. Run the bundled starter from this repository:

```bash
python3 python/fetch_smithery.py --url https://smithery.ai/ --max-results 10 --csv servers.csv
```

3. Or call the Actor directly:

```bash
curl -sS -X POST "https://api.apify.com/v2/acts/benthepythondev~smithery-mcp-servers-scraper/run-sync-get-dataset-items?maxTotalChargeUsd=0.02505&memory=1024" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -H "X-IE-Probe: 1" \
  -d '{"searchUrls":["https://smithery.ai/"],"maxResults":10}'
```

## Inputs

| Field | Type | Notes |
| --- | --- | --- |
| `searchUrls` | array of strings | Directory, search or category URLs to scrape; starter default `https://smithery.ai/`; repeat `--url` for several |
| `maxResults` | integer | Rows per URL, 1 to 1000; Actor and starter default 10 |

## Output fields

| Field | Meaning |
| --- | --- |
| `title`, `url`, `description` | Raw card title, server listing URL and page-level description blob |
| `kind`, `source`, `index` | Source type, actor identifier and row position |
| `input_url`, `source_url` | URL provided and final URL after redirects |
| `company` | Publisher when the source exposes it |
| `server_slug` | Starter-derived lowercased last path segment of `url` |
| `server_owner` | Starter-derived owner segment in `/servers/<owner>/<name>`, else null |
| `title_clean` | Starter-derived title without the card paragraph when verified |
| `listing_description` | Starter-derived card paragraph, or null |
| `display_name` | Starter-derived `title_clean` without a short avatar-initials prefix that matches the slug |

## Cost rule

The Free Apify plan charges $0.0025 per result ($2.50 per 1,000 results) plus a $0.00005 Actor Start event. Higher plans pay from $0.002 per result. Keep `maxResults` small for exploration, pass `maxTotalChargeUsd`, and inspect the request with `--dry-run` before spending. Use `memory=1024` so the start event is charged once.

## Files

- `python/fetch_smithery.py` and `node/fetch_smithery.mjs`: zero-dependency CLIs with `--dry-run`, `--output` and `--csv`
- `examples/sample-input.json` and `examples/sample-output.json`: real rows from a live run on 2026-12-16
- `docs/starter-research.md`: live pricing, competitor comparison and verification notes
- `llms.txt`: compact repository map
