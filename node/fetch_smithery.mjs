#!/usr/bin/env node
// Zero-dependency Node.js 18+ CLI starter for the Smithery MCP Servers Scraper Apify Actor.
//
// Usage:
//   export APIFY_TOKEN="apify_api_..."
//   node node/fetch_smithery.mjs --url https://smithery.ai/ --max-results 10
//   node node/fetch_smithery.mjs --url https://smithery.ai/ --csv servers.csv
//   node node/fetch_smithery.mjs --dry-run

import { writeFile } from "node:fs/promises";

const ACTOR_ID = "benthepythondev~smithery-mcp-servers-scraper";
const API_BASE = "https://api.apify.com/v2";
const PRODUCT_URL = "https://apify.com/benthepythondev/smithery-mcp-servers-scraper";
const TOKEN_URL = "https://console.apify.com/settings/integrations";
const DEFAULT_URL = "https://smithery.ai/";
const MAX_RESULTS_PER_URL = 1000;
const DEFAULT_MEMORY_MB = 1024;
const START_EVENT_USD = 0.00005;
const RESULT_EVENT_USD = 0.0025;
const INITIALS_PATTERN = /^[A-Z0-9]{1,4}$/;

export const CSV_COLUMNS = [
  "display_name", "server_slug", "server_owner", "title_clean", "listing_description",
  "title", "url", "description", "kind", "source", "index", "input_url", "source_url", "company",
];

function cleanUrl(value) {
  const text = String(value ?? "").trim();
  if (!text) throw new Error("url must not be empty");
  let parsed;
  try { parsed = new URL(text); } catch { throw new Error(`url must be an http or https URL: ${value}`); }
  if (!["http:", "https:"].includes(parsed.protocol)) {
    throw new Error(`url must be an http or https URL: ${value}`);
  }
  return text;
}

export function buildInput({ urls = null, maxResults = 10 } = {}) {
  const raw = urls && urls.length ? urls : [DEFAULT_URL];
  const cleaned = [];
  const seen = new Set();
  for (const item of raw) {
    const url = cleanUrl(item);
    if (!seen.has(url)) { seen.add(url); cleaned.push(url); }
  }
  const parsedMax = Math.trunc(Number(maxResults));
  const cleanMax = Number.isFinite(parsedMax) ? parsedMax : 10;
  return {
    searchUrls: cleaned.length ? cleaned : [DEFAULT_URL],
    maxResults: Math.max(1, Math.min(MAX_RESULTS_PER_URL, cleanMax)),
  };
}

export function estimateCap(actorInput, memoryMb = DEFAULT_MEMORY_MB) {
  const urls = actorInput.searchUrls ?? [];
  const maxRows = Math.max(0, Number(actorInput.maxResults ?? 0)) * Math.max(1, urls.length);
  const startEvents = Math.max(1, Math.ceil(Number(memoryMb) / 1024));
  return Math.round((startEvents * START_EVENT_USD + maxRows * RESULT_EVENT_USD) * 1e6) / 1e6;
}

export function buildRunUrl({ maxChargeUsd = null, timeoutSecs = null, memoryMb = null } = {}) {
  const params = new URLSearchParams();
  if (maxChargeUsd !== null && maxChargeUsd !== undefined) params.set("maxTotalChargeUsd", Number(maxChargeUsd).toFixed(5));
  if (timeoutSecs !== null && timeoutSecs !== undefined) params.set("timeout", String(Math.trunc(timeoutSecs)));
  if (memoryMb !== null && memoryMb !== undefined) params.set("memory", String(Math.trunc(memoryMb)));
  const query = params.toString();
  return `${API_BASE}/acts/${ACTOR_ID}/run-sync-get-dataset-items${query ? `?${query}` : ""}`;
}

