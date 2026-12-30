#!/usr/bin/env python3
"""Offline integrity & build checks for regbench.dev."""

import csv
import html
import json
import re
import struct
import unittest
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
DATA = ROOT / "data"


class TestRegBench(unittest.TestCase):
    def test_dataset_and_scores_valid(self) -> None:
        doc = json.loads((DATA / "jurisdictions.json").read_text(encoding="utf-8"))
        count = len(doc["jurisdictions"])
        self.assertGreaterEqual(count, 146)
        self.assertEqual(doc["jurisdiction_count"], count)
        codes = [c["code"] for c in doc["jurisdictions"]]
        self.assertEqual(len(set(codes)), count)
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
            "providers/prighter/index.html",
            "providers/datarep/index.html",
            "providers/formiti/index.html",
            "providers/porterly/index.html",
            "providers/paddle/index.html",
            "providers/lemon-squeezy/index.html",
            "reports/index.html",
            "reports/local-privacy-representative-countries/index.html",
            "reports/mor-ready-countries/index.html",
            "reports/provider-coverage-gap/index.html",
            "methodology/index.html",
            "404.html",
            "sitemap.xml",
            "robots.txt",
            "llms.txt",
            "_headers",
            "api/v1/jurisdictions.json",
            "api/v1/providers.json",
            "api/v1/leaderboard.csv",
            ".well-known/ai-catalog.json",
            ".well-known/mcp/server-card.json",
            "favicon.ico",
            "favicon.svg",
            "favicon-96x96.png",
            "apple-touch-icon.png",
            "countries/eg/index.html",
            "countries/sa/index.html",
            "countries/vn/index.html",
            "countries/us/index.html",
            "countries/eu/index.html",
        ]:
            self.assertTrue((OUT / rel).exists(), f"Missing {rel}")
        self.assertIn('content="noindex, nofollow"', (OUT / "404.html").read_text(encoding="utf-8"))
        self.assertNotIn("404.html", (OUT / "sitemap.xml").read_text(encoding="utf-8"))

    def test_static_index_and_dossiers(self) -> None:
        doc = json.loads((DATA / "jurisdictions.json").read_text(encoding="utf-8"))
        home = (OUT / "index.html").read_text(encoding="utf-8")
        table = home.split('<table id="index">', 1)[1].split("</table>", 1)[0]
        chart = home.split('<svg id="map"', 1)[1].split("</svg>", 1)[0]
        self.assertEqual(table.count('<tr data-code='), len(doc["jurisdictions"]))
        for country in doc["jurisdictions"]:
            code = country["code"]
            route = f'countries/{code.lower()}/'
            with self.subTest(code=code):
                self.assertIn(f'href="/{route}"', chart)
                self.assertIn(f'href="/{route}"', table)
                profile = (OUT / route / "index.html").read_text(encoding="utf-8")
                for pillar in ("tax", "rep", "portals", "cloud"):
                    self.assertIn(f'id="{pillar}"', profile)
                self.assertIn(country["regulatory_maturity"], profile)
                self.assertIn(f'<b>{country["score"]["total"]}<small> / 100', profile)

    def test_coverage_across_map_search_and_exports(self) -> None:
        data = json.loads((DATA / "jurisdictions.json").read_text(encoding="utf-8"))
        countries = data["jurisdictions"]
        codes = [c["code"] for c in countries]
        world = json.loads((DATA / "world_map.json").read_text(encoding="utf-8"))
        self.assertEqual(set(codes), set(world["jurisdictions"]) | set(world["pins"]))
        home = (OUT / "index.html").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r'<tr data-code="([A-Z]{2})"', home), codes)
        records = json.loads(home.split('id="data">', 1)[1].split('</script>', 1)[0])
        self.assertEqual(set(records), set(codes))
        members = records["EU"]["members"]
        self.assertEqual(len(members), 27)
        self.assertTrue(set(members).isdisjoint(codes))
        self.assertEqual(len(codes) - 1 + len(members), data["countries_represented"])
        eu = (OUT / "countries/eu/index.html").read_text(encoding="utf-8")
        for name in members.values():
            self.assertIn(name, eu)

        api = OUT / "api/v1"
        self.assertEqual(json.loads((api / "jurisdictions.json").read_text(encoding="utf-8")), data)
        with (api / "leaderboard.csv").open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual([row["code"] for row in rows], codes)
        sitemap = (OUT / "sitemap.xml").read_text(encoding="utf-8")
        for rank, (country, row) in enumerate(zip(countries, rows), 1):
            code = country["code"]
            with self.subTest(code=code):
                self.assertIn(f"/countries/{code.lower()}/</loc>", sitemap)
                self.assertEqual(records[code]["score"], country["score"])
                self.assertEqual(records[code]["rank"], rank)
                self.assertEqual(int(row["rank"]), rank)
                self.assertEqual(int(row["total_score"]), country["score"]["total"])

    def test_provider_disclosure_and_monitor(self) -> None:
        pdoc = json.loads((DATA / "providers.json").read_text(encoding="utf-8"))
        providers = (OUT / "providers/index.html").read_text(encoding="utf-8")
        rows = providers.split("<tbody>", 1)[1].split("</tbody>", 1)[0].split("</tr>")[:-1]
        self.assertEqual(len(rows), len(pdoc["providers"]))
        self.assertGreaterEqual(len(rows), 20)
        for p in pdoc["providers"]:
            ps = p["score"]
            self.assertEqual(ps["total"], ps["transparency"] + ps["coverage"] + ps["operations"] + ps["developer"])
            self.assertTrue((OUT / "providers" / p["id"].replace("_", "-") / "index.html").is_file())
        for m in pdoc["mor_tax_providers"]:
            self.assertTrue((OUT / "providers" / m["id"].replace("_", "-") / "index.html").is_file())
        porterly, = [row for row in rows if ">Porterly<" in row]
        self.assertIn(">Waitlist<", porterly)
        self.assertIn('data-label="Live countries">0<', porterly)
        self.assertIn(">Read-only MCP<", porterly)
        self.assertIn("<b>8</b>", porterly)
        self.assertIn("March 2027", providers)
        monitor = (OUT / "methodology/index.html").read_text(encoding="utf-8")
        snapshot = json.loads((OUT / "api/v1/portal-status.json").read_text(encoding="utf-8"))
        self.assertIn(snapshot["checked_at"], monitor)
        for probe in snapshot["probes"]:
            self.assertIn(f'href="/countries/{probe["code"].lower()}/"', monitor)

    def test_country_specific_provider_pricing(self) -> None:
        eg = (OUT / "countries/eg/index.html").read_text(encoding="utf-8")
        self.assertIn("Quote only", eg)
        self.assertNotIn("€420/yr", eg)

        th = (OUT / "countries/th/index.html").read_text(encoding="utf-8")
        self.assertIn("£333/mo", th)
        self.assertNotIn("£1,200/yr", th)
        self.assertNotIn("€420/yr", th)

        sg = (OUT / "countries/sg/index.html").read_text(encoding="utf-8")
        self.assertIn("S$3,000/yr", sg)
        self.assertIn("Quote only", sg)
        self.assertNotIn("£99/mo", sg)
        self.assertNotIn("£999/yr", sg)

        tr = (OUT / "countries/tr/index.html").read_text(encoding="utf-8")
        self.assertIn("€2,000 setup", tr)
        self.assertIn("$1,500/yr", tr)

        gb = (OUT / "countries/gb/index.html").read_text(encoding="utf-8")
        self.assertIn("€550/yr", gb)
        self.assertIn("£120/yr", gb)

    def test_profile_summaries_preserve_source_fields(self) -> None:
        data = json.loads((DATA / "jurisdictions.json").read_text(encoding="utf-8"))
        countries = data["jurisdictions"]
        expected = [median(c["score"][key] for c in countries) for key in ("tax", "rep", "portals", "cloud")]
        for country in countries:
            code = country["code"]
            with self.subTest(code=code):
                page = (OUT / "countries" / code.lower() / "index.html").read_text(encoding="utf-8")
                self.assertIn(html.escape(country["status_2026"]), page)
                lead = re.search(r'<p class="status">(.+?)</p>', page)
                self.assertIsNotNone(lead)
                self.assertNotEqual(lead.group(1), html.escape(country["status_2026"]))
                self.assertIn('/assets/world.svg#land', page)
                labels = re.findall(r'<span class="reference">Median ([0-9.]+)</span>', page)
                self.assertEqual(list(map(float, labels)), expected)
                for section in ("vat_billing", "privacy_rep", "portals_filings", "cloud_transfers"):
                    fields = country[section]
                    self.assertIn(html.escape(fields["notes"]), page)
                    for key, value in fields.items():
                        if isinstance(value, str) and len(value) > 145:
                            self.assertIn(html.escape(value), page, f"Missing original {key} in {code}")

    def test_named_sources_preserve_destinations_and_annotations(self) -> None:
        countries = json.loads((DATA / "jurisdictions.json").read_text(encoding="utf-8"))["jurisdictions"]
        for country in countries:
            code = country["code"]
            with self.subTest(code=code):
                page = (OUT / "countries" / code.lower() / "index.html").read_text(encoding="utf-8")
                sources = page.split('<section class="sources">', 1)[1].split('<details', 1)[0]
                expected = []
                for source in country["primary_sources"]:
                    link = re.search(r"https?://\S+", source)
                    if not link:
                        self.assertIn(html.escape(source), sources)
                        continue
                    expected.append(link.group())
                    note = source.replace(link.group(), "").strip().removesuffix(" —").strip("()")
                    if note:
                        self.assertIn(html.escape(note), sources)
                links = re.findall(r'<li><a href="([^"]+)"[^>]*><span>([^<]+)</span><small>([^<]+)', sources)
                self.assertCountEqual([html.unescape(url) for url, _, _ in links], expected)
                self.assertEqual(sources.count("<li>"), len(country["primary_sources"]))
                for url, title, domain in links:
                    self.assertNotIn("://", title)
                    self.assertNotEqual(title, domain.strip(), f"Label needed for {url}")
                    self.assertIn(domain.strip(), url)

    def test_local_theme_assets(self) -> None:
        for asset in ("theme.js", "world.svg", "fonts/Geist.woff2", "fonts/GeistMono.woff2", "fonts/OFL.txt",
                      "fonts/SpaceGrotesk.woff2", "fonts/SpaceGrotesk-OFL.txt"):
            self.assertTrue((OUT / "assets" / asset).is_file(), asset)
        self.assertIn("font-src 'self'", (OUT / "_headers").read_text(encoding="utf-8"))
        for page in OUT.rglob("*.html"):
            self.assertIn('src="/assets/theme.js"', page.read_text(encoding="utf-8"))

    def test_social_metadata_and_assets(self) -> None:
        png = (OUT / "assets/social.png").read_bytes()
        self.assertEqual(png[:8], b"\x89PNG\r\n\x1a\n")
        self.assertEqual(struct.unpack(">II", png[16:24]), (1200, 630))
        for asset in ["wordmark.svg", "mark.svg", "site.css", "index.js"]:
            self.assertTrue((OUT / "assets" / asset).is_file())
        headers = (OUT / "_headers").read_text(encoding="utf-8")
        self.assertNotIn("unsafe-inline", headers)
        self.assertTrue((OUT / "9d4b7c2e5f81a306e7c4128b5a09d3f1.txt").is_file())
        doc = json.loads((DATA / "jurisdictions.json").read_text(encoding="utf-8"))
        pdoc = json.loads((DATA / "providers.json").read_text(encoding="utf-8"))
        pages = list(OUT.rglob("*.html"))
        expected_pages = len(doc["jurisdictions"]) + len(pdoc["providers"]) + len(pdoc["mor_tax_providers"]) + 8
        self.assertEqual(len(pages), expected_pages)
        for path in pages:
            with self.subTest(path=path):
                page = path.read_text(encoding="utf-8")
                self.assertIn('name="twitter:card" content="summary_large_image"', page)
                for key in ('property="og:image"', 'name="twitter:image"'):
                    self.assertIn(f'{key} content="https://regbench.dev/assets/social.png"', page)
                ld = page.split('<script type="application/ld+json">', 1)[1].split('</script>', 1)[0]
                types = {item["@type"] for item in json.loads(ld)}
                self.assertIn("WebPage", types)
                if path == OUT / "index.html":
                    self.assertTrue({"WebSite", "Dataset"} <= types)
                elif path != OUT / "404.html":
                    self.assertIn("BreadcrumbList", types)

    def test_triage_sales_models_and_legal_review(self) -> None:
        eg = (OUT / "countries/eg/index.html").read_text(encoding="utf-8")
        self.assertIn("November 1, 2026", eg)
        self.assertNotIn("October 2026", eg)
        self.assertNotIn("Oct 31, 2026", eg)
        self.assertIn("2026-12-25", eg)
        self.assertIn("Primary-source checked", eg)
        self.assertIn("Mandatory local privacy representative", eg)
        self.assertIn("Direct B2C / Stripe Tax:</strong> 81/100", eg)

        us = (OUT / "countries/us/index.html").read_text(encoding="utf-8")
        self.assertIn("MoR checkout (baseline):</strong> 2/100", us)
        self.assertIn("Direct B2C / Stripe Tax:</strong> 14/100", us)
        self.assertIn("No mandatory privacy or licensing gate identified", us)

        hk = (OUT / "countries/hk/index.html").read_text(encoding="utf-8")
        self.assertIn("MoR checkout (baseline):</strong> 2/100", hk)
        self.assertIn("Direct B2C / Stripe Tax:</strong> 2/100", hk)

        meth = (OUT / "methodology/index.html").read_text(encoding="utf-8")
        self.assertIn("not legal launch clearance", meth)
        self.assertIn("Editorial weights", meth)

        for rel in ("index.html", "providers/index.html", "providers/porterly/index.html"):
            txt = (OUT / rel).read_text(encoding="utf-8").lower()
            self.assertNotIn("objective 0-100", txt)
            self.assertNotIn("objective 2026", txt)
            self.assertNotIn("objective 8/100", txt)


if __name__ == "__main__":
    unittest.main()
