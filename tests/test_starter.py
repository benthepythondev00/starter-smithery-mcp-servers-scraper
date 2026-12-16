import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

import fetch_smithery  # noqa: E402

DERIVED = ("title_clean", "listing_description", "display_name", "server_slug", "server_owner")
SAMPLE_ROWS = json.loads((ROOT / "examples" / "sample-output.json").read_text(encoding="utf-8"))


def raw_row(row):
    return {key: value for key, value in row.items() if key not in DERIVED}


class SmitheryStarterTests(unittest.TestCase):
    def test_build_input_defaults_and_clamps(self) -> None:
        payload = fetch_smithery.build_input()
        self.assertEqual(payload["searchUrls"], ["https://smithery.ai/"])
        self.assertEqual(payload["maxResults"], 10)

        payload = fetch_smithery.build_input(
            urls=[" https://smithery.ai/ ", "https://smithery.ai/", "https://smithery.ai/servers"],
            max_results=5000,
        )
        self.assertEqual(payload["searchUrls"], ["https://smithery.ai/", "https://smithery.ai/servers"])
        self.assertEqual(payload["maxResults"], 1000)

        payload = fetch_smithery.build_input(max_results=0)
        self.assertEqual(payload["maxResults"], 1)

    def test_build_input_validates_urls(self) -> None:
        with self.assertRaises(ValueError):
            fetch_smithery.build_input(urls=["not-a-url"])
        with self.assertRaises(ValueError):
            fetch_smithery.build_input(urls=["ftp://smithery.ai/"])
        with self.assertRaises(ValueError):
            fetch_smithery.build_input(urls=[""])

    def test_estimate_cap_and_run_url(self) -> None:
        payload = fetch_smithery.build_input(max_results=10)
        self.assertAlmostEqual(fetch_smithery.estimate_cap(payload), 0.02505, places=6)
        payload = fetch_smithery.build_input(
            urls=["https://smithery.ai/", "https://smithery.ai/servers"], max_results=3
        )
        self.assertAlmostEqual(fetch_smithery.estimate_cap(payload), 0.01505, places=6)
        self.assertAlmostEqual(fetch_smithery.estimate_cap(payload, memory_mb=2048), 0.0151, places=6)
        url = fetch_smithery.build_run_url(max_charge_usd=0.02505, memory_mb=1024)
        self.assertIn("/acts/benthepythondev~smithery-mcp-servers-scraper/run-sync-get-dataset-items?", url)
        self.assertIn("maxTotalChargeUsd=0.02505", url)
        self.assertIn("memory=1024", url)

    def test_parse_server_path(self) -> None:
        self.assertEqual(
            fetch_smithery.parse_server_path("https://www.smithery.ai/servers/exa"), ("exa", None)
        )
        self.assertEqual(
            fetch_smithery.parse_server_path("https://www.smithery.ai/servers/upstash/context7-mcp"),
            ("context7-mcp", "upstash"),
        )
        self.assertEqual(
            fetch_smithery.parse_server_path("https://www.smithery.ai/servers/Tavily?tab=tools"),
            ("tavily", None),
        )
        self.assertEqual(fetch_smithery.parse_server_path("https://smithery.ai/servers"), (None, None))
        self.assertEqual(fetch_smithery.parse_server_path(None), (None, None))

    def test_real_exa_row_derives_display_name_and_description(self) -> None:
        row = next(item for item in SAMPLE_ROWS if item["server_slug"] == "exa")
        self.assertEqual(row["display_name"], "Exa Search")
        self.assertEqual(row["title_clean"], "Exa Search")
        self.assertEqual(row["server_owner"], None)
        self.assertTrue(
            row["listing_description"].startswith("Fast, intelligent web search and web crawling.")
        )
        self.assertEqual(fetch_smithery.normalize_row(raw_row(row)), row)

    def test_real_tavily_row_strips_initials_prefix(self) -> None:
        row = next(item for item in SAMPLE_ROWS if item["server_slug"] == "tavily")
        self.assertEqual(row["title_clean"], "TATavily")
        self.assertEqual(row["display_name"], "Tavily")
        self.assertTrue(row["listing_description"].startswith("Search the web with fast, accurate results"))
        self.assertEqual(fetch_smithery.normalize_row(raw_row(row)), row)

    def test_derived_fields_handle_missing_values(self) -> None:
        missing = fetch_smithery.normalize_row({"title": "Plain title"})
        self.assertEqual(missing["title_clean"], "Plain title")
        self.assertEqual(missing["display_name"], "Plain title")
        self.assertIsNone(missing["listing_description"])
        self.assertIsNone(missing["server_slug"])
        self.assertIsNone(missing["server_owner"])

        body = fetch_smithery.normalize_row(
            {
                "title": "NotesFast, accurate search results for docs and APIs",
                "description": "Unrelated page text without the card paragraph.",
                "url": "https://www.smithery.ai/servers/notes",
            }
        )
        self.assertEqual(body["title_clean"], "NotesFast, accurate search results for docs and APIs")
        self.assertIsNone(body["listing_description"])
        self.assertEqual(body["display_name"], body["title_clean"])

    def test_csv_output_keeps_all_columns(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "servers.csv"
            fetch_smithery.write_csv(SAMPLE_ROWS, str(path))
            with path.open(encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["display_name"], "Exa Search")
        self.assertEqual(rows[1]["display_name"], "Tavily")
        self.assertEqual(rows[1]["server_slug"], "tavily")
        self.assertEqual(rows[1]["url"], "https://www.smithery.ai/servers/Tavily")

    def test_python_cli_dry_run(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(ROOT / "python" / "fetch_smithery.py"), "--dry-run"],
            capture_output=True, text=True, check=True,
        )
        preview = json.loads(proc.stdout)
        self.assertEqual(preview["input"]["searchUrls"], ["https://smithery.ai/"])
        self.assertEqual(preview["input"]["maxResults"], 10)
        self.assertAlmostEqual(preview["max_total_charge_usd"], 0.02505, places=6)

    def test_node_cli_dry_run(self) -> None:
        proc = subprocess.run(
            ["node", str(ROOT / "node" / "fetch_smithery.mjs"), "--dry-run"],
            capture_output=True, text=True, check=True,
        )
        preview = json.loads(proc.stdout)
        self.assertEqual(preview["input"]["searchUrls"], ["https://smithery.ai/"])
        self.assertAlmostEqual(preview["max_total_charge_usd"], 0.02505, places=6)
        self.assertIn("memory=1024", preview["url"])

    def test_cli_rejects_invalid_inputs(self) -> None:
        py = [sys.executable, str(ROOT / "python" / "fetch_smithery.py")]
        low_memory = subprocess.run(py + ["--memory", "512", "--dry-run"], capture_output=True, text=True)
        self.assertEqual(low_memory.returncode, 2)
        self.assertIn("--memory must be at least 1024", low_memory.stderr)
        bad_url = subprocess.run(py + ["--url", "not-a-url", "--dry-run"], capture_output=True, text=True)
        self.assertEqual(bad_url.returncode, 2)
        self.assertIn("http or https URL", bad_url.stderr)
        node_bad = subprocess.run(
            ["node", str(ROOT / "node" / "fetch_smithery.mjs"), "--memory", "512", "--dry-run"],
            capture_output=True, text=True,
        )
        self.assertEqual(node_bad.returncode, 2)

    def test_snapshot_and_schema_contract(self) -> None:
        snapshot = json.loads((ROOT / "schema" / "actor-snapshot.json").read_text(encoding="utf-8"))
        schema = json.loads((ROOT / "schema" / "input-schema.json").read_text(encoding="utf-8"))
        self.assertEqual(snapshot["actor"]["id"], "ZouKSmReve4Lb2jiL")
        self.assertEqual(snapshot["actor"]["fullName"], "benthepythondev/smithery-mcp-servers-scraper")
        self.assertEqual(snapshot["pricing"]["apify-default-dataset-item"]["FREE"], 0.0025)
        self.assertEqual(snapshot["pricing"]["apify-actor-start"]["FREE"], 0.00005)
        self.assertEqual(set(schema["properties"]), {"searchUrls", "maxResults"})
        self.assertEqual(schema["properties"]["searchUrls"]["prefill"], ["https://smithery.ai/"])
        for row in SAMPLE_ROWS:
            flat = fetch_smithery.flatten_row(row)
            for column in fetch_smithery.CSV_COLUMNS:
                self.assertIn(column, flat)


if __name__ == "__main__":
    unittest.main()