export function parseServerPath(url) {
  if (typeof url !== "string" || !url.trim()) return [null, null];
  let parts;
  try {
    parts = new URL(url).pathname.split("/").filter(Boolean);
  } catch { return [null, null]; }
  if (parts.length && parts[0].toLowerCase() === "servers") parts = parts.slice(1);
  if (!parts.length) return [null, null];
  const slug = parts[parts.length - 1].trim().toLowerCase() || null;
  const owner = parts.length >= 2 ? parts[parts.length - 2].trim().toLowerCase() : null;
  return [slug, owner];
}

export function splitTitle(title, pageDescription) {
  if (typeof title !== "string" || !title.trim()) return [null, null];
  const text = title.trim();
  const blob = typeof pageDescription === "string" ? pageDescription : "";
  for (let index = 1; index < text.length; index += 1) {
    const previous = text[index - 1];
    const current = text[index];
    if (previous === previous.toLowerCase() && previous !== previous.toUpperCase()
        && current === current.toUpperCase() && current !== current.toLowerCase()) {
      const suffix = text.slice(index).trim();
      if (suffix.length >= 20 && blob.includes(suffix)) {
        return [text.slice(0, index).trim() || null, suffix || null];
      }
    }
  }
  return [text, null];
}

export function displayNameFrom(titleClean, slug) {
  if (!titleClean) return null;
  if (slug && titleClean.toLowerCase().endsWith(slug.toLowerCase()) && titleClean.length > slug.length) {
    const prefix = titleClean.slice(0, titleClean.length - slug.length);
    if (INITIALS_PATTERN.test(prefix)) return titleClean.slice(prefix.length);
  }
  return titleClean;
}

export function normalizeRow(row) {
  const [slug, owner] = parseServerPath(row.url);
  const [titleClean, listingDescription] = splitTitle(row.title, row.description);
  return {
    ...row,
    title_clean: titleClean,
    listing_description: listingDescription,
    display_name: displayNameFrom(titleClean, slug),
    server_slug: slug,
    server_owner: owner,
  };
}

export function flattenRow(row) {
  const normal = normalizeRow(row);
  const flat = {};
  for (const column of CSV_COLUMNS) {
    let value = normal[column];
    if (Array.isArray(value)) value = value.join("; ");
    else if (value && typeof value === "object") value = JSON.stringify(value);
    flat[column] = value ?? null;
  }
  return flat;
}

function csvCell(value) {
  if (value === null || value === undefined) return "";
  const text = String(value);
  return /[",\n\r]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
}

export function toCsv(rows) {
  const lines = [CSV_COLUMNS.join(",")];
  for (const row of rows) {
    const flat = flattenRow(row);
    lines.push(CSV_COLUMNS.map((column) => csvCell(flat[column])).join(","));
  }
  return `${lines.join("\n")}\n`;
}

export async function fetchRows(actorInput, token, { maxChargeUsd = null, timeoutSecs = null, memoryMb = null } = {}) {
  const url = buildRunUrl({ maxChargeUsd, timeoutSecs, memoryMb });
  const response = await fetch(url, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
      "Content-Type": "application/json",
      "User-Agent": "starter-smithery-mcp-servers-scraper/1.0",
      "X-IE-Probe": "1",
    },
    body: JSON.stringify(actorInput),
  });
  if (!response.ok) {
    const detail = (await response.text()).slice(0, 500);
    throw new Error(`Apify API returned HTTP ${response.status}: ${detail}`);
  }
  const payload = await response.json();
  if (!Array.isArray(payload)) throw new Error(`Unexpected response from the Apify API: ${JSON.stringify(payload).slice(0, 500)}`);
  return payload;
}

function summarize(rows) {
  return rows.length === 0 ? "0 MCP servers returned" : `${rows.length} MCP server(s) returned`;
}

