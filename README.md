# RegBench — Open-Source Global SaaS Privacy & Digital Tax Friction Benchmark

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25785190.svg)](https://doi.org/10.5281/zenodo.25785190)

Open-source, source-cited index comparing **privacy compliance, mandatory local privacy representatives, and digital VAT / sales tax friction** for foreign SaaS companies across **146 jurisdictions (172 countries including all 27 EU member states)** and **20 privacy representative providers**, published at **[regbench.dev](https://regbench.dev/)**.

- **Archival DOI (Zenodo v1.0.0):** [doi:10.5281/zenodo.25785190](https://doi.org/10.5281/zenodo.25785190)
- **Hugging Face Dataset:** [huggingface.co/datasets/porterly/regbench](https://huggingface.co/datasets/porterly/regbench)
- **Remote Streamable-HTTP MCP (no auth):** `https://regbench.dev/mcp` ([AI Catalog](https://regbench.dev/.well-known/ai-catalog.json))

> **Triage index, not legal or tax launch clearance.** Operational reference data as of December 28, 2026. Headline scores assume a Merchant of Record (MoR) handles consumer tax; every country dossier also reports a **Direct B2C / Stripe Tax** score, discrete **Mandatory Gates**, and claim-level `legal_reviewed_at` dates. Verify official statutory texts with qualified local counsel before launching or filing.

## What RegBench measures

1. **Country Friction Leaderboard (`/` & `/countries/<code>/`):** Ranks 146 jurisdictions on a transparent, rules-based 4-pillar rubric (with both MoR-backed and Direct B2C / Stripe Tax views, plus discrete Mandatory Gates):
   - **Billing & Digital Tax (0–20):** Non-resident VAT/GST rates, thresholds, B2B reverse charge, local fiscal reps, and Merchant of Record coverage.
   - **Local Privacy Representative (0–25):** Statutory rep mandate, unlimited liability (e.g., Thailand PDPA §37(5)), and availability of self-serve rep providers.
   - **Portals, Licenses & Blocking (0–30):** Mandatory regulator registration, local National ID / MOFA / attestation walls, pre-approval licenses/dossiers, and statutory ISP blocking risk.
   - **Cloud & Cross-Border Transfers (0–25):** US/EU cloud hosting rules, overseas-storage permits, DPO mandates, and breach notice windows.
2. **Global Provider Benchmark (`/providers/` & `/providers/<slug>/`):** Deterministic **0–100 Provider Readiness & Coverage Score** (Pricing & Onboarding 25, Geographic & Non-EU Reach 30, Filings & DPO 30, API & MCP 15) + dedicated profile pages with verified per-country pricing across 20 privacy representative providers and 6 MoR/tax engines (Paddle, FastSpring, Stripe Managed Payments, Stripe Tax, Dodo Payments, Lemon Squeezy).
3. **Auto-Generated Benchmark Reports (`/reports/`):** Live data-driven reports covering local privacy representative mandates, MoR-ready launch countries, and the European pricing floor vs. non-EU coverage gap.
4. **Live Regulator Portal Monitor (`/methodology/`):** Automated daily HTTP reachability & WAF/geo-block checks against 12 national privacy regulator portals.
5. **Public JSON/CSV Exports & Read-Only MCP Server:** `/api/v1/jurisdictions.json`, `/api/v1/providers.json`, `/api/v1/portal-status.json`, `/api/v1/leaderboard.csv`, plus a zero-dependency Node 20+ stdio MCP server (`node mcp/server.mjs`) exposing 5 read-only tools (`list_jurisdictions`, `check_country`, `compare_countries`, `rank_providers`, `list_mor_ready_markets`).

## Build & test locally

```bash
python3 scripts/score.py
python3 scripts/build.py
python3 -m unittest scripts/test_build.py
```

## Design and copy

The Python build copies `assets/` into `out/`. [Geist and Geist Mono](https://github.com/vercel/geist-font/tree/d07fbc10040381664adb11ca590ba9402ee1914c) are self-hosted under the [SIL Open Font License](assets/fonts/OFL.txt). The theme follows the device setting unless a visitor saves an override in local storage.

Review the short leads and field summaries in `scripts/summaries.py` alongside changes to jurisdiction data. Profiles include the original regulatory notes and qualifications in native HTML disclosures. The scoring engine and data exports only use the underlying datasets.

To refresh the social preview, build the site, serve the repository root locally, and capture `design/social.html` at 1200 × 630 with a device scale factor of 1. Save it to `assets/social.png` and rebuild.

## Contributing

Pull requests updating [`data/jurisdictions.json`](data/jurisdictions.json) or [`data/providers.json`](data/providers.json) with primary statutory or official provider pricing URLs are welcome. Countries without enacted omnibus privacy laws are explicitly tagged `no_comprehensive_law` (never guessed).

## Attribution & License

Open-source MIT project maintained by **[Vitko, Inc.](https://vitko.inc)** (makers of **[Porterly](https://porterly.ai)**).
