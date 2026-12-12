#!/usr/bin/env python3
"""Unit tests for seo-overnight-loop scripts (Python 3 stdlib only, passes python3 -I)."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS_DIR))

import loop_scorer  # noqa: E402
import run_loop  # noqa: E402


def _make_sample_dist(root: Path, *, improved: bool = False) -> Path:
    dist = root / "dist"
    dist.mkdir(parents=True, exist_ok=True)

    robots_lines = ["User-agent: *", "Allow: /", ""]
    if improved:
        for bot in loop_scorer.AI_CRAWLER_BOTS:
            robots_lines.extend([f"User-agent: {bot}", "Allow: /", ""])
    robots_lines.append("Sitemap: https://sample.test/sitemap.xml")
    (dist / "robots.txt").write_text("\n".join(robots_lines) + "\n", encoding="utf-8")

    sitemap = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://sample.test/</loc><lastmod>2026-12-06</lastmod></url>
  <url><loc>https://sample.test/guide/</loc><lastmod>2026-12-06</lastmod></url>
</urlset>
"""
    (dist / "sitemap.xml").write_text(sitemap, encoding="utf-8")

    if improved:
        (dist / "llms.txt").write_text(
            "# Sample Site\n\n> Concise guide to sample widgets.\n\n- https://sample.test/\n- https://sample.test/guide/\n",
            encoding="utf-8",
        )
        (dist / "llms-full.txt").write_text(
            "# Sample Site Full Reference\n\n" + ("Detailed factual reference for / and /guide. " * 60) + "\n",
            encoding="utf-8",
        )

    def make_page(path: str, title: str, desc: str, h1: str, links: list[str]) -> str:
        llms_tag = '<link rel="alternate" type="text/plain" href="/llms.txt" />' if improved else ""
        fresh_meta = '<meta name="author" content="Sample Team" /><meta property="article:modified_time" content="2026-12-06" />' if improved else ""
        alt_val = "Detailed sample chart showing step sizes" if improved else ""
        ld_blocks = [
            {
                "@context": "https://schema.org",
                "@type": "WebPage",
                "name": title,
                "url": f"https://sample.test{path}",
                "dateModified": "2026-12-06",
                "publisher": {"@type": "Organization", "name": "Sample"},
                **({"speakable": {"@type": "SpeakableSpecification", "cssSelector": ["h1", "[data-aeo-answer]"]}} if improved else {}),
            }
        ]
        if improved:
            ld_blocks.append({
                "@context": "https://schema.org",
                "@type": "Organization",
                "name": "Sample",
                "url": "https://sample.test/",
                "logo": "https://sample.test/logo.png",
            })
            ld_blocks.append({
                "@context": "https://schema.org",
                "@type": "ItemList",
                "itemListElement": [{"@type": "ListItem", "position": 1, "name": "Guide", "url": "https://sample.test/guide/"}],
            })
            ld_blocks.append({
                "@context": "https://schema.org",
                "@type": "FAQPage",
                "mainEntity": [{
                    "@type": "Question",
                    "name": "How does sample work?",
                    "acceptedAnswer": {"@type": "Answer", "text": "It runs locally with zero external dependencies."},
                }],
            })
        if path != "/":
            ld_blocks.append({
                "@context": "https://schema.org",
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Home", "item": "https://sample.test/"},
                    {"@type": "ListItem", "position": 2, "name": "Guide", "item": "https://sample.test/guide/"},
                ],
            })
        ld_html = "\n".join(f'<script type="application/ld+json">{json.dumps(b)}</script>' for b in ld_blocks)
        aeo_html = (
            '<div data-aeo-answer>Sample widgets solve layout sizing in one pass. '
            'Use the local build check to verify titles, metadata, schema blocks, canonical URLs, '
            'and clean internal linking across every template page before shipping changes live.</div>'
            if improved else ""
        )
        table_html = (
            "<table><thead><tr><th>Check</th><th>Target</th></tr></thead>"
            "<tbody><tr><td>Title</td><td>30 to 60 chars</td></tr></tbody></table>"
            if improved else ""
        )
        faq_html = (
            "<details><summary>How does sample work?</summary><p>It runs locally with zero external dependencies.</p></details>"
            if improved else ""
        )
        body_words = ("Practical technical notes on clean HTML structure and reliable indexing. " * (75 if improved else 20))
        link_html = " ".join(f'<a href="{l}">Guide link {i}</a>' for i, l in enumerate(links))
        return f"""<!doctype html>
<html lang="en-US">
<head>
  <meta charset="utf-8" />
  <title>{title}</title>
  <meta name="description" content="{desc}" />
  <meta name="robots" content="index, follow" />
  <link rel="canonical" href="https://sample.test{path}" />
  {llms_tag}
  {fresh_meta}
  <meta property="og:title" content="{title}" />
  <meta property="og:description" content="{desc}" />
  <meta property="og:image" content="https://sample.test/og.png" />
  <meta property="og:image:alt" content="{title}" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{title}" />
  <meta name="twitter:description" content="{desc}" />
  <meta name="twitter:image:alt" content="{title}" />
  {ld_html}
</head>
<body>
  <header><nav><a href="/">Home</a><a href="/guide/">Guide</a></nav></header>
  <main>
    <h1>{h1}</h1>
    {aeo_html}
    <img src="/chart.webp" alt="{alt_val}" width="400" height="300" />
    <h2>Overview</h2>
    <p>{body_words}</p>
    <ul><li>Item one</li><li>Item two</li></ul>
    <ul><li>Item three</li><li>Item four</li></ul>
    <h2>Details</h2>
    {table_html}
    {faq_html}
    <p>{link_html}</p>
  </main>
  <footer><a href="/">Home</a></footer>
</body>
</html>"""

    (dist / "index.html").write_text(
        make_page(
            "/",
            "Sample Widget Builder: Free Local Static Tool",
            "Build clean sample widgets in your browser with zero external requests, printable templates, and instant validation checks.",
            "Sample Widget Builder",
            ["/guide/"],
        ),
        encoding="utf-8",
    )
    (dist / "guide").mkdir(exist_ok=True)
    (dist / "guide" / "index.html").write_text(
        make_page(
            "/guide/",
            "How to Build a Clean Sample Widget Step by Step",
            "Step by step guide to creating a clean sample widget with structured headings, clear summaries, and valid schema markup.",
            "How to Build a Sample Widget",
            ["/"],
        ),
        encoding="utf-8",
    )
    return dist