function parseArgs(argv) {
  const args = {
    urls: [], maxResults: 10, maxCharge: null, timeout: null,
    memory: DEFAULT_MEMORY_MB, token: null, output: null, csv: null, dryRun: false,
  };
  for (let i = 0; i < argv.length; i += 1) {
    const flag = argv[i];
    const next = () => {
      if (i + 1 >= argv.length) throw new Error(`Missing value for ${flag}`);
      i += 1;
      return argv[i];
    };
    switch (flag) {
      case "--url": args.urls.push(next()); break;
      case "--max-results": args.maxResults = Number(next()); break;
      case "--max-charge": args.maxCharge = Number(next()); break;
      case "--timeout": args.timeout = Number(next()); break;
      case "--memory": args.memory = Number(next()); break;
      case "--token": args.token = next(); break;
      case "--output": args.output = next(); break;
      case "--csv": args.csv = next(); break;
      case "--dry-run": args.dryRun = true; break;
      case "--help":
      case "-h": args.help = true; break;
      default: throw new Error(`Unknown option: ${flag}`);
    }
  }
  return args;
}

const HELP = `Fetch MCP servers from smithery.ai with the Smithery MCP Servers Scraper Apify Actor.

Options:
  --url <url>           Source URL to scrape; repeat for several (default ${DEFAULT_URL})
  --max-results <n>     Maximum rows per URL (1-1000, default 10)
  --max-charge <usd>    Apify maxTotalChargeUsd cap; defaults to the computed worst case
  --timeout <secs>      Apify run timeout
  --memory <mb>         Apify memory in MB (minimum 1024, default 1024)
  --token <token>       Apify token (default APIFY_TOKEN environment variable)
  --output <file>       Write full JSON rows to a file
  --csv <file>          Write a flat CSV to a file
  --dry-run             Print the request without calling Apify

Actor page: ${PRODUCT_URL}
`;

export async function main(argv = process.argv.slice(2)) {
  let args;
  try { args = parseArgs(argv); } catch (error) {
    console.error(`Input error: ${error.message}`);
    return 2;
  }
  if (args.help) { console.log(HELP); return 0; }
  if (!Number.isFinite(args.memory) || args.memory < 1024) {
    console.error("Input error: --memory must be at least 1024");
    return 2;
  }
  let payload;
  try {
    payload = buildInput({
      urls: args.urls.length ? args.urls : null,
      maxResults: Number.isFinite(args.maxResults) ? args.maxResults : 10,
    });
  } catch (error) {
    console.error(`Input error: ${error.message}`);
    return 2;
  }
  const computedCap = estimateCap(payload, args.memory);
  const cap = args.maxCharge !== null ? args.maxCharge : computedCap;
  if (!Number.isFinite(cap) || cap <= 0) {
    console.error("Input error: --max-charge must be greater than 0");
    return 2;
  }
  const url = buildRunUrl({ maxChargeUsd: cap, timeoutSecs: args.timeout, memoryMb: args.memory });
  if (args.dryRun) {
    console.log(JSON.stringify({ url, input: payload, max_total_charge_usd: cap, estimated_max_charge_usd: computedCap }, null, 2));
    return 0;
  }
  const token = args.token ?? process.env.APIFY_TOKEN ?? "";
  if (!token) {
    console.error(`Missing APIFY_TOKEN. Get a free token at ${TOKEN_URL} and export APIFY_TOKEN.`);
    return 2;
  }
  let rows;
  try {
    rows = await fetchRows(payload, token, { maxChargeUsd: cap, timeoutSecs: args.timeout, memoryMb: args.memory });
  } catch (error) {
    console.error(error.message);
    return 1;
  }
  const normalized = rows.map(normalizeRow);
  if (args.output) await writeFile(args.output, `${JSON.stringify(normalized, null, 2)}\n`, "utf8");
  if (args.csv) await writeFile(args.csv, toCsv(normalized), "utf8");
  if (args.output || args.csv) {
    console.error(summarize(normalized));
    if (args.output) console.error(`JSON: ${args.output}`);
    if (args.csv) console.error(`CSV: ${args.csv}`);
  } else {
    console.log(JSON.stringify(normalized, null, 2));
  }
  return 0;
}

const isMain = process.argv[1] && import.meta.url === new URL(`file://${process.argv[1]}`).href;
if (isMain) {
  main().then((code) => { process.exitCode = code; }).catch((error) => {
    console.error(error.message);
    process.exitCode = 1;
  });
}
