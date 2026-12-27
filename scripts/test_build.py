#!/usr/bin/env python3
"""Offline integrity & build checks for regbench.dev."""

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
DATA = ROOT / "data"


class TestRegBench(unittest.TestCase):
    def test_dataset_and_scores_valid(self) -> None:
        doc = json.loads((DATA / "jurisdictions.json").read_text(encoding="utf-8"))
        self.assertEqual(len(doc["jurisdictions"]), 60)
        codes = [c["code"] for c in doc["jurisdictions"]]
        self.assertEqual(len(set(codes)), 60)
        for c in doc["jurisdictions"]:
            s = c["score"]
            self.assertGreaterEqual(s["total"], 0)
            self.assertLessEqual(s["total"], 100)
            self.assertEqual(s["total"], s["tax"] + s["rep"] + s["portals"] + s["cloud"])
            if c["regulatory_maturity"] == "no_comprehensive_law":
                self.assertEqual(s["rep"], 0, f"{c['code']} has no_comprehensive_law but non-zero rep score")

    def test_built_outputs_exist_and_clean(self) -> None:
        for rel in [
            "index.html",
            "providers/index.html",
            "methodology/index.html",
            "404.html",
            "sitemap.xml",
            "robots.txt",
            "llms.txt",
            "_headers",
            "api/v1/jurisdictions.json",
            "api/v1/providers.json",
            "api/v1/leaderboard.csv",
            "countries/eg/index.html",
            "countries/sa/index.html",
            "countries/vn/index.html",
            "countries/us/index.html",
            "countries/eu/index.html",
        ]:
            self.assertTrue((OUT / rel).exists(), f"Missing {rel}")
        self.assertIn('content="noindex, nofollow"', (OUT / "404.html").read_text(encoding="utf-8"))
        self.assertNotIn("404.html", (OUT / "sitemap.xml").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
