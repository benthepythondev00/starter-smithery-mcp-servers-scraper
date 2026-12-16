# Smithery MCP Servers Scraper Starter: Python and Node.js CLI for MCP Directory Data

Run the [Smithery MCP Servers Scraper Apify Actor](https://apify.com/benthepythondev/smithery-mcp-servers-scraper) from a terminal with zero third-party dependencies. Give it one or more smithery.ai directory, search or category URLs and get structured rows for the public MCP server listings on those pages: server URL, raw title, page description, source fields and derived display fields for each listing. Python 3.9+ and Node.js 18+ clients share the same flags. You need a free Apify API token, and no smithery.ai account, login or browser.

## Quick start

1. Create a free Apify account and copy an API token from [Apify Console - API and Integrations](https://console.apify.com/settings/integrations). The Apify Free plan includes a monthly usage credit (see [Apify pricing](https://apify.com/pricing)).
2. Export the token in your shell:

```bash
export APIFY_TOKEN="apify_api_..."
```

3. Fetch the first 10 MCP server rows from the smithery.ai front page with Python:

```bash
python3 python/fetch_smithery.py --url https://smithery.ai/ --max-results 10
```

4. Or run the same query with Node.js 18+:

```bash
node node/fetch_smithery.mjs --url https://smithery.ai/ --max-results 10
```

Both commands print a JSON array of server rows. Add `--csv servers.csv` for a spreadsheet file, or `--output servers.json` to save the rows.

### curl equivalent

```bash
curl -sS -X POST "https://api.apify.com/v2/acts/benthepythondev~smithery-mcp-servers-scraper/run-sync-get-dataset-items?maxTotalChargeUsd=0.02505&memory=1024" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -H "X-IE-Probe: 1" \
  -d '{"searchUrls":["https://smithery.ai/"],"maxResults":10}'
```

## What is included

| File | Purpose |
| --- | --- |
| `python/fetch_smithery.py` | Zero-dependency Python CLI for `run-sync-get-dataset-items`, with JSON and CSV output |
| `node/fetch_smithery.mjs` | Zero-dependency Node.js 18+ ESM CLI with the same flags |
| `examples/sample-input.json` | Ready input for the smithery.ai front page with 2 rows per URL |
| `examples/sample-output.json` | Two real rows from a live run on December 16, 2026, with starter derived fields added |
| `tests/test_starter.py` | Offline tests for input mapping, derived fields, CSV output, both CLIs in dry-run mode and the snapshot contract |
| `docs/starter-research.md` | Live pricing, competitor comparison, customer voice and verification notes |
| `schema/input-schema.json` | Input schema copied from the Actor package |
| `schema/dataset-schema.json` | Dataset view schema copied from the Actor package |
| `schema/output-schema.json` | Output schema copied from the Actor package |
| `schema/actor-snapshot.json` | Live actor identity, per-plan pricing and sample run snapshot |
| `skills/smithery-mcp-servers-scraper-starter/SKILL.md` | Agent Skill for coding assistants |
| `llms.txt` | Short machine-readable map for coding agents |

## CLI options

| Option | Python | Node.js | Description |
| --- | --- | --- | --- |
| URL | `--url https://smithery.ai/` | `--url https://smithery.ai/` | Directory, search or category URL to scrape. Repeat the flag for several URLs (default: `https://smithery.ai/`) |
| Max results | `--max-results 10` | `--max-results 10` | Maximum rows per URL, 1 to 1000 (default: 10) |
| Spending cap | `--max-charge 0.05` | `--max-charge 0.05` | Sent as Apify `maxTotalChargeUsd`. Default: computed worst case from URLs, `maxResults` and memory |
| Timeout | `--timeout 120` | `--timeout 120` | Apify run timeout in seconds |
| Memory | `--memory 1024` | `--memory 1024` | Apify run memory in MB (minimum 1024, default 1024) |
| JSON file | `--output rows.json` | `--output rows.json` | Write full rows to a file |
| CSV file | `--csv rows.csv` | `--csv rows.csv` | Write the flat server table |
| Dry run | `--dry-run` | `--dry-run` | Print the exact request, input and charge cap without calling Apify |

Examples:

```bash
# Front page servers saved as CSV
python3 python/fetch_smithery.py --url https://smithery.ai/ --max-results 25 --csv servers.csv

# Two source URLs with a spending cap
python3 python/fetch_smithery.py --url https://smithery.ai/ --url https://smithery.ai/servers --max-results 20 --max-charge 0.15 --csv servers.csv

# Full JSON output with Node.js
node node/fetch_smithery.mjs --url https://smithery.ai/ --max-results 15 --output servers.json

# Check the request without spending anything
python3 python/fetch_smithery.py --url https://smithery.ai/ --max-results 10 --dry-run
```

## Output fields

The Actor returns one row per matched listing link with these fields:

| Field | Meaning |
| --- | --- |
| `title` | Raw concatenated card text. It can start with avatar initials and include the card paragraph, for example `TATavilySearch the web...` |
| `url` | Absolute URL of the server listing, for example `https://www.smithery.ai/servers/exa` or `https://www.smithery.ai/servers/upstash/context7-mcp` |
| `description` | Page-level description blob collected from the page. It can contain text from several cards, not only the row's own card |
| `kind` | High-level source type, `MCP servers` for this Actor |
| `source` | Actor source identifier, `smithery-mcp-servers-scraper` |
| `index` | Row position within the run |
| `input_url` | URL you provided in the Actor input |
| `source_url` | Final page URL fetched after redirects, for example `https://www.smithery.ai/` |
| `company` | Company, vendor or publisher when the source exposes it |

The starter keeps every Actor field and adds five derived fields:

| Field | Rule |
| --- | --- |
| `server_slug` | Last path segment of `url`, lowercased, for example `exa`, `tavily` or `context7-mcp` |
| `server_owner` | Middle path segment when the URL has the `/servers/<owner>/<name>` form, for example `upstash`, else null |
| `title_clean` | Raw `title` with the card paragraph removed at a verified lower-to-upper word boundary, for example `Exa Search` or `TATavily` |
| `listing_description` | The removed card paragraph, or null when no verified boundary was found |
| `display_name` | `title_clean` with a short avatar-initials prefix removed when the name ends with `server_slug`, for example `Tavily`; otherwise `title_clean` |

The CSV column order is: `display_name, server_slug, server_owner, title_clean, listing_description, title, url, description, kind, source, index, input_url, source_url, company`. Arrays are joined with `; ` in CSV cells.

## Real output

These rows came from a live run on December 16, 2026 (run `ok4YZhZjGNr5UjlCL`) with input `{"searchUrls":["https://smithery.ai/"],"maxResults":3}`. The run SUCCEEDED and returned 2 rows. `sample-output.json` keeps both rows with the derived fields added.

| `display_name` | `server_slug` | `title_clean` | `url` |
| --- | --- | --- | --- |
| Exa Search | `exa` | `Exa Search` | `https://www.smithery.ai/servers/exa` |
| Tavily | `tavily` | `TATavily` | `https://www.smithery.ai/servers/Tavily` |

The raw Exa row starts with `Exa Search` followed immediately by `Fast, intelligent web search and web crawling. Get fresh information about libraries, APIs, and SDKs.` The starter splits those into `title_clean` and `listing_description`. The raw Tavily row starts with the avatar initials `TA`, then `Tavily`, then the paragraph `Search the web with fast, accurate results optimized for AI...`; the starter derives `display_name` `Tavily`.

## Cost and spending caps

The Actor uses pay-per-event pricing. On the Free plan each default dataset result costs `$0.0025` (`$2.50` per 1,000 results) and each Actor start event costs `$0.00005`. Higher plans get lower event prices:

| Event | Free | Bronze | Silver | Gold |
| --- | --- | --- | --- | --- |
| `apify-actor-start` | $0.00005 | $0.000045 | $0.0000425 | $0.00004 |
| `apify-default-dataset-item` | $0.0025 | $0.00225 | $0.002125 | $0.002 |

The CLI computes a worst-case Free-plan cap: `ceil(memory / 1024) * $0.00005 + len(searchUrls) * maxResults * $0.0025`. For one URL, 10 results and `memory=1024`, that is `$0.02505`. The cap is passed as `maxTotalChargeUsd` so a run cannot spend more than expected. `memory=1024` keeps the start event at one event; larger memory raises it.

## Data quality notes

- The Actor extracts `title` from the full card link text with no separator, so avatar initials, server name and card paragraph can run together. The starter removes only a paragraph it can verify against the page description blob and only initials that match the URL slug; it does not guess splits for other rows.
- `description` is page-wide text and can include neighbouring cards. For a short per-listing description use `listing_description` when present, and deduplicate rows by `server_url` or `server_slug` plus `server_owner`.
- smithery.ai redirects bare `smithery.ai` URLs to `www.smithery.ai`, so `url` and `source_url` normally use the `www` host.
- Slugs are case-sensitive in Smithery URLs (`/servers/Tavily`), so `server_slug` is lowercased for stable joins while `url` is kept exactly as returned.
- Some listings live under an owner path such as `/servers/upstash/context7-mcp`. `server_owner` exposes that segment when present.

## FAQ

**Does this Actor need a Smithery account or API key?** No. The Actor reads public smithery.ai pages with direct HTTP requests. You only need an Apify API token to run the Actor.

**How many servers can one run return?** Set `maxResults` from 1 to 1000 per input URL. The default is 10, which keeps health checks fast and cheap. Repeat `--url` to process several directory or category pages in one run.

**Why does the title contain extra text?** The Actor joins every text node inside a listing card. The starter adds `title_clean`, `listing_description` and `display_name` for easier display and joins.

**How do I avoid surprise charges?** Run with `--dry-run` first to see the exact input and cap, pass `maxTotalChargeUsd` through `--max-charge`, keep `maxResults` small for tests, and use `memory=1024` so the start event is charged once.

**Can I export to CSV or Excel?** Yes. Add `--csv servers.csv` in either CLI, or download the dataset as JSON, CSV, Excel or XML from the Apify Console.

**Can I schedule the Actor?** Yes. Save an Apify Task or schedule with your preferred URLs and `maxResults`, then compare runs to find new or removed listings.

**What if a page changes its markup?** The Actor combines JSON-LD, structured JSON and semantic link extraction. Rerun a small sample first when a source changes, and open an Actor issue with the run ID and input if a field stops populating.

## Support and attribution

- Actor page: https://apify.com/benthepythondev/smithery-mcp-servers-scraper
- Actor OpenAPI: https://apify.com/benthepythondev/smithery-mcp-servers-scraper/api/openapi
- Apify API docs: https://docs.apify.com/api/v2
- Pay-per-event pricing docs: https://docs.apify.com/platform/actors/monetize/pay-per-event
- Smithery documentation: https://smithery.ai/docs

If this starter saves time, leave a short review on the [Apify Actor page](https://apify.com/benthepythondev/smithery-mcp-servers-scraper) or open an issue with the run ID and public input. Never include tokens or private data in an issue.

**Keywords:** smithery scraper, smithery mcp servers, mcp directory data, mcp server list, smithery.ai api, apify actor cli, mcp registry export, python cli, nodejs cli, CSV export
