# Smithery MCP Servers Scraper starter: research and verification notes

Checked on 2026-12-16 against the live Apify Store API, the Actor package in this repository, public smithery.ai pages and a real Actor run.

## Product facts

- Actor: `benthepythondev/smithery-mcp-servers-scraper` (id `ZouKSmReve4Lb2jiL`), page https://apify.com/benthepythondev/smithery-mcp-servers-scraper
- Live title: "Smithery MCP Servers Scraper - MCP Directory Data"
- Live stats at check time: 143 total runs, 1 total user, public and not deprecated, 0 reviews, 29 SUCCEEDED and 0 failed public runs in the last 30 days
- Input schema: `searchUrls` (array of directory, search or category URLs, default and prefill `https://smithery.ai/`) and `maxResults` (integer, 1 to 1000, default and prefill 10)
- Output: rows with `source`, `kind`, `index`, `title`, `url`, `description`, `input_url` and `source_url`; `company` appears when the source exposes it
- Sample run: `run-sync-get-dataset-items` on 2026-12-16 with `{"searchUrls":["https://smithery.ai/"],"maxResults":3}` returned HTTP 201 and the run `ok4YZhZjGNr5UjlCL` SUCCEEDED with 2 rows (`examples/sample-output.json` keeps both rows with starter derived fields added)

### Live pricing (pay per event, per plan)

| Event | Free | Bronze | Silver | Gold |
| --- | --- | --- | --- | --- |
| `apify-actor-start` | $0.00005 | $0.000045 | $0.0000425 | $0.00004 |
| `apify-default-dataset-item` | $0.0025 | $0.00225 | $0.002125 | $0.002 |

The Free plan price is $2.50 per 1,000 results. The Gold plan price is $2.00 per 1,000 results.

## Competitor comparison (Apify Store, checked 2026-12-16)

| Actor | Pricing (Free) | Users | Runs | Rating |
| --- | --- | --- | --- | --- |
| https://apify.com/maximedupre/smithery-mcp | $0.0009 per server record | 7 | 39 | 0.0 (0 reviews) |
| https://apify.com/coder_luffy/smithery-mcp-registry-scraper | $0.00005 start + $0.002 per result | 3 | 32 | 0.0 (0 reviews) |
| https://apify.com/benthepythondev/smithery-mcp-servers-scraper (this Actor) | $0.00005 start + $0.0025 per result | 1 | 143 | 0.0 (0 reviews) |
| https://apify.com/northbell/mcp-server-registry-scraper | $0.01 start + $0.002 per item | 2 | 93 | 0.0 (0 reviews) |
| https://apify.com/thearchitect0x/mcp-registry-scraper | $0.0005 per result | 2 | 72 | 0.0 (0 reviews) |
| https://apify.com/jungle_synthesizer/mcp-so-server-directory-scraper | $0.1 start + $0.002 per data record | 2 | 196 | 0.0 (0 reviews) |

Most Smithery and MCP registry actors on the Store have few users, no reviews and per-result prices from $0.0005 to $0.0025. Packaging a runnable first command and derived display fields is the difference this starter adds.

## Customer voice

- Cursor forum, 2025-02-13: "Smithery has a lot of potential and it's great they've added Cursor instructions, but I've found it pretty hit or miss so I normal install manually (at least with Claude.)" https://forum.cursor.com/t/smithery-ai-mcp-server-registry/50299/4
- aiagents.org.uk review, 2026-10-16: "The catalogue is huge, but vetting is light and UK detail is thin." https://aiagents.org.uk/smithery-review/

The threads show that developers value Smithery's large catalogue and Cursor setup instructions, and also want reliable details per server. A starter that produces one clean row per listing with a stable slug and separated display text serves that need directly.

## Why a starter for this actor

- Developers looking for MCP server data want a runnable first command, not a blank notebook. This starter makes the first successful output one command: export an Apify token, run one Python or Node.js file, get rows.
- The Actor accepts array inputs and needs no Smithery credentials, so the starter stays a thin, honest client: input validation, a worst-case spending cap, dry-run preview, JSON and CSV output.
- The starter is MIT-licensed, links only to Apify-native docs and smithery.ai itself, and adds a `SKILL.md` so coding agents can discover the repository.

## Data quality notes

Real rows from the verification run show three limits that the README states plainly:

- `title` can concatenate avatar initials, the server name and the card paragraph with no separator, for example "Exa SearchFast, intelligent web search and web crawling..." and "TATavilySearch the web with fast, accurate results...".
- `description` is a page-level blob that can contain text from neighbouring cards, not only the row's own listing.
- `url` uses the `www.smithery.ai` host, and slugs can be mixed case (`/servers/Tavily`) or include an owner path (`/servers/upstash/context7-mcp`).

The starter does not invent splits it cannot prove. It keeps the raw fields unchanged and adds derived fields with strict rules:

## What the starter adds beyond the raw Actor

| Derived field | Rule |
| --- | --- |
| `server_slug` | Lowercased last path segment of `url`, for example `exa` or `context7-mcp` |
| `server_owner` | Middle path segment for `/servers/<owner>/<name>`, for example `upstash`, else null |
| `title_clean` | `title` before the first lower-to-upper word boundary whose suffix is at least 20 characters and appears verbatim in `description`; otherwise the unchanged title |
| `listing_description` | The removed suffix from `title_clean`, or null |
| `display_name` | `title_clean` with a 1 to 4 character uppercase avatar-initials prefix removed when `title_clean` ends with `server_slug`; otherwise `title_clean` |

The CLI also computes a worst-case Free-plan `maxTotalChargeUsd` cap from `maxResults` times the number of URLs, sets `memory=1024` so the start event is one event, deduplicates repeated URLs, and supports JSON and flat CSV output.

## Verified commands

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
python3 python/fetch_smithery.py --url https://smithery.ai/ --max-results 10 --dry-run
node node/fetch_smithery.mjs --url https://smithery.ai/ --max-results 10 --dry-run
```

## Sources

- https://apify.com/benthepythondev/smithery-mcp-servers-scraper
- https://apify.com/benthepythondev/smithery-mcp-servers-scraper.md
- https://apify.com/benthepythondev/smithery-mcp-servers-scraper/api/openapi
- https://smithery.ai/
- https://smithery.ai/docs/api-reference/servers/list-all-servers
- https://forum.cursor.com/t/smithery-ai-mcp-server-registry/50299/4
- https://aiagents.org.uk/smithery-review/
- https://docs.apify.com/api/v2
- https://docs.apify.com/platform/actors/monetize/pay-per-event