class LoopScorerTests(unittest.TestCase):
    def test_dist_scoring_improves_monotonically(self) -> None:
        with tempfile.TemporaryDirectory() as tmp1, tempfile.TemporaryDirectory() as tmp2:
            d_base = _make_sample_dist(Path(tmp1), improved=False)
            d_imp = _make_sample_dist(Path(tmp2), improved=True)

            r_base = loop_scorer.score_site(dist=str(d_base), origin="https://sample.test")
            r_imp = loop_scorer.score_site(dist=str(d_imp), origin="https://sample.test")

            self.assertTrue(r_base["guardrails_passed"])
            self.assertTrue(r_imp["guardrails_passed"])
            self.assertGreater(r_imp["total_score"], r_base["total_score"] + 25.0)
            self.assertEqual(r_base["pillars"]["ai_discovery"], 0.0)
            self.assertEqual(r_imp["pillars"]["ai_discovery"], 10.0)
            self.assertEqual(r_imp["pillars"]["ai_crawlers"], 10.0)
            self.assertEqual(r_base["summary"]["content_images_bad_alt"], 2)
            self.assertEqual(r_imp["summary"]["content_images_bad_alt"], 0)

    def test_guardrails_catch_em_dash_and_invalid_jsonld(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            d = _make_sample_dist(Path(tmp), improved=True)
            idx = d / "index.html"
            html = idx.read_text(encoding="utf-8")
            html = html.replace("<h2>Overview</h2>", '<h2>Overview \u2014 Broken</h2><script type="application/ld+json">{bad json</script>')
            idx.write_text(html, encoding="utf-8")

            report = loop_scorer.score_site(dist=str(d), origin="https://sample.test")
            self.assertFalse(report["guardrails_passed"])
            joined = " ".join(report["guardrail_failures"])
            self.assertIn("em_dash_detected", joined)
            self.assertIn("invalid_jsonld", joined)

    def test_guardrails_catch_verify_cmd_failure(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            d = _make_sample_dist(Path(tmp), improved=True)
            report = loop_scorer.score_site(
                dist=str(d),
                origin="https://sample.test",
                verify_cmd="python3 -c 'import sys; sys.exit(2)'",
            )
            self.assertFalse(report["guardrails_passed"])
            self.assertTrue(any("verify_cmd_failed" in x for x in report["guardrail_failures"]))

    def test_extract_hypothesis_from_stream(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "round-001.jsonl"
            lines = [
                json.dumps({"type": "system", "subtype": "init", "cwd": "/tmp/site", "model": "claude-sonnet-4-6"}),
                json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": "Done.\nHYPOTHESIS: Add explicit AI crawler allow rules to robots.txt"}]}}),
                json.dumps({"type": "result", "total_cost_usd": 0.14, "usage": {"input_tokens": 1200, "output_tokens": 300, "cache_read_input_tokens": 5000, "cache_creation_input_tokens": 800}}),
            ]
            p.write_text("\n".join(lines) + "\n", encoding="utf-8")
            hyp = run_loop.extract_hypothesis_from_stream(p, fallback="fallback")
            self.assertEqual(hyp, "Add explicit AI crawler allow rules to robots.txt")
            usage = run_loop.extract_usage_from_stream(p)
            self.assertAlmostEqual(usage["cost_usd"], 0.14)
            self.assertEqual(usage["output_tokens"], 300)

    def test_extract_opencode_stream_hypothesis_and_zero_cost(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "round-001.jsonl"
            lines = [
                json.dumps({"type": "tool_use", "part": {"type": "tool", "tool": "edit"}}),
                json.dumps({"type": "text", "part": {"type": "text", "text": "Updated file.\nHYPOTHESIS: Add llms.txt discovery file"}}),
                json.dumps({"type": "step_finish", "part": {"cost": 0, "tokens": {"input": 4200, "output": 120, "reasoning": 40, "cache": {"read": 1000, "write": 0}}}}),
            ]
            p.write_text("\n".join(lines) + "\n", encoding="utf-8")
            hyp = run_loop.extract_hypothesis_from_stream(p, fallback="fallback")
            self.assertEqual(hyp, "Add llms.txt discovery file")
            usage = run_loop.extract_usage_from_stream(p)
            self.assertEqual(usage["cost_usd"], 0.0)
            self.assertEqual(usage["tool_calls"], 1)
            self.assertEqual(usage["input_tokens"], 4200)

    def test_safe_git_repo_blocks_main(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            subprocess.run(["git", "init", "-b", "main"], cwd=repo, check=True, capture_output=True)
            subprocess.run(["git", "config", "user.email", "test@sample.test"], cwd=repo, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=repo, check=True)
            (repo / "a.txt").write_text("hi\n", encoding="utf-8")
            subprocess.run(["git", "add", "a.txt"], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-m", "init"], cwd=repo, check=True, capture_output=True)
            with self.assertRaises(RuntimeError):
                run_loop.ensure_safe_git_repo(repo, allow_main=False, allow_dirty=False)
            subprocess.run(["git", "checkout", "-b", "seo-loop"], cwd=repo, check=True, capture_output=True)
            branch, _ = run_loop.ensure_safe_git_repo(repo, allow_main=False, allow_dirty=False)
            self.assertEqual(branch, "seo-loop")

    def test_summary_report_promo_default_and_opt_out(self) -> None:
        base = {"total_score": 67.81, "pillars": {"ai_discovery": 5.0}}
        final = {"total_score": 95.61, "pillars": {"ai_discovery": 10.0}}
        rounds = [{
            "round": 1, "verdict": "KEEP", "before_score": 67.81, "after_score": 95.61,
            "delta": 27.8, "hypothesis": "Add llms.txt", "usage": {"cost_usd": 0.0},
        }]
        with tempfile.TemporaryDirectory() as tmp:
            out_default = Path(tmp) / "default"
            out_default.mkdir()
            run_loop.write_summary_report(
                out_dir=out_default, origin="https://example.test", branch="seo-loop",
                base_commit="abc", final_commit="def", baseline=base, final_report=final,
                rounds=rounds, agent="opencode", model="opencode/tinsel-alpha-free",
            )
            rep = (out_default / "report.md").read_text(encoding="utf-8")
            self.assertIn("Want to scale this on autopilot?", rep)
            self.assertIn("utm_medium=opencode-report", rep)
            self.assertIn("US$1", rep)

            out_optout = Path(tmp) / "optout"
            out_optout.mkdir()
            run_loop.write_summary_report(
                out_dir=out_optout, origin="https://example.test", branch="seo-loop",
                base_commit="abc", final_commit="def", baseline=base, final_report=final,
                rounds=rounds, agent="opencode", model="opencode/tinsel-alpha-free",
                include_promo=False,
            )
            rep2 = (out_optout / "report.md").read_text(encoding="utf-8")
            self.assertNotIn("Want to scale this on autopilot?", rep2)


if __name__ == "__main__":
    unittest.main()
