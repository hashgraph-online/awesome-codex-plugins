#!/usr/bin/env python3
"""Unit tests for seo-aeo-audit helper scripts (stdlib only).

Run with:
  python3 -I skills/seo-aeo-audit/scripts/tests/test_scripts.py
"""

from __future__ import annotations

import gzip
import http.server
import io
import json
import sys
import tempfile
import threading
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SCRIPTS_DIR))

import handoff_payload
import score_aeo_answers
import site_seo_aeo_check


class RobotsTxtTests(unittest.TestCase):
    def test_specific_crawler_and_longest_match(self) -> None:
        robots = """
        # Global block on admin
        User-agent: *
        Disallow: /admin/
        Allow: /

        User-agent: GPTBot
        Disallow: /

        User-agent: OAI-SearchBot
        Disallow: /pricing
        Allow: /pricing/public

        Sitemap: https://example.com/sitemap.xml
        """
        groups, sitemaps = site_seo_aeo_check.parse_robots_txt(robots)
        self.assertEqual(sitemaps, ["https://example.com/sitemap.xml"])
        self.assertFalse(site_seo_aeo_check.check_robots_allowed(groups, "GPTBot", "/")["allowed"])
        self.assertTrue(site_seo_aeo_check.check_robots_allowed(groups, "OAI-SearchBot", "/")["allowed"])
        self.assertFalse(
            site_seo_aeo_check.check_robots_allowed(groups, "OAI-SearchBot", "/pricing")["allowed"]
        )
        self.assertTrue(
            site_seo_aeo_check.check_robots_allowed(groups, "OAI-SearchBot", "/pricing/public")[
                "allowed"
            ]
        )
        self.assertTrue(
            site_seo_aeo_check.check_robots_allowed(groups, "PerplexityBot", "/blog")["allowed"]
        )
        self.assertFalse(
            site_seo_aeo_check.check_robots_allowed(groups, "PerplexityBot", "/admin/secret")[
                "allowed"
            ]
        )


class HtmlAnalyzerTests(unittest.TestCase):
    def test_extracts_seo_aeo_signals(self) -> None:
        html = """<!doctype html>
        <html>
        <head>
          <title>Northstar Ledger Pricing</title>
          <meta name="description" content="Simple bookkeeping plans for B2B agencies.">
          <link rel="canonical" href="https://northstar.test/pricing">
          <script type="application/ld+json">
            {"@context":"https://schema.org","@type":"SoftwareApplication","name":"Northstar"}
          </script>
          <script type="application/ld+json">{bad json</script>
        </head>
        <body>
          <h1>Transparent pricing</h1>
          <p>Pro plan starts at $99/mo for up to 25 clients. Annual plan is $990 USD.</p>
          <a href="/features">Features</a>
          <a href="https://external.example/docs">External</a>
        </body>
        </html>"""
        res = site_seo_aeo_check.analyze_html_page(
            "https://northstar.test/pricing",
            "https://northstar.test/pricing",
            200,
            {"content-type": "text/html"},
            html,
            "northstar.test",
        )
        self.assertEqual(res["title"], "Northstar Ledger Pricing")
        self.assertEqual(res["h1_count"], 1)
        self.assertTrue(res["canonical_matches_self"])
        self.assertFalse(res["noindex"])
        self.assertEqual(res["jsonld_types"], ["SoftwareApplication"])
        self.assertEqual(res["jsonld_invalid_blocks"], 1)
        self.assertTrue(len(res["price_mentions_in_raw_html"]) >= 1)
        self.assertEqual(res["internal_outlinks_count"], 1)
        self.assertEqual(res["external_outlinks_count"], 1)

    def test_detects_js_only_shell(self) -> None:
        html = '<!doctype html><html><head><title>App</title></head><body><div id="root"></div><script src="/a.js"></script><script src="/b.js"></script><script src="/c.js"></script><script src="/d.js"></script></body></html>'
        res = site_seo_aeo_check.analyze_html_page(
            "https://spa.test/",
            "https://spa.test/",
            200,
            {"content-type": "text/html"},
            html,
            "spa.test",
        )
        self.assertTrue(res["js_only_suspect"])


class SiteBudgetTests(unittest.TestCase):
    def test_decoded_and_transferred_limits(self):
        for limit in (65536, 1500000):
            for encoding in ("gzip", "identity"):
                data = b"page " * (limit // 5 + 1)
                wire = gzip.compress(data) if encoding == "gzip" else data
                body, clipped = site_seo_aeo_check.read_body(io.BytesIO(wire), encoding, limit)
                self.assertTrue(clipped)
                self.assertEqual(body, data[:limit])
        small = gzip.compress(b"small page")
        self.assertEqual(site_seo_aeo_check.read_body(io.BytesIO(small), "gzip", 80), (b"small page", False))

    def test_only_the_selected_site(self):
        base = "https://example.com"
        self.assertTrue(site_seo_aeo_check.same_origin(base + "/pricing", base))
        for other in ("https://other.example", "http://example.com", "https://example.com:9000"):
            self.assertFalse(site_seo_aeo_check.same_origin(other, base))
            self.assertIsNone(site_seo_aeo_check.SiteRedirects(base).redirect_request(
                None, None, 302, "Found", {}, other
            ))

    def test_rejects_credentials_without_echoing_secret(self):
        with self.assertRaises(ValueError) as ctx:
            site_seo_aeo_check.normalize_origin("https://alice:supersecret@example.com")
        self.assertNotIn("supersecret", str(ctx.exception))
        self.assertNotIn("alice", str(ctx.exception))


class LiveLocalCrawlTests(unittest.TestCase):
    def test_full_local_site_check(self) -> None:
        pages = {
            "/robots.txt": (200, "text/plain", "User-agent: *\nAllow: /\nUser-agent: GPTBot\nDisallow: /\nSitemap: http://127.0.0.1:{port}/sitemap.xml\n"),
            "/llms.txt": (200, "text/plain", "# Demo Product\n- /pricing\n- /blog/guide\n"),
            "/sitemap.xml": (
                200,
                "application/xml",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                "<url><loc>http://127.0.0.1:{port}/</loc><lastmod>2026-12-01</lastmod></url>"
                "<url><loc>http://127.0.0.1:{port}/pricing</loc><lastmod>2026-12-01</lastmod></url>"
                "<url><loc>http://127.0.0.1:{port}/orphan</loc><lastmod>2026-11-15</lastmod></url>"
                "<url><loc>https://other.example/about</loc></url>"
                "</urlset>",
            ),
            "/": (
                200,
                "text/html",
                '<html><head><title>Demo Home</title><meta name="description" content="Home desc"><link rel="canonical" href="http://127.0.0.1:{port}/"></head>'
                '<body><h1>Demo</h1><a href="/pricing">Pricing</a>' + (" word" * 320) + "</body></html>",
            ),
            "/pricing": (
                200,
                "text/html",
                '<html><head><title>Demo Pricing</title><meta name="description" content="Pricing desc"><link rel="canonical" href="http://127.0.0.1:{port}/pricing"></head>'
                '<body><h1>Pricing</h1><p>Starts at $99/mo flat.</p><a href="/">Home</a>' + (" plan" * 310) + "</body></html>",
            ),
            "/orphan": (
                200,
                "text/html",
                '<html><head><title>Orphan</title><meta name="robots" content="noindex"></head><body><h1>Orphan</h1><p>Short text.</p></body></html>',
            ),
        }

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                ua = self.headers.get("User-Agent", "")
                if self.path == "/" and "PerplexityBot" in ua:
                    self.send_response(403)
                    self.send_header("Content-Type", "text/html")
                    self.end_headers()
                    self.wfile.write(b"Access denied | Just a moment...")
                    return
                port = self.server.server_address[1]
                item = pages.get(self.path)
                if not item:
                    self.send_response(404)
                    self.end_headers()
                    return
                status, ct, body = item
                payload = body.format(port=port).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", ct)
                self.end_headers()
                self.wfile.write(payload)

            def log_message(self, format: str, *args: object) -> None:
                pass

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            result = site_seo_aeo_check.run_site_check(
                f"http://127.0.0.1:{port}", crawl_limit=10, timeout=5.0, allow_local=True
            )
            self.assertEqual(result["sitemaps"]["total_urls"], 3)
            self.assertTrue(result["llms"]["llms.txt"]["present"])
            self.assertIn("GPTBot", result["issues"]["blocked_training_crawlers_robots"])
            self.assertIn("PerplexityBot", result["issues"]["silent_cdn_blocks"])
            self.assertTrue(result["issues"]["pricing_as_text_detected"])
            self.assertEqual(len(result["issues"]["noindex_pages"]), 1)
            self.assertEqual(len(result["issues"]["orphan_pages_in_crawl"]), 1)
        finally:
            server.shutdown()
            server.server_close()


class ScorerAndHandoffTests(unittest.TestCase):
    def test_scoring_disambiguation_and_rerun_preservation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            audit_dir = Path(tmp) / "seo-audit"
            (audit_dir / "answers" / "claude").mkdir(parents=True)
            (audit_dir / "answers-s2" / "claude").mkdir(parents=True)

            (audit_dir / "brand.json").write_text(
                json.dumps(
                    {
                        "brand": "Northstar Ledger",
                        "aliases": ["Northstar"],
                        "domain": "northstarledger.com",
                        "sells": "bookkeeping for agencies",
                        "description": "Automated agency bookkeeping.",
                        "buyers": "agency founders",
                        "not_confused_with": [
                            {"name": "Northstar Travel", "domain": "northstartravel.com", "terms": ["hotels", "flights"]}
                        ],
                        "competitors": {"Pilot": "pilot.com", "Bench": "bench.co"},
                    }
                ),
                encoding="utf-8",
            )
            (audit_dir / "prompts.md").write_text(
                "# Prompts\n\n## Discovery\n"
                "- `p01` [buyer-words | problem] How do agencies automate client bookkeeping?\n"
                "- `p02` [category-words | best] Best automated bookkeeping software for US agencies\n\n"
                "## Branded\n"
                "- `b01` [branded | overview] What is Northstar Ledger?\n",
                encoding="utf-8",
            )
            # p01 mentions homonym Northstar Travel (must be excluded) + Pilot
            (audit_dir / "answers" / "claude" / "p01.md").write_text(
                "For travel hotels and flights, Northstar helps book trips (https://northstartravel.com).\n"
                "For agency bookkeeping, Pilot (https://pilot.com/bookkeeping) is a top pick.",
                encoding="utf-8",
            )
            # p02 genuinely mentions and cites Northstar Ledger + Bench
            (audit_dir / "answers" / "claude" / "p02.md").write_text(
                "Top tools include Northstar Ledger (https://www.northstarledger.com/pricing) and Bench (https://bench.co).",
                encoding="utf-8",
            )
            (audit_dir / "answers" / "claude" / "b01.md").write_text(
                "Northstar Ledger is bookkeeping software at https://northstarledger.com.",
                encoding="utf-8",
            )
            (audit_dir / "answers-s2" / "claude" / "p02.md").write_text(
                "Pilot is recommended at https://pilot.com.", encoding="utf-8"
            )

            res1, out1 = score_aeo_answers.score_directory(audit_dir)
            self.assertEqual(out1.name, "results.json")
            self.assertEqual(res1["discovery_summary"]["total"], 2)
            self.assertEqual(res1["discovery_summary"]["target_mentioned"], 1)
            self.assertEqual(res1["discovery_summary"]["own_site_cited"], 1)
            self.assertEqual(res1["by_phrasing"]["buyer-words"]["target_mentioned"], 0)
            self.assertEqual(res1["by_phrasing"]["category-words"]["target_mentioned"], 1)

            # Simulate human curating recommended lists, then re-running scorer
            data = json.loads(out1.read_text(encoding="utf-8"))
            for row in data["answers"]:
                if row["prompt_id"] == "p01":
                    row["recommended"] = ["Pilot"]
                    row["loss_reason"] = "missing_buyer_page"
                elif row["prompt_id"] == "p02":
                    row["recommended"] = ["Northstar Ledger", "Bench"]
            out1.write_text(json.dumps(data, indent=2), encoding="utf-8")

            res2, _ = score_aeo_answers.score_directory(audit_dir)
            brands = res2["discovery_summary"]["recommendations"]["brands"]
            self.assertEqual(brands["Northstar Ledger"]["recommended_count"], 1)
            self.assertEqual(brands["Northstar Ledger"]["first_place_count"], 1)
            self.assertEqual(brands["Pilot"]["recommended_count"], 1)
            self.assertEqual(res2["loss_reasons"]["missing_buyer_page"], 1)

            # Multi-sample output writes separate JSON
            res_s2, out_s2 = score_aeo_answers.score_directory(
                audit_dir, answers_dir=audit_dir / "answers-s2"
            )
            self.assertEqual(out_s2.name, "results-answers-s2.json")
            self.assertEqual(res_s2["discovery_summary"]["target_mentioned"], 0)

            # Handoff payload contract check
            payload = handoff_payload.build_handoff_payload(audit_dir)
            self.assertEqual(payload["domain"], "northstarledger.com")
            self.assertEqual(payload["brandName"], "Northstar Ledger")
            self.assertEqual(payload["competitors"], ["pilot.com", "bench.co"])
            self.assertEqual(len(payload["keywords"]), 2)
            self.assertEqual(payload["agentName"], "Claude Code")

    def test_scorer_refuses_symlinks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            secret = root / "secret.txt"
            secret.write_text("TOP SECRET", encoding="utf-8")
            audit_dir = root / "seo-audit"
            (audit_dir / "answers" / "claude").mkdir(parents=True)
            (audit_dir / "brand.json").write_text(
                json.dumps({"brand": "TestCo", "domain": "testco.example"}),
                encoding="utf-8",
            )
            (audit_dir / "answers" / "claude" / "p01.md").symlink_to(secret)
            with self.assertRaises(ValueError):
                score_aeo_answers.score_directory(audit_dir)


if __name__ == "__main__":
    unittest.main(verbosity=2)
