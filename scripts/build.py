#!/usr/bin/env python3
"""Static site generator for regbench.dev (Foreign SaaS Launch & Privacy Compliance Benchmark)."""

from __future__ import annotations
import csv
import html
import io
import json
import shutil
from pathlib import Path
from statistics import median

if __package__:
    from .sources import citations
    from .summaries import LEADS, NOTE_SUMMARIES, SHORT_FIELDS
else:
    from sources import citations
    from summaries import LEADS, NOTE_SUMMARIES, SHORT_FIELDS

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = ROOT / "out"
ORIGIN = "https://regbench.dev"
INDEXNOW_KEY = "9d4b7c2e5f81a306e7c4128b5a09d3f1"

PORTERLY_GUIDES = {
    "EG": "https://porterly.ai/guides/launching-saas-in-egypt/",
    "SA": "https://porterly.ai/guides/saudi-pdpl-foreign-controller-registration/",
    "TH": "https://porterly.ai/guides/thailand-pdpa-local-representative/",
    "AE": "https://porterly.ai/guides/uae-pdpl-foreign-saas/",
    "VN": "https://porterly.ai/guides/vietnam-pdpl-foreign-saas/",
    "ID": "https://porterly.ai/guides/indonesia-pse-pdp-foreign-saas/",
    "KR": "https://porterly.ai/guides/south-korea-pipa-domestic-agent/",
    "TR": "https://porterly.ai/guides/turkey-kvkk-verbis-foreign-saas/",
    "CN": "https://porterly.ai/guides/china-pipl-article-53-representative/",
    "RW": "https://porterly.ai/guides/africa-privacy-registrations-rwanda-kenya-ghana/",
    "KE": "https://porterly.ai/guides/africa-privacy-registrations-rwanda-kenya-ghana/",
    "GH": "https://porterly.ai/guides/africa-privacy-registrations-rwanda-kenya-ghana/",
    "EC": "https://porterly.ai/guides/ecuador-lopdp-local-representative/",
    "PE": "https://porterly.ai/guides/peru-pdpl-local-representative/",
    "JM": "https://porterly.ai/guides/jamaica-dpa-local-representative/",
    "RS": "https://porterly.ai/guides/serbia-zzpl-local-representative/",
    "MA": "https://porterly.ai/guides/morocco-cndp-foreign-saas/",
    "DZ": "https://porterly.ai/guides/algeria-anpdp-foreign-saas/",
    "IN": "https://porterly.ai/guides/india-dpdp-rules-foreign-saas/",
    "AR": "https://porterly.ai/guides/argentina-uruguay-pdpl-foreign-saas/",
    "UY": "https://porterly.ai/guides/argentina-uruguay-pdpl-foreign-saas/",
    "KZ": "https://porterly.ai/guides/georgia-kazakhstan-data-protection-foreign-saas/",
    "GE": "https://porterly.ai/guides/georgia-kazakhstan-data-protection-foreign-saas/",
    "AL": "https://porterly.ai/guides/non-eu-balkans-privacy-representatives/",
    "BA": "https://porterly.ai/guides/non-eu-balkans-privacy-representatives/",
    "MD": "https://porterly.ai/guides/non-eu-balkans-privacy-representatives/",
    "MK": "https://porterly.ai/guides/non-eu-balkans-privacy-representatives/",
    "ME": "https://porterly.ai/guides/non-eu-balkans-privacy-representatives/",
    "CI": "https://porterly.ai/guides/francophone-west-africa-privacy-ci-sn/",
    "SN": "https://porterly.ai/guides/francophone-west-africa-privacy-ci-sn/",
    "ZM": "https://porterly.ai/guides/zambia-odpc-registration-foreign-saas/",
}

EU_MEMBERS = {
    "AT": "Austria", "BE": "Belgium", "BG": "Bulgaria", "HR": "Croatia", "CY": "Cyprus",
    "CZ": "Czechia", "DK": "Denmark", "EE": "Estonia", "FI": "Finland", "FR": "France",
    "DE": "Germany", "GR": "Greece", "HU": "Hungary", "IE": "Ireland", "IT": "Italy",
    "LV": "Latvia", "LT": "Lithuania", "LU": "Luxembourg", "MT": "Malta", "NL": "Netherlands",
    "PL": "Poland", "PT": "Portugal", "RO": "Romania", "SK": "Slovakia", "SI": "Slovenia",
    "ES": "Spain", "SE": "Sweden",
}
EU_CODES = EU_MEMBERS.keys()

VERDICT_LABEL = {
    "green_mor": "MoR-Ready",
    "yellow_caution": "Caution",
    "red_local_counsel": "Local Counsel",
}
MATURITY_LABEL = {
    "enacted_active": "Enacted",
    "partial_or_pending": "Partial / Pending",
    "no_comprehensive_law": "No Omnibus Law",
}
ENUM_LABEL = {
    "self_serve": "Self-serve",
    "sales_quote": "Sales quote",
    "prelaunch_waitlist": "Waitlist",
    "address_only": "Address only",
    "partial": "Partial",
    "yes": "Yes",
    "planned": "Planned",
    "none": "None",
    "read_only_mcp": "Read-only MCP",
    "mandatory": "Mandatory",
    "threshold": "Conditional",
    "live": "Live",
    "strict_localization": "Strict localization",
    "with_safeguards_or_sccs": "Allowed with SCCs / safeguards",
    "threshold_only": "High threshold only",
    "draft_or_partial": "Draft / Partial",
    "commodity_live": "Commodity live",
    "niche_expensive": "Niche / High-cost",
    "free": "Allowed (unrestricted)",
    "with_sccs_or_safeguards": "Allowed with SCCs / safeguards",
    "permit_or_tia_required": "Permit or TIA required",
    "localization_required": "Strict localization",
    "conditional": "Conditional",
    "reachable": "Reachable",
    "waf_or_geo_blocked": "WAF / Geo-blocked",
    "degraded": "Degraded",
    "unreachable": "Unreachable",
    "merchant_of_record": "Merchant of Record",
    "tax_calculation_engine": "Tax engine only",
    "active": "Active",
    "winding_down": "Winding down · closes March 2027",
}


def human(val: object) -> str:
    s = str(val or "")
    return ENUM_LABEL.get(s, s.replace("_", " "))


def e(val: object) -> str:
    return html.escape(str(val or ""), quote=True)


ASSETS = ROOT / "assets"
REPO = "https://github.com/porterly-ai/regbench"
TIERS = {"Low": "0–17", "Moderate": "18–37", "High": "38–59", "Severe": "60–100"}
PILLARS = {
    "tax": ("Digital tax", 20),
    "rep": ("Privacy rep", 25),
    "portals": ("Portals", 30),
    "cloud": ("Cloud transfers", 25),
}


def icon(name: str) -> str:
    paths = {
        "moon": "M21 13A9 9 0 0 1 11 3a9 9 0 1 0 10 10Z",
        "sun": "M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.4 1.4m11.2 11.2L19 19M5 19l1.4-1.4M17.6 6.4 19 5M17 12a5 5 0 1 1-10 0 5 5 0 1 1 10 0",
        "code": "M7 7l-5 5 5 5m10-10 5 5-5 5M14 4l-4 16",
        "external": "M6 18 18 6M7 6h11v11",
        "download": "M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4",
        "search": "M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0M16 16l5 5",
        "reset": "M4 10a8 8 0 1 1 2 8M4 4v6h6",
        "plus": "M5 12h14m-7-7v14",
        "minus": "M5 12h14",
        "close": "M6 6l12 12M6 18 18 6",
        "back": "M20 12H4m6 6-6-6 6-6",
        "filters": "M3 7h4m4 0h10M3 17h10m4 0h4M7 5h4v4H7zM13 15h4v4h-4z",
        "sort": "M8 19V5M4 9l4-4 4 4m4-4v14m-4-4 4 4 4-4",
        "calendar": "M4 5h16v16H4zM8 3v4m8-4v4M4 10h16",
    }
    return (f'<svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none" '
            f'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
            f'<path d="{paths[name]}"/></svg>')


def shell(title: str, desc: str, canonical_path: str, current: str, body: str, jsonld: object,
          script: str = "") -> str:
    canonical = f"{ORIGIN}{canonical_path}"
    nav_items = [("/", "Country index", "home"), ("/providers/", "Providers", "providers"),
                 ("/reports/", "Reports", "reports"), ("/methodology/", "Methodology", "methodology")]
    nav = "".join(
        f'<a href="{href}"{" aria-current=\"page\"" if key == current else ""}>{label}</a>'
        for href, label, key in nav_items
    )
    nodes = jsonld if isinstance(jsonld, list) else [jsonld]
    if not any(n.get("@type") == "WebPage" for n in nodes):
        nodes.append({"@context": "https://schema.org", "@type": "WebPage", "name": title,
                      "description": desc, "url": canonical})
    if current in ("providers", "methodology", "reports"):
        nodes.append({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "RegBench", "item": ORIGIN + "/"},
            {"@type": "ListItem", "position": 2, "name": title, "item": canonical},
        ]})
    wordmark = (ASSETS / "wordmark.svg").read_text().replace("#111929", "currentColor").replace("#354ff1", "var(--accent)")
    script_tag = f'<script defer src="/assets/{script}"></script>' if script else ""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{canonical}">
<meta property="og:site_name" content="RegBench">
<meta property="og:type" content="website">
<meta property="og:title" content="{e(title)} | RegBench">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{ORIGIN}/assets/social.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="RegBench — SaaS launch friction index across 146 jurisdictions (172 countries)">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{ORIGIN}/assets/social.png">
<meta name="twitter:title" content="{e(title)} | RegBench">
<meta name="twitter:description" content="{e(desc)}">
<title>{e(title)} | RegBench</title>
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" type="image/svg+xml" href="/favicon.svg">
<link rel="icon" type="image/png" sizes="96x96" href="/favicon-96x96.png">
<link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png">
<link rel="preload" as="font" href="/assets/fonts/SpaceGrotesk.woff2" type="font/woff2" crossorigin>
<link rel="preload" as="font" href="/assets/fonts/Geist.woff2" type="font/woff2" crossorigin>
<script src="/assets/theme.js"></script>
<link rel="stylesheet" href="/assets/site.css">
<script type="application/ld+json">{json.dumps(nodes, separators=(",", ":"))}</script>
{script_tag}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header>
  <div class="wrap nav">
    <a class="brand" href="/">{wordmark}</a>
    <nav aria-label="Main">{nav}</nav>
    <div class="tools">
      <a href="/api/v1/jurisdictions.json">{icon("code")} JSON API</a>
      <a href="{REPO}">GitHub {icon("external")}</a>
      <button id="theme" type="button" aria-label="Dark mode" aria-pressed="false" hidden>{icon("moon")}{icon("sun")}</button>
    </div>
  </div>
</header>
<main id="main" class="wrap">{body}</main>
<footer>
  <div class="wrap">
    <div class="footLinks">
      <a href="/">Country index</a><a href="/providers/">Providers</a>
      <a href="/reports/">Reports</a><a href="/methodology/">Methodology</a><a href="/methodology/#monitor">Portal monitor</a>
      <a href="/methodology/#exports">Data exports</a><a href="{REPO}">GitHub (MIT)</a>
    </div>
    <p>Maintained by <a href="https://vitko.inc">Vitko, Inc.</a>,
    makers of <a href="https://porterly.ai">Porterly</a>. No tracking or third-party analytics.</p>
    <p>December 28, 2026 edition. Market triage only, not legal launch clearance. Confirm legal and tax obligations with local counsel.</p>
  </div>
</footer>
</body>
</html>
"""


def build_map_svg(world_map: dict, jurisdictions: list[dict]) -> str:
    # Separate overlapping Gulf pins with short leaders. Keep their true centers visible.
    offsets = {"BH": (13, -16), "QA": (22, -6), "AE": (25, 5), "KW": (7, -16), "IL": (-11, -4)}
    patterns = "".join(
        f'<pattern id="dots-{t}" class="{t}" width="4" height="4" patternUnits="userSpaceOnUse">'
        '<rect width="4" height="4" fill="var(--tone)" opacity=".24"/>'
        '<circle cx="2" cy="2" r="1.68" fill="var(--tone)"/></pattern>'
        for t in [*TIERS, "unscored"]
    )
    shapes, pins = [], []
    for c in jurisdictions:
        code = c["code"]
        score = c["score"]
        label = f'{e(c["name"])} · {score["total"]}/100 · {score["tier"]}'
        link = (f'<a data-code="{code}" class="place {score["tier"]}" href="/countries/{code.lower()}/" '
                f'aria-label="{label}">')
        if code in world_map["jurisdictions"]:
            shapes.append(f'{link}<path fill="url(#dots-{score["tier"]})" d="{world_map["jurisdictions"][code]}"/></a>')
        if code in world_map["pins"]:
            x, y = world_map["pins"][code]
            dx, dy = offsets.get(code, (0, 0))
            leader = f'<path class="leader" d="M{x} {y}l{dx} {dy}"/>' if dx else ""
            pins.append(f'{link}{leader}<circle cx="{x+dx}" cy="{y+dy}" r="5"/></a>')
    return (
        f'<svg id="map" viewBox="{world_map["viewBox"]}" role="group" aria-label="Global friction map">'
        f'<defs>{patterns}</defs>'
        f'<path class="grid" d="{world_map["graticule"]}"/>'
        f'<path class="unrated" fill="url(#dots-unscored)" d="{world_map["unbenchmarked"]}"/>'
        + "".join(shapes + pins) + "</svg>"
    )


def bar(value: int, maximum: int, tier: str = "") -> str:
    return (f'<svg class="bar {tier}" aria-hidden="true" viewBox="0 0 {maximum} 6" preserveAspectRatio="none">'
            f'<rect width="{value}" height="6"/></svg>')


def options(labels: dict) -> str:
    return "".join(f'<option value="{e(k)}">{e(v)}</option>' for k, v in labels.items())


def pill(key: str, label: str) -> str:
    return f'<span class="pill {key}">{e(label)}</span>'


def provider_status_for_country(p: dict, code: str) -> str:
    live = set(p.get("countries_live") or [])
    planned = set(p.get("countries_planned") or [])
    ref = set(p.get("countries_referral_or_advisory") or [])
    if code == "EU":
        if len(live & EU_CODES) >= 20 or "EU" in live:
            return "live"
        if "EU" in planned:
            return "planned"
        if "EU" in ref:
            return "referral"
        return "none"
    if code in live:
        return "live"
    if code in planned:
        return "planned"
    if code in ref:
        return "referral"
    return "none"


def field_summary(code: str, key: str, value: str) -> str:
    """A compact reading view with the full field always present in the HTML."""
    label = SHORT_FIELDS[key].get(code)
    if not label:
        return e(value)
    return f'<details class="field"><summary>{e(label)}</summary><p>{e(value)}</p></details>'


def build_home(jdoc: dict, world_map: dict, provider_count: int) -> str:
    jurisdictions = jdoc["jurisdictions"]
    count = len(jurisdictions)
    headings = {"rank": "#", "name": "Jurisdiction", "region": "Region", "total": "Friction",
                "tax": "Tax", "rep": "Rep", "portals": "Portals", "cloud": "Cloud",
                "verdict": "Launch verdict", "maturity": "Law status"}
    columns = "".join(
        f'<th scope="col" data-sort="{key}" aria-sort="{"ascending" if key == "rank" else "none"}">'
        f'<button type="button" aria-label="Sort by {"rank" if key == "rank" else label}">{label}{icon("sort")}</button></th>'
        for key, label in headings.items()
    )
    rows = []
    for c in jurisdictions:
        s, code, name = c["score"], c["code"], e(c["name"])
        mat, ver = c["regulatory_maturity"], c["launch_verdict"]
        metrics = "".join(
            f'<td class="metric" data-label="{label}">{s[key]}<small>/{maximum}</small></td>'
            for key, (label, maximum) in PILLARS.items()
        )
        member_match = '<small id="memberMatch" hidden></small>' if code == "EU" else ""
        rows.append(
            f'<tr data-code="{code}" data-region="{e(c["region"])}" data-tier="{s["tier"]}" '
            f'data-verdict="{ver}" data-maturity="{mat}" data-rank="{c["rank"]}">'
            f'<td class="check"><input type="checkbox" value="{code}" aria-label="Compare {name}"></td>'
            f'<td class="rank">{c["rank"]:02}</td>'
            f'<th scope="row"><a href="/countries/{code.lower()}/">{name}<span class="cc">{code}</span></a>{member_match}</th>'
            f'<td class="region">{e(c["region"])}</td>'
            f'<td class="score"><div>{s["total"]}{bar(s["total"], 100, s["tier"])}</div></td>'
            f'{metrics}<td class="verdict">{pill(ver, VERDICT_LABEL[ver])}</td>'
            f'<td class="law">{pill(mat, MATURITY_LABEL[mat])}</td></tr>'
        )

    counts = {tier: sum(c["score"]["tier"] == tier for c in jurisdictions) for tier in TIERS}
    legend = "".join(
        f'<button class="tier {t}" data-tier="{t}" aria-pressed="false" title="{counts[t]} jurisdictions">'
        f'<i></i>{t}<span>{bounds}</span></button>' for t, bounds in TIERS.items()
    )
    verdict_options = {
        key: f'{label} ({sum(c["launch_verdict"] == key for c in jurisdictions)})'
        for key, label in VERDICT_LABEL.items()
    }
    regions = sorted({c["region"] for c in jurisdictions})
    compact_compare = {
        c["code"]: {
            "name": c["name"],
            "rank": c["rank"],
            "score": c["score"],
            "verdict": VERDICT_LABEL[c["launch_verdict"]],
            "maturity": MATURITY_LABEL[c["regulatory_maturity"]],
            "vat_summary": SHORT_FIELDS["digital_vat_rate"].get(c["code"]),
            "vat": c["vat_billing"]["digital_vat_rate"],
            "mor": "Yes" if c["vat_billing"]["mor_handles_cleanly"] else "No / Partial",
            "rep": human(c["privacy_rep"]["local_rep_required"]),
            "self_serve": human(c["privacy_rep"]["self_serve_rep_available"]),
            "cloud": human(c["cloud_transfers"]["us_eu_cloud_allowed"]),
            "breach_summary": SHORT_FIELDS["breach_notice_window"].get(c["code"]),
            "breach": c["cloud_transfers"]["breach_notice_window"],
            "href": f"/countries/{c['code'].lower()}/",
        }
        for c in jurisdictions
    }

    compact_compare["EU"]["members"] = EU_MEMBERS
    compare_data = json.dumps(compact_compare, ensure_ascii=False).replace("<", "\\u003c")
    body = f"""
<a class="skip" href="#rankings">Skip to rankings</a>
<section class="atlas" aria-label="Global friction map">
  <div class="overview">
    <h1>SaaS launch <br>friction index</h1>
    <p>Transparent, rules-based triage across tax, privacy, filing and cloud rules for SaaS companies selling abroad without a local entity.</p>
    <p class="scopeNote">Headline scores assume a Merchant of Record (MoR) handles consumer tax. Direct B2C and Stripe Tax sellers still own tax registrations — open any country for direct-seller scores and mandatory launch gates.</p>
    <div class="numbers">
      <div><strong>{count}</strong>Jurisdictions</div>
      <div><strong>{jdoc["countries_represented"]}</strong>Countries</div>
      <a href="/providers/"><strong>{provider_count}</strong>Providers {icon("external")}</a>
    </div>
  </div>
  <div class="visual">
   <div class="canvas">
    {build_map_svg(world_map, jurisdictions)}
    <div class="zoom" role="group" aria-label="Map controls">
      <button id="in" aria-label="Zoom in">{icon("plus")}</button>
      <button id="out" aria-label="Zoom out" disabled>{icon("minus")}</button>
      <button id="reset" aria-label="Reset map" disabled>{icon("reset")}</button>
    </div>
    <small class="credit">Natural Earth</small>
    <div id="tip" role="tooltip"></div>
   </div>
   <div class="scale">
    <div class="tiers" role="group" aria-label="Filter by friction score, from low to severe">{legend}</div>
    <div class="unratedKey"><i></i>Unscored</div>
   </div>
  </div>
</section>

<section id="rankings" aria-labelledby="indexTitle">
  <div class="row">
    <div class="rankHeading"><h2 id="indexTitle">Rankings <span id="count" aria-live="polite">{count}</span></h2>
      <span class="instruction">Select 2–4 to compare</span></div>
    <div class="date">Updated {e(jdoc["updated_at"])}</div>
    <a class="btn" href="/api/v1/leaderboard.csv" download>{icon("download")} Download CSV</a>
  </div>
  <div class="filters">
    <label class="search">{icon("search")}<input id="q" type="search" placeholder="Country or code" aria-label="Search by country or code" aria-keyshortcuts="/"><kbd>/</kbd></label>
    <button type="button" class="btn" id="toggleFilters" aria-expanded="false" aria-controls="filterOptions">{icon("filters")} Filter &amp; sort</button>
    <div id="filterOptions">
      <select id="region" aria-label="Region"><option value="">All regions</option>{options({region: region for region in regions})}</select>
      <select id="verdict" aria-label="Launch verdict"><option value="">All verdicts</option>{options(verdict_options)}</select>
      <select id="maturity" aria-label="Regulatory maturity"><option value="">Law status</option>{options(MATURITY_LABEL)}</select>
      <select id="order" aria-label="Sort rankings">{options(headings | {"rank": "Rank"})}</select>
      <button id="direction" class="btn" aria-label="Reverse order">↑</button>
    </div>
    <span id="filterSummary" hidden></span>
    <button id="clear" hidden>Reset filters</button>
  </div>
  <div class="panel rankings">
    <table id="index">
      <thead><tr><th class="check" aria-label="Compare up to four jurisdictions"></th>{columns}</tr></thead>
      <tbody>{"".join(rows)}</tbody>
    </table>
    <div id="empty" hidden>No matching jurisdictions. Try another search or reset the filters.</div>
  </div>
</section>
<div id="tray" hidden>
  <div id="picks"></div>
  <span id="hint" role="status"></span>
  <button id="clearPicks">Clear</button><button id="open" class="btn primary">Compare</button>
</div>
<dialog id="compare" aria-labelledby="compareTitle">
  <div class="row"><h2 id="compareTitle">Compare jurisdictions</h2><form method="dialog"><button aria-label="Close">{icon("close")}</button></form></div>
  <div id="comparison"></div>
</dialog>
<script type="application/json" id="data">{compare_data}</script>
"""

    jsonld = [
        {
            "@context": "https://schema.org",
            "@type": "WebSite",
            "name": "RegBench",
            "url": ORIGIN,
            "description": f"Open-source global SaaS launch and privacy compliance friction benchmark across {jdoc['jurisdiction_count']} jurisdictions and {provider_count} representative providers.",
        },
        {
            "@context": "https://schema.org",
            "@type": "Dataset",
            "name": "RegBench Foreign SaaS Launch & Privacy Compliance Index (2026)",
            "description": f"Source-cited 0-100 friction scores across {jdoc['jurisdiction_count']} jurisdictions ({jdoc['countries_represented']} countries including EU-27) covering digital VAT, local privacy representation, government portals, and cross-border cloud transfers.",
            "url": ORIGIN + "/",
            "identifier": "https://doi.org/10.5281/zenodo.25785190",
            "sameAs": [
                "https://zenodo.org/records/25785190",
                "https://huggingface.co/datasets/porterly/regbench",
                REPO,
            ],
            "license": "https://opensource.org/licenses/MIT",
            "creator": {"@type": "Organization", "name": "Vitko, Inc.", "url": "https://vitko.inc"},
            "distribution": [
                {"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": f"{ORIGIN}/api/v1/jurisdictions.json"},
                {"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": f"{ORIGIN}/api/v1/leaderboard.csv"},
            ],
        },
    ]
    return shell(
        "Global SaaS Launch & Privacy Compliance Benchmark (2026)",
        f"Transparent, rules-based 0-100 foreign SaaS compliance friction index across {jdoc['jurisdiction_count']} jurisdictions ({jdoc['countries_represented']} countries) and {provider_count} privacy representative providers.",
        "/",
        "home",
        body,
        jsonld,
        "index.js",
    )


def responsive_table(headers: list[str], rows: list[list[str]]) -> str:
    """Rows contain escaped HTML. Repeat field labels when small screens stack cells."""
    headings = "".join(f'<th scope="col">{e(label)}</th>' for label in headers)
    body = []
    for row in rows:
        cells = "".join(
            f'<td data-label="{e(label)}">{cell}</td>'
            for label, cell in zip(headers, row, strict=True)
        )
        body.append(f'<tr>{cells}</tr>')
    return (f'<div class="panel"><table class="records"><thead><tr>{headings}</tr></thead>'
            f'<tbody>{"".join(body)}</tbody></table></div>')


def provider_slug(p: dict) -> str:
    return p["id"].replace("_", "-")


def provider_link(p: dict) -> str:
    return f'<strong><a href="/providers/{provider_slug(p)}/">{e(p["name"])}</a></strong>'


def services(p: dict) -> list[str]:
    return [
        e(human(p["handles_portal_filings"])),
        "Yes" if p["dpo_available"] else "No",
        e(human(p["api_or_mcp"])),
    ]


def locator(c: dict, world: dict) -> str:
    """Reuse the index projection. The complete world silhouette is cached across profiles."""
    code = c["code"]
    if code in world["pins"]:
        x, y = world["pins"][code]
        mark = f'<circle cx="{x}" cy="{y}" r="10"/>'
    else:
        mark = f'<path d="{world["jurisdictions"][code]}"/>'
    return (
        f'<svg class="locator {c["score"]["tier"]}" viewBox="{world["viewBox"]}" aria-hidden="true">'
        f'<use href="/assets/world.svg#land"/>{mark}</svg>'
    )


def source_list(sources: list[str]) -> str:
    groups = []
    for heading, entries in citations(sources).items():
        items = []
        for url, title, domain, note in entries:
            label = e(title)
            if url:
                label = (
                    f'<a href="{e(url)}" target="_blank" rel="noopener noreferrer">'
                    f'<span>{label}</span><small>{e(domain)} {icon("external")}</small></a>'
                )
            annotation = f'<p>{e(note)}</p>' if note else ""
            items.append(f"<li>{label}{annotation}</li>")
        groups.append(f'<div><h3>{heading}</h3><ul>{"".join(items)}</ul></div>')
    return "".join(groups)


def build_country_page(c: dict, providers: list[dict], world: dict, medians: dict, total_count: int) -> str:
    code = c["code"]
    s = c["score"]
    vb, pr, pf, ct = c["vat_billing"], c["privacy_rep"], c["portals_filings"], c["cloud_transfers"]
    ver, mat = c["launch_verdict"], c["regulatory_maturity"]

    prov_rows = []
    for p in providers:
        st = provider_status_for_country(p, code)
        # Dossiers list available service or advisory coverage. Plans are in the provider matrix.
        if st not in ("live", "referral"):
            continue
        st_label = "Live" if st == "live" else "Partner / Advisory"
        prov_rows.append([
            provider_link(p), pill(st, st_label), starting_price(p, code, st), *services(p),
        ])
    if not prov_rows:
        coverage = (
            '<p class="coverageNote">No live or advisory coverage among the <a href="/providers/">'
            f'{len(providers)} providers reviewed</a>.</p>'
        )
    else:
        prov_table = responsive_table(
            ["Provider", "Status", "Starting price", "Portal filings", "DPO", "API / MCP"], prov_rows
        )

        coverage = (
            '<section><div class="row"><h2>Provider availability</h2>'
            f'<a href="/providers/">All providers →</a></div>{prov_table}</section>'
        )

    deep_guide = PORTERLY_GUIDES.get(code)
    guide_callout = (
        f'<p class="guide"><a href="{e(deep_guide)}">{e(c["name"])} guide on Porterly {icon("external")}</a></p>'
        if deep_guide else ""
    )
    kpis = "".join(
        f'<a href="#{key}"><span>{label}</span><b>{s[key]}<small> / {limit}</small></b>'
        f'<svg class="bar" viewBox="0 0 {limit} 10" preserveAspectRatio="none" aria-hidden="true">'
        f'<rect width="{s[key]}" height="10"/><path d="M{medians[key]},0v10"/></svg>'
        f'<span class="reference">Median {medians[key]:g}</span></a>'
        for key, (label, limit) in PILLARS.items()
    )
    regulator = f'<a href="{e(pr["regulator_url"])}" target="_blank" rel="noopener noreferrer">'
    if code in SHORT_FIELDS["regulator"]:
        regulator = field_summary(code, "regulator", pr["regulator"]) + regulator + "Official site ↗</a>"
    else:
        regulator += e(pr["regulator"]) + "</a>"
    scope = ""
    if pr.get("local_rep_threshold"):
        scope = f'<dt>When it applies</dt><dd>{field_summary(code, "local_rep_threshold", pr["local_rep_threshold"])}</dd>'
    lead = LEADS.get(code, c["status_2026"])
    context = ""
    if code == "EU":
        context = (
            f'<details class="context"><summary>{len(EU_MEMBERS)} countries share this score</summary>'
            f'<p>This baseline covers EU-wide rules. National requirements can vary.</p>'
            f'<p>{", ".join(EU_MEMBERS.values())}</p></details>'
        )
    original_notes = []
    if lead != c["status_2026"]:
        original_notes.append(f'<p>{e(c["status_2026"])}</p>')
    notes = {}
    for key, label in (("vat_billing", "Billing and tax"), ("privacy_rep", "Privacy"),
                       ("portals_filings", "Filings"), ("cloud_transfers", "Cloud transfers")):
        raw_note = c[key]["notes"]
        notes[key] = NOTE_SUMMARIES[key].get(code, raw_note)
        if notes[key] != raw_note:
            original_notes.append(f'<p><strong>{label}</strong>{e(raw_note)}</p>')
    original = ""
    if original_notes:
        original = (
            '<details class="context"><summary>Original research notes (2026)</summary>'
            f'{"".join(original_notes)}</details>'
        )

    gates = c.get("mandatory_gates") or []
    if gates:
        gates_html = "".join(f'<span class="gatePill">{e(g)}</span>' for g in gates)
    else:
        gates_html = '<span class="gatePill clear">No mandatory privacy or licensing gate identified</span>'
    direct_delta = s.get("direct_b2c_delta", 0)
    direct_total = s.get("direct_b2c_total", s["total"])
    direct_detail = (
        f'+{direct_delta} tax friction — Stripe Tax calculates only, does not remit'
        if direct_delta > 0
        else "No additional indirect-tax registration delta"
    )
    b2b_detail = (
        "Reverse charge applies (verify buyer VAT/tax ID)"
        if vb["b2b_reverse_charge"]
        else "No blanket reverse charge — verify B2B taxability"
    )
    triage_strip = f"""
<div class="triageStrip panel">
  <div class="triageCell">
    <h2>Sales-model assumptions</h2>
    <ul class="triageList">
      <li><strong>MoR checkout (baseline):</strong> {s["total"]}/100 <small>(Paddle, FastSpring, Stripe Managed Payments)</small></li>
      <li><strong>Direct B2C / Stripe Tax:</strong> {direct_total}/100 <small>({direct_detail})</small></li>
      <li><strong>Direct B2B:</strong> <small>{b2b_detail}</small></li>
    </ul>
  </div>
  <div class="triageCell">
    <h2>Mandatory gates (separate from score)</h2>
    <div class="gateList">{gates_html}</div>
    <p class="triageNote">Rules-based triage score, not legal launch clearance. One mandatory permit can block launch regardless of total score.</p>
  </div>
</div>"""

    rm = c.get("review_metadata") or {}
    reviewed_at = rm.get("legal_reviewed_at") or "2026-12-27"
    vtier = rm.get("verification_tier") or "secondary_research"
    vtier_label = "Primary-source checked" if vtier == "primary_source_checked" else "Secondary desktop research"
    vtier_cls = "green_mor" if vtier == "primary_source_checked" else "partial_or_pending"
    stat_cites = rm.get("statutory_citations") or []
    claims_html = ""
    if stat_cites:
        items = "".join(
            f'<li><strong>{e(item["claim"])}</strong>'
            f'<small>{e(item["authority"])} · Checked {e(item["checked_at"])}</small></li>'
            for item in stat_cites
        )
        claims_html = f'<ul class="claimList">{items}</ul>'
    review_section = f"""
<section class="reviewMeta panel">
  <h2>Legal review &amp; claim currency</h2>
  <div class="reviewHead">
    {pill(vtier_cls, vtier_label)}
    <span>Last legally reviewed: <strong>{e(reviewed_at)}</strong></span>
    <span>Automated portal probes check HTTP reachability only, not legal currency.</span>
  </div>
  {claims_html}
</section>"""

    body = f"""
<a class="back" href="/#rankings">{icon("back")} Country index</a>
<div class="country">
  <div>
    <div class="meta">{code} &nbsp; / &nbsp; {e(c["region"])} &nbsp; / &nbsp; Rank {c["rank"]} of {total_count}</div>
    <h1>{e(c["name"])}</h1>
    <div class="tags">{pill(ver, VERDICT_LABEL[ver])}{pill(mat, MATURITY_LABEL[mat])}</div>
    <p class="status">{e(lead)}</p>
  </div>
  {locator(c, world)}
  <div class="total {s["tier"]}">
    <div>Friction score</div><b>{s["total"]}<small> / 100</small></b>
    {pill(s["tier"], s["tier"])}
    <span class="modelTag">MoR B2C baseline</span>
  </div>
</div>
{context}
{triage_strip}
<div class="kpis panel">{kpis}</div>
<div class="row"><h2>Score breakdown</h2><a href="/methodology/">Scoring rules →</a></div>
<div class="grid2">
  <div class="card" id="tax">
    <h3>Billing &amp; digital tax</h3>
    <dl class="kv">
      <dt>Digital VAT / GST</dt><dd>{field_summary(code, "digital_vat_rate", vb["digital_vat_rate"])}</dd>
      <dt>Threshold</dt><dd>{field_summary(code, "non_resident_threshold", vb["non_resident_threshold"])}</dd>
      <dt>B2B reverse charge</dt><dd>{"Yes" if vb["b2b_reverse_charge"] else "No / Conditional"}</dd>
      <dt>Local tax representative</dt><dd>{"Required for direct sales" if vb["fiscal_rep_required"] else "Not required"}</dd>
      <dt>Merchant of record</dt><dd>{"Handles tax" if vb["mor_handles_cleanly"] else "Limited or no tax coverage"}</dd>
    </dl>
    <details><summary>Tax collection and exemptions</summary><p>{e(notes["vat_billing"])}</p></details>
  </div>
  <div class="card" id="rep">
    <h3>Privacy &amp; local representation</h3>
    <dl class="kv">
      <dt>Statute</dt><dd>{field_summary(code, "statute", pr["statute"])}</dd>
      <dt>Regulator</dt><dd>{regulator}</dd>
      <dt>Local representative</dt><dd>{e(human(pr["local_rep_required"]))}</dd>
      {scope}
      <dt>Unlimited representative liability</dt><dd>{"Yes" if pr["unlimited_rep_liability"] else "No"}</dd>
      <dt>Self-service options</dt><dd>{e(human(pr["self_serve_rep_available"]))}</dd>
    </dl>
    <details><summary>Who needs a representative</summary><p>{e(notes["privacy_rep"])}</p></details>
  </div>
  <div class="card" id="portals">
    <h3>Government portals &amp; filings</h3>
    <dl class="kv">
      <dt>Mandatory registration</dt><dd>{"Yes" if pf["mandatory_registration"] else "No"}</dd>
      <dt>Local ID or attestation</dt><dd>{"Yes" if pf["local_id_or_attestation_wall"] else "No"}</dd>
      <dt>Prior approval or dossier</dt><dd>{"Yes" if pf["pre_approval_license_or_dossier"] else "No"}</dd>
      <dt>ISP blocking risk</dt><dd>{"Yes" if pf["isp_blocking_risk"] else "No"}</dd>
      <dt>Filing timeline</dt><dd>{field_summary(code, "filing_clock_or_sla", pf["filing_clock_or_sla"])}</dd>
    </dl>
    <details><summary>Registration and filing rules</summary><p>{e(notes["portals_filings"])}</p></details>
  </div>
  <div class="card" id="cloud">
    <h3>Cloud hosting &amp; transfers</h3>
    <dl class="kv">
      <dt>US/EU cloud hosting</dt><dd>{e(human(ct["us_eu_cloud_allowed"]))}</dd>
      <dt>Overseas storage permit</dt><dd>{"Required" if ct["overseas_storage_permit_required"] else "Not required"}</dd>
      <dt>Breach notice</dt><dd>{field_summary(code, "breach_notice_window", ct["breach_notice_window"])}</dd>
      <dt>Data protection officer</dt><dd>{e(human(ct["dpo_required"]))}</dd>
    </dl>
    <details><summary>Transfers and breach reporting</summary><p>{e(notes["cloud_transfers"])}</p></details>
  </div>
</div>

{coverage}
{review_section}
<section class="sources">
  <h2>Sources</h2>
  {source_list(c.get("primary_sources") or [])}
  {original}
  {guide_callout}
</section>
"""

    jsonld = [
        {
            "@context": "https://schema.org",
            "@type": "WebPage",
            "name": f"{c['name']} Foreign SaaS Launch & Privacy Compliance Benchmark (2026)",
            "url": f"{ORIGIN}/countries/{code.lower()}/",
            "description": f"{c['name']} scores {s['total']}/100 ({s['tier']}) on the RegBench Foreign SaaS Launch Friction Index. {lead}",
        },
        {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Country Index", "item": f"{ORIGIN}/"},
                {"@type": "ListItem", "position": 2, "name": c["name"], "item": f"{ORIGIN}/countries/{code.lower()}/"},
            ],
        },
    ]
    return shell(
        f"{c['name']} ({code}) SaaS Compliance Benchmark — {s['total']}/100",
        f"{c['name']} foreign SaaS compliance friction score ({s['total']}/100, {s['tier']}): digital VAT, local privacy rep, government portals, cloud hosting, and provider coverage.",
        f"/countries/{code.lower()}/",
        "home",
        body,
        jsonld,
    )


def starting_price(provider: dict, country_code: str | None = None, status: str | None = None) -> str:
    """Separate billing and market qualifiers without losing them on small screens.

    When country_code is provided, render that jurisdiction's verified price rather
    than leaking an EU/UK headline rate onto quote-only or differently priced markets.
    """
    display = provider["starting_price_display"]
    link_pricing = bool(provider.get("pricing_url"))
    if country_code:
        cmap = provider.get("country_pricing") or {}
        if country_code in cmap:
            display = cmap[country_code]
        elif country_code in EU_CODES and "EU" in cmap:
            display = cmap["EU"]
        elif status == "referral":
            display = "Quote only (partner/advisory)"
        elif status == "planned":
            display = "Planned waitlist (no published price)"
        low = display.lower()
        if any(tok in low for tok in ("partner", "advisory", "waitlist", "price on request")):
            link_pricing = False
    price, _, qualifiers = display.partition(" (")
    label = f'<b>{e(price)}</b>'
    if link_pricing:
        label = f'<a href="{e(provider["pricing_url"])}">{label} ↗</a>'
    if qualifiers:
        label += f'<small>({e(qualifiers)}</small>'
    return f'<div class="price">{label}</div>'


def build_providers_page(pdoc: dict) -> str:
    providers = pdoc["providers"]
    mors = pdoc["mor_tax_providers"]

    prows = []
    for p in providers:
        live = p.get("countries_live") or []
        planned = p.get("countries_planned") or []
        non_eu_live = [x for x in live if x not in EU_CODES and x not in {"GB", "CH", "NO", "IS", "LI", "MC"}]
        ps = p["score"]
        prows.append([
            f'<b>#{p["rank"]}</b>',
            provider_link(p),
            f'<b>{ps["total"]}</b><small>/100</small>',
            pill(p["model"], human(p["model"])),
            starting_price(p),
            str(len(live)),
            e(", ".join(non_eu_live)) or "—",
            e(", ".join(planned)) or "—",
            *services(p),
        ])

    key_markets = ["EU", "GB", "CH", "TR", "TH", "KR", "CN", "EG", "SA", "AE", "VN", "ID", "EC", "PE", "RW"]

    def coverage(markets: list[str], layout: str) -> str:
        # Multiple short tables keep all coverage visible on phones without horizontal scrolling.
        head = "".join(f'<th scope="col"><a href="/countries/{m.lower()}/">{m}</a></th>' for m in markets)
        rows = []
        for provider in providers:
            cells = []
            for m in markets:
                status = provider_status_for_country(provider, m)
                label = {"live": "Live", "planned": "Waitlist", "referral": "Partner", "none": "None"}[status]
                cells.append(f'<td><span class="tile {status}" title="{m} · {label}">{label}</span></td>')
            rows.append(f'<tr><th scope="row"><a href="/providers/{provider_slug(provider)}/">{e(provider["name"])}</a></th>{"".join(cells)}</tr>')
        return (f'<table class="heat {layout}"><thead><tr><th>Provider</th>{head}</tr></thead>'
                f'<tbody>{"".join(rows)}</tbody></table>')

    heat = coverage(key_markets, "wide") + "".join(
        coverage(key_markets[i:i + 5], "compact") for i in range(0, len(key_markets), 5)
    )
    provider_table = responsive_table(
        ["#", "Provider", "Score", "Model", "Starting price", "Live countries", "Outside Europe", "Planned",
         "Portal filings", "DPO", "API / MCP"], prows
    )

    tax_notes = {
        "paddle": "Paddle resells the product and handles checkout, billing and indirect tax.",
        "stripe_tax": "Stripe Tax calculates tax and tracks thresholds. The merchant registers, files and pays.",
        "lemon_squeezy": "New store sign-ups closed in November 2026. Processing ends March 31, 2027.",
        "dodo_payments": "Buyer coverage is broader than merchant eligibility. Some countries restrict onboarding.",
        "fastspring": "FastSpring acts as Merchant of Record and remits indirect tax across 70+ registered jurisdictions.",
        "stripe_managed_payments": "Stripe’s Merchant of Record (via Link), succeeding Lemon Squeezy across 80+ buyer countries.",
    }
    mor_cards = "".join(
        f'<div class="card"><h3><a href="/providers/{provider_slug(m)}/">{e(m["name"])}</a>'
        f' <span class="pill {"green_mor" if m.get("status_2026") == "active" else "yellow_caution"}">{e(human(m.get("status_2026", "active")))}</span></h3>'
        f'<p>{e(tax_notes.get(m["id"], m["notes"]))}</p>'
        f'<dl class="kv"><dt>Model</dt><dd>{e(human(m.get("model", "")))}</dd>'
        f'<dt>Tax / VAT scope</dt><dd>{e(m.get("vat_tax_countries_coverage") or "Indirect tax / VAT")}</dd>'
        f'<dt>Tax remittance</dt><dd>{"Provider" if m.get("handles_tax_remittance") else "Merchant"}</dd></dl>'
        f'<p class="note"><a href="/providers/{provider_slug(m)}/">Full profile &amp; sources →</a></p></div>'
        for m in mors
    )

    body = f"""
<div class="intro">
  <div><h1>Provider benchmark</h1>
    <p>Deterministic 0–100 readiness &amp; global coverage scores across {len(providers)} privacy representatives and {len(mors)} Merchant of Record / tax services. Click any provider for verified country-by-country pricing.</p>
  </div>
  <div class="date">{icon("calendar")} Updated {e(pdoc["updated_at"])}</div>
</div>
<div class="jump"><a href="#providers">Representatives</a><a href="#coverage">Coverage</a><a href="#tax">Tax services</a><a href="/methodology/#provider-rubric">Scoring rules</a></div>
<section id="providers">
  <h2>Privacy representatives (ranked 0–100)</h2>
  {provider_table}
  <p class="note">Higher scores reflect transparent self-serve pricing (25), live + non-EU reach (30), portal filings + DPO depth (30), and API/MCP readiness (15). Zero tracked providers exceed 70/100 today. “Outside Europe” excludes EU-27, UK, CH, NO, IS, LI and MC.</p>
</section>
<section id="coverage">
  <h2>Coverage by market</h2>
  <div class="insights">
    <p><strong>€150–€420 / year</strong>European entry plans from DataRep, Prighter and Engage Compliance.</p>
    <p><strong>Self-service gaps</strong>No live coverage in this sample for Egypt, Saudi Arabia, UAE, Vietnam, Indonesia, Ecuador or Rwanda.</p>
  </div>
  <div class="panel">{heat}</div>
  <p class="note">Live includes quoted plans. Partner means referral or advice. Waitlist means planned coverage.</p>
</section>
<section id="tax">
  <h2>Merchant of Record &amp; tax engines</h2>
  <p class="lead">None of these services provides privacy representation, DPO appointments or regulator filings.</p>
  <div class="grid2">{mor_cards}</div>
</section>
"""
    jsonld = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": "Global Privacy Representative Provider Benchmark (2026)",
        "url": f"{ORIGIN}/providers/",
        "description": f"Transparent, rules-based 2026 comparison of {len(providers)} privacy representative providers and {len(mors)} Merchant of Record / tax services across per-country pricing and non-EU coverage.",
    }
    return shell(
        "Privacy Representative Provider Benchmark (2026)",
        f"Quantitative 2026 comparison of {len(providers)} privacy representative providers (Prighter, DataRep, EDPO, Kooru, Formiti, Engage Compliance, GRC Solutions, MyData-TRUST, Turkey Representative, KoreaAgent, Porterly and more) across per-country pricing and non-EU coverage.",
        "/providers/",
        "providers",
        body,
        jsonld,
    )


def build_provider_profile(p: dict, total_providers: int, by_code: dict[str, dict], updated_at: str) -> str:
    slug = provider_slug(p)
    s = p["score"]
    live = list(p.get("countries_live") or [])
    planned = list(p.get("countries_planned") or [])
    ref = list(p.get("countries_referral_or_advisory") or [])

    # Consolidate EU-27 into a single EU row when 20+ EU members are live
    eu_live_count = sum(1 for c in live if c in EU_CODES)
    market_rows_data: list[tuple[str, str]] = []
    seen: set[str] = set()
    if eu_live_count >= 20 or "EU" in live:
        market_rows_data.append(("EU", "live"))
        seen.add("EU")
        seen.update(EU_CODES)
    for code in live:
        if code not in seen:
            market_rows_data.append((code, "live"))
            seen.add(code)
    for code in planned:
        if code not in seen:
            market_rows_data.append((code, "planned"))
            seen.add(code)
    for code in ref:
        if code not in seen:
            market_rows_data.append((code, "referral"))
            seen.add(code)

    def mrow(code: str, st: str) -> list[str]:
        j = by_code.get(code)
        name_html = (
            f'<strong><a href="/countries/{code.lower()}/">{e(j["name"])}</a></strong> <code>{code}</code>'
            if j else f'<strong>{e(code)}</strong>'
        )
        st_label = {"live": "Live", "planned": "Planned / Waitlist", "referral": "Partner / Advisory"}[st]
        fric = f'{j["score"]["total"]}/100' if j else "—"
        return [name_html, pill(st, st_label), starting_price(p, code, st), fric]

    market_table = (
        responsive_table(["Jurisdiction", "Coverage status", "Verified country price", "Country friction"], [mrow(c, st) for c, st in market_rows_data])
        if market_rows_data
        else '<p class="coverageNote">No live, planned, or partner countries listed.</p>'
    )

    kpis = "".join(
        f'<a href="/methodology/#provider-rubric"><span>{label}</span><b>{s[key]}<small> / {limit}</small></b>'
        f'<svg class="bar" viewBox="0 0 {limit} 10" preserveAspectRatio="none" aria-hidden="true">'
        f'<rect width="{s[key]}" height="10"/></svg></a>'
        for key, (label, limit) in [
            ("transparency", ("Pricing & onboarding", 25)),
            ("coverage", ("Geographic reach", 30)),
            ("operations", ("Filings & DPO", 30)),
            ("developer", ("API & MCP", 15)),
        ]
    )

    sources_html = "".join(
        f'<li><a href="{e(src)}" target="_blank" rel="noopener noreferrer">{e(src)} ↗</a></li>'
        for src in (p.get("sources") or [])
    )
    pricing_btn = (
        f'<a class="btn" href="{e(p["pricing_url"])}" target="_blank" rel="noopener noreferrer">Official pricing {icon("external")}</a>'
        if p.get("pricing_url") else ""
    )

    body = f"""
<a class="back" href="/providers/">{icon("back")} Provider benchmark</a>
<div class="country">
  <div>
    <div class="meta">PRIVACY REPRESENTATIVE &nbsp; / &nbsp; Rank #{p["rank"]} of {total_providers} &nbsp; / &nbsp; Updated {e(updated_at)}</div>
    <h1>{e(p["name"])}</h1>
    <div class="tags">{pill(p["model"], human(p["model"]))}{pill("enacted_active" if s["total"] >= 55 else ("partial_or_pending" if s["total"] >= 35 else "no_comprehensive_law"), s["tier"])}</div>
    <p class="status">{e(p["notes"])}</p>
    <div class="exports">
      <a class="btn primary" href="{e(p["url"])}" target="_blank" rel="noopener noreferrer">Official website {icon("external")}</a>
      {pricing_btn}
    </div>
  </div>
  <div class="total {"Low" if s["total"] >= 55 else ("Moderate" if s["total"] >= 35 else "High")}">
    <div>Provider score</div><b>{s["total"]}<small> / 100</small></b>
    {pill("enacted_active" if s["total"] >= 55 else "no_comprehensive_law", s["tier"])}
  </div>
</div>
<div class="kpis panel">{kpis}</div>
<div class="grid2">
  <div class="card">
    <h3>Pricing &amp; onboarding ({s["transparency"]}/25)</h3>
    <dl class="kv">
      <dt>Onboarding model</dt><dd>{e(human(p["model"]))}</dd>
      <dt>Published pricing</dt><dd>{"Yes" if p["pricing_transparent"] else "No (quote / waitlist)"}</dd>
      <dt>Headline summary</dt><dd>{e(p["starting_price_display"])}</dd>
    </dl>
  </div>
  <div class="card">
    <h3>Operations &amp; tooling ({s["operations"] + s["developer"]}/45)</h3>
    <dl class="kv">
      <dt>Portal filings</dt><dd>{e(human(p["handles_portal_filings"]))}</dd>
      <dt>Outsourced DPO</dt><dd>{"Available" if p["dpo_available"] else "No"}</dd>
      <dt>API / MCP</dt><dd>{e(human(p["api_or_mcp"]))}</dd>
      <dt>Live countries</dt><dd>{len(live)} total ({s["non_eu_live_count"]} outside Europe)</dd>
    </dl>
  </div>
</div>
<section>
  <h2>Country-by-country coverage &amp; verified pricing</h2>
  <p class="lead">Verified rates per jurisdiction as of {e(updated_at)}. Non-EU partner and advisory markets are explicitly marked quote-only when no flat rate is published.</p>
  {market_table}
</section>
<section class="card">
  <h2>Primary sources</h2>
  <ul>{sources_html}</ul>
</section>
"""
    jsonld = [
        {
            "@context": "https://schema.org",
            "@type": "WebPage",
            "name": f"{p['name']} Privacy Representative Review & 2026 Pricing",
            "url": f"{ORIGIN}/providers/{slug}/",
            "description": f"{p['name']} scores {s['total']}/100 ({s['tier']}, Rank #{p['rank']} of {total_providers}) on RegBench. {p['starting_price_display']}.",
        },
        {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Providers", "item": f"{ORIGIN}/providers/"},
                {"@type": "ListItem", "position": 2, "name": p["name"], "item": f"{ORIGIN}/providers/{slug}/"},
            ],
        },
    ]
    return shell(
        f"{p['name']} — Privacy Representative Benchmark ({s['total']}/100)",
        f"{p['name']} 2026 country-by-country pricing, live vs. planned coverage ({len(live)} live countries), portal filings, DPO, and rules-based {s['total']}/100 RegBench score.",
        f"/providers/{slug}/",
        "providers",
        body,
        jsonld,
    )


def build_mor_profile(m: dict, updated_at: str) -> str:
    slug = provider_slug(m)
    sources_html = "".join(
        f'<li><a href="{e(src)}" target="_blank" rel="noopener noreferrer">{e(src)} ↗</a></li>'
        for src in (m.get("sources") or [])
    )
    status_cls = "green_mor" if m.get("status_2026") == "active" else "yellow_caution"
    body = f"""
<a class="back" href="/providers/#tax">{icon("back")} Provider benchmark</a>
<div class="intro">
  <div>
    <div class="meta">MERCHANT OF RECORD / TAX ENGINE &nbsp; / &nbsp; Updated {e(updated_at)}</div>
    <h1>{e(m["name"])}</h1>
    <div class="tags">{pill(status_cls, human(m.get("status_2026", "active")))}{pill("enacted_active", human(m.get("model", "")))}</div>
    <p>{e(m["notes"])}</p>
  </div>
  <a class="btn primary" href="{e(m["url"])}" target="_blank" rel="noopener noreferrer">Official website {icon("external")}</a>
</div>
<div class="grid2">
  <div class="card">
    <h3>Pillar 1: Billing &amp; indirect tax</h3>
    <dl class="kv">
      <dt>Model</dt><dd>{e(human(m.get("model", "")))}</dd>
      <dt>Tax / VAT scope</dt><dd>{e(m.get("vat_tax_countries_coverage") or "Indirect tax / VAT")}</dd>
      <dt>Handles tax remittance?</dt><dd>{"Yes (as Merchant of Record)" if m.get("handles_tax_remittance") else "No (calculation only — merchant registers & files)"}</dd>
      <dt>2026 status</dt><dd>{e(human(m.get("status_2026", "active")))}</dd>
    </dl>
  </div>
  <div class="card">
    <h3>Pillars 2–4: Privacy &amp; local representation</h3>
    <dl class="kv">
      <dt>GDPR / PDPL / PDPA rep</dt><dd>None — does not act as statutory local privacy representative</dd>
      <dt>DPO &amp; regulator filings</dt><dd>None — see <a href="/providers/">benchmarked privacy representatives →</a></dd>
      <dt>MoR-ready markets</dt><dd><a href="/reports/mor-ready-countries/">View 37 low-friction MoR-ready jurisdictions →</a></dd>
    </dl>
  </div>
</div>
<section class="card">
  <h2>Primary sources</h2>
  <ul>{sources_html}</ul>
</section>
"""
    jsonld = [
        {
            "@context": "https://schema.org",
            "@type": "WebPage",
            "name": f"{m['name']} — Global SaaS Tax vs. Privacy Compliance Scope (2026)",
            "url": f"{ORIGIN}/providers/{slug}/",
            "description": f"{m['name']} tax/VAT coverage ({m.get('vat_tax_countries_coverage', '')}) and privacy compliance boundaries for foreign SaaS companies.",
        },
        {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Providers", "item": f"{ORIGIN}/providers/"},
                {"@type": "ListItem", "position": 2, "name": m["name"], "item": f"{ORIGIN}/providers/{slug}/"},
            ],
        },
    ]
    return shell(
        f"{m['name']} — Tax & Privacy Compliance Scope (2026)",
        f"{m['name']} indirect tax / VAT coverage for foreign SaaS companies and why Merchants of Record do not replace GDPR Art. 27, Egypt PDPL, or Saudi PDPL local privacy representatives.",
        f"/providers/{slug}/",
        "providers",
        body,
        jsonld,
    )


def build_methodology_page(portal_doc: dict, total_count: int) -> str:
    probes = portal_doc.get("probes") or []
    statuses = dict.fromkeys(r["status"] for r in probes)
    results = "".join(
        pill(status, f'{sum(r["status"] == status for r in probes)} {human(status)}')
        for status in statuses
    )
    probe_rows = [
        [
            f'<strong><a href="/countries/{r["code"].lower()}/">{e(r["country"])}</a></strong>',
            f'<a href="{e(r["url"])}">{e(r["regulator"])} ↗</a>',
            pill(r["status"], human(r["status"])), e(r["http_code"] or "—"),
            f'{r["latency_ms"]} ms', e(r["note"]) or "—",
        ]
        for r in probes
    ]
    monitor = responsive_table(["Country", "Regulator portal", "Status", "HTTP", "Latency", "Note"], probe_rows)
    body = f"""
<div class="intro">
  <div><h1>Methodology</h1>
    <p>A transparent, rules-based 0–100 market triage index. Higher scores indicate more operational friction for a foreign SaaS company without a local entity.</p>
  </div>
  <a class="btn" href="{REPO}/blob/main/scripts/score.py">{icon("code")} Scoring code {icon("external")}</a>
</div>
<div class="jump"><a href="#assumptions">Assumptions &amp; scope</a><a href="#rubric">Country rubric</a><a href="#provider-rubric">Provider rubric</a><a href="#maturity">Law status</a><a href="#monitor">Portals</a><a href="#exports">Exports</a></div>
<section class="card" id="assumptions">
  <h2>Assumptions, sales models &amp; triage scope</h2>
  <dl class="kv">
    <dt>Headline sales model</dt><dd><strong>Merchant of Record (MoR) B2C checkout</strong> (e.g. Paddle, FastSpring, Stripe Managed Payments). Each country dossier also displays a <strong>Direct B2C / Stripe Tax</strong> score (+12 tax points where non-resident digital VAT/GST/sales tax applies, since Stripe Tax calculates tax but does not register or remit) and notes <strong>Direct B2B</strong> reverse-charge availability.</dd>
    <dt>Triage vs. clearance</dt><dd>A low friction score is <strong>not legal launch clearance</strong>. Every country dossier lists discrete <strong>Mandatory gates</strong> (local representative, prior transfer permit, portal registration, localization) separately from the aggregate score because one mandatory permit can block launch regardless of total points.</dd>
    <dt>Editorial weights</dt><dd>The pillar weights (20 / 25 / 30 / 25) are explicit editorial judgments, not universal truth — the calculation is deterministic and auditable in <code>scripts/score.py</code>.</dd>
    <dt>Legal review vs. portal probes</dt><dd>Each country tracks <code>legal_reviewed_at</code> and <code>verification_tier</code> separately from automated HTTP portal probes. A reachable portal never establishes that legal summaries are current.</dd>
  </dl>
</section>
<section id="rubric">
<h2>How scores add up</h2>
<div class="grid2">
  <div class="card">
    <h3>Billing &amp; digital tax <span>20 pts</span></h3>
    <dl>
      <dt>Merchant of Record cannot fully handle consumer tax</dt><dd>+12</dd>
      <dt>Direct registration requires a local fiscal rep</dt><dd>+6</dd>
      <dt>No clear B2B reverse-charge exclusion</dt><dd>+2</dd>
    </dl>
  </div>
  <div class="card">
    <h3>Privacy representative <span>25 pts</span></h3>
    <dl>
      <dt>Mandatory, draft or partial, or conditional rule</dt><dd>+11 / 6 / 4</dd>
      <dt>Unlimited representative liability</dt><dd>+5</dd>
      <dt>No provider, high-cost or quote-only options, or self-service</dt><dd>+9 / 6 / 0</dd>
    </dl>
    <p class="note">Provider points apply only when a rep rule exists. Without an omnibus law, this pillar scores zero.</p>
  </div>
  <div class="card">
    <h3>Portals &amp; filings <span>30 pts</span></h3>
    <dl>
      <dt>Mandatory registration</dt><dd>+8</dd>
      <dt>Local ID, attestation or branch requirement</dt><dd>+8</dd>
      <dt>Prior approval, license or time-sensitive filing</dt><dd>+8</dd>
      <dt>Risk of network blocking</dt><dd>+6</dd>
    </dl>
  </div>
  <div class="card">
    <h3>Cloud &amp; transfers <span>25 pts</span></h3>
    <dl>
      <dt>Strict localization, permit or impact assessment, safeguards, or free transfer</dt><dd>+18 / 12 / 5 / 0</dd>
      <dt>Separate overseas storage approval</dt><dd>+4</dd>
      <dt>Mandatory or conditional data protection officer</dt><dd>+3 / 1</dd>
    </dl>
  </div>
</div>
<p class="note">For rows with multiple values, use the points for the matching condition. Country profiles show the median for each pillar across all {total_count} jurisdictions.</p>
</section>
<section id="provider-rubric">
<h2>How provider scores add up (0–100)</h2>
<p class="lead">Every privacy representative provider is scored deterministically by <code>compute_provider_score()</code> in <a href="{REPO}/blob/main/scripts/score.py"><code>scripts/score.py</code></a>. Higher scores indicate stronger self-serve global coverage and operational depth.</p>
<div class="grid2">
  <div class="card">
    <h3>Pricing &amp; onboarding <span>25 pts</span></h3>
    <dl>
      <dt>Publicly published pricing (no sales call required)</dt><dd>+15</dd>
      <dt>Direct online self-serve checkout</dt><dd>+10</dd>
    </dl>
  </div>
  <div class="card">
    <h3>Geographic &amp; non-EU reach <span>30 pts</span></h3>
    <dl>
      <dt>Live footprint: 30+ / 20–29 / 5–19 / 1–4 / 0 countries</dt><dd>+15 / 12 / 9 / 6 / 0</dd>
      <dt>Live coverage outside Europe (5 pts for 1st market, +2 each additional, max 15)</dt><dd>+0 to 15</dd>
    </dl>
  </div>
  <div class="card">
    <h3>Portal filings &amp; DPO depth <span>30 pts</span></h3>
    <dl>
      <dt>Government portal filings: full / partial / address-only / none</dt><dd>+20 / 12 / 5 / 0</dd>
      <dt>Outsourced DPO service available</dt><dd>+10</dd>
    </dl>
  </div>
  <div class="card">
    <h3>Developer &amp; agent readiness <span>15 pts</span></h3>
    <dl>
      <dt>API + MCP / API only / Read-only MCP / None</dt><dd>+15 / 12 / 8 / 0</dd>
    </dl>
  </div>
</div>
</section>
<section class="card" id="maturity">
  <h2>Law status &amp; missing data</h2>
  <dl class="kv">
    <dt>{pill("enacted_active", "Enacted")}</dt><dd>The law is in effect.</dd>
    <dt>{pill("partial_or_pending", "Partial / Pending")}</dt><dd>Some rules are pending or have limited scope.</dd>
    <dt>{pill("no_comprehensive_law", "No Omnibus Law")}</dt><dd>Draft bills add no rep points. Tax and sector rules can still apply.</dd>
  </dl>
  <p>Gray areas are unscored. The EU counts as one jurisdiction for 27 countries. Rank 1 has the most friction. Ties go in alphabetical order.</p>
</section>
<section id="monitor">
  <h2>Regulator portal monitor</h2>
  <p class="lead">A daily probe checks each portal. A blocked probe (HTTP 403, 405 or 429) can still mean the site works in a browser.</p>
  <div class="tags">{results}</div>
  <div class="date">{icon("calendar")} Last check {e(portal_doc.get("checked_at", "—"))}</div>
  {monitor}
</section>
<section class="card" id="exports">
  <h2>Open data &amp; governance</h2>
  <div class="exports">
    <a class="btn" href="/api/v1/jurisdictions.json">Jurisdictions · JSON</a>
    <a class="btn" href="/api/v1/providers.json">Providers · JSON</a>
    <a class="btn" href="/api/v1/portal-status.json">Portal status · JSON</a>
    <a class="btn" href="/api/v1/leaderboard.csv">Rankings · CSV</a>
    <a class="btn" href="https://doi.org/10.5281/zenodo.25785190" target="_blank" rel="noopener noreferrer">Zenodo DOI ↗</a>
    <a class="btn" href="https://huggingface.co/datasets/porterly/regbench" target="_blank" rel="noopener noreferrer">Hugging Face Dataset ↗</a>
  </div>
  <p>Archival citation: <a href="https://doi.org/10.5281/zenodo.25785190" target="_blank" rel="noopener noreferrer"><code>doi:10.5281/zenodo.25785190</code></a> (Zenodo v1.0.0) · Mirror: <a href="https://huggingface.co/datasets/porterly/regbench" target="_blank" rel="noopener noreferrer">Hugging Face Datasets</a>.</p>
  <p><a href="https://vitko.inc">Vitko, Inc.</a> maintains RegBench. Its product, Porterly, has zero live markets and uses the same criteria as every provider. Submit sourced corrections on <a href="{REPO}">GitHub</a> under the MIT license.</p>
</section>
"""
    jsonld = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": "RegBench Methodology & Regulator Portal Monitor",
        "url": f"{ORIGIN}/methodology/",
    }
    return shell(
        "Methodology & Regulator Portal Monitor",
        "Transparent 0-100 foreign SaaS compliance friction rubric, regulatory maturity flags, open JSON/CSV exports, and live regulator portal monitor.",
        "/methodology/",
        "methodology",
        body,
        jsonld,
    )


def build_reports_pages(jdoc: dict, pdoc: dict) -> dict[str, str]:
    """Auto-generated, data-driven benchmark reports derived strictly from jurisdictions.json & providers.json."""
    jurisdictions = jdoc["jurisdictions"]
    providers = pdoc["providers"]
    mors = pdoc["mor_tax_providers"]
    updated = jdoc["updated_at"]

    # Report 1: Local Privacy Representative Countries (2026)
    rep_all = [
        c for c in jurisdictions
        if c["regulatory_maturity"] != "no_comprehensive_law"
        and c["privacy_rep"]["local_rep_required"] != "none"
    ]
    rep_mandatory_no_ss = [
        c for c in rep_all
        if c["privacy_rep"]["local_rep_required"] == "mandatory"
        and c["privacy_rep"]["self_serve_rep_available"] == "none"
    ]
    rep_mandatory_covered = [
        c for c in rep_all
        if c["privacy_rep"]["local_rep_required"] == "mandatory"
        and c["privacy_rep"]["self_serve_rep_available"] != "none"
    ]
    rep_conditional = [
        c for c in rep_all
        if c["privacy_rep"]["local_rep_required"] in ("threshold", "draft_or_partial")
    ]

    def rep_rows(items: list[dict]) -> list[list[str]]:
        out = []
        for c in items:
            code = c["code"]
            pr = c["privacy_rep"]
            live_provs = [p["name"] for p in providers if provider_status_for_country(p, code) == "live"]
            out.append([
                f'<strong><a href="/countries/{code.lower()}/">{e(c["name"])}</a></strong> <code>{code}</code>',
                e(c["region"]),
                f'<b>{c["score"]["total"]}</b>/100',
                e(pr["statute"]),
                pill(c["regulatory_maturity"], MATURITY_LABEL[c["regulatory_maturity"]]),
                e(human(pr["self_serve_rep_available"])),
                e(", ".join(live_provs)) if live_provs else "None tracked",
            ])
        return out

    rep_headers = ["Jurisdiction", "Region", "Friction", "Statute", "Law status", "Self-serve", "Live providers"]
    rep_body = f"""
<a class="back" href="/reports/">{icon("back")} All reports</a>
<div class="intro">
  <div><h1>Countries requiring a local privacy representative (2026)</h1>
    <p>Every jurisdiction in RegBench’s {jdoc["jurisdiction_count"]}-jurisdiction dataset where foreign SaaS companies face a statutory local privacy representative or domestic agent requirement — and where zero self-serve providers currently operate.</p>
  </div>
  <div class="date">{icon("calendar")} Updated {e(updated)}</div>
</div>
<div class="insights">
  <p><strong>{len(rep_mandatory_no_ss)} mandatory · zero self-serve</strong>Jurisdictions with an active mandatory local-rep rule and no commodity self-serve vendor.</p>
  <p><strong>{len(rep_mandatory_covered)} mandatory · live vendors</strong>Markets with live representative options (mostly EU/UK/CH plus niche TH/TR/KR/RS).</p>
  <p><strong>{len(rep_conditional)} conditional or pending</strong>Threshold-triggered, domestic-agent, or partial/pending representative rules.</p>
</div>
<div class="jump"><a href="#no-self-serve">Zero self-serve ({len(rep_mandatory_no_ss)})</a><a href="#covered">With live vendors ({len(rep_mandatory_covered)})</a><a href="#conditional">Conditional &amp; pending ({len(rep_conditional)})</a></div>
<section id="no-self-serve">
  <h2>Mandatory local rep · zero self-serve coverage</h2>
  <p class="lead">Foreign SaaS companies selling into these markets without a local entity generally have to retain local counsel or evaluate whether statutory exemptions apply.</p>
  {responsive_table(rep_headers, rep_rows(rep_mandatory_no_ss))}
</section>
<section id="covered">
  <h2>Mandatory local rep · live representative vendors</h2>
  <p class="lead">Markets where at least one benchmarked representative vendor lists live coverage (pricing ranges from €150/yr in Europe to $4,190/yr in Thailand or quote-only).</p>
  {responsive_table(rep_headers, rep_rows(rep_mandatory_covered))}
</section>
<section id="conditional">
  <h2>Conditional, threshold, or pending local-rep rules</h2>
  <p class="lead">Representative duties apply above statutory user/revenue/risk thresholds, only when using local equipment, or under recently enacted laws still awaiting implementing rules.</p>
  {responsive_table(rep_headers, rep_rows(rep_conditional))}
</section>
"""
    rep_html = shell(
        "Countries Requiring a Local Privacy Representative (2026)",
        f"Data-driven 2026 list of all {len(rep_all)} jurisdictions requiring a local privacy representative or domestic agent for foreign SaaS companies, including {len(rep_mandatory_no_ss)} mandatory markets with zero self-serve providers.",
        "/reports/local-privacy-representative-countries/",
        "reports",
        rep_body,
        {
            "@context": "https://schema.org",
            "@type": "Dataset",
            "name": "RegBench 2026 Local Privacy Representative Mandates by Country",
            "url": f"{ORIGIN}/reports/local-privacy-representative-countries/",
            "license": "https://opensource.org/licenses/MIT",
        },
    )

    # Report 2: MoR-Ready Countries (2026)
    mor_ready = sorted(
        [c for c in jurisdictions if c["launch_verdict"] == "green_mor"],
        key=lambda c: (c["score"]["total"], c["name"]),
    )
    mor_rows = [
        [
            f'<strong><a href="/countries/{c["code"].lower()}/">{e(c["name"])}</a></strong> <code>{c["code"]}</code>',
            e(c["region"]),
            f'<b>{c["score"]["total"]}</b>/100',
            e(c["vat_billing"]["digital_vat_rate"]),
            pill(c["regulatory_maturity"], MATURITY_LABEL[c["regulatory_maturity"]]),
            e(human(c["privacy_rep"]["local_rep_required"])),
            e(human(c["cloud_transfers"]["us_eu_cloud_allowed"])),
        ]
        for c in mor_ready
    ]
    mor_body = f"""
<a class="back" href="/reports/">{icon("back")} All reports</a>
<div class="intro">
  <div><h1>{len(mor_ready)} MoR-Ready countries for foreign SaaS (2026)</h1>
    <p>Jurisdictions where a foreign software company can sell via a Merchant of Record (such as Paddle, FastSpring, Dodo Payments, or Stripe Managed Payments) with low operational friction and no mandatory unserved local privacy counsel bottleneck.</p>
  </div>
  <div class="date">{icon("calendar")} Updated {e(updated)}</div>
</div>
<div class="insights">
  <p><strong>{len(mor_ready)} green-light markets</strong>Out of {jdoc["jurisdiction_count"]} ranked jurisdictions ({jdoc["countries_represented"]} sovereign countries incl. EU-27).</p>
  <p><strong>Important MoR caveat</strong>Merchants of Record handle indirect tax (VAT/GST), never GDPR Art. 27, PDPL, or local privacy filings — check each row’s local-rep column.</p>
</div>
<section>
  <h2>Lowest-friction launch markets</h2>
  {responsive_table(["Jurisdiction", "Region", "Friction", "Digital VAT / GST", "Law status", "Local rep", "US/EU cloud"], mor_rows)}
</section>
"""
    mor_html = shell(
        f"{len(mor_ready)} MoR-Ready Countries for Foreign SaaS (2026)",
        f"All {len(mor_ready)} low-friction jurisdictions where a US or foreign SaaS startup can launch using a Merchant of Record without local privacy counsel bottlenecks.",
        "/reports/mor-ready-countries/",
        "reports",
        mor_body,
        {
            "@context": "https://schema.org",
            "@type": "Dataset",
            "name": "RegBench 2026 MoR-Ready Foreign SaaS Launch Markets",
            "url": f"{ORIGIN}/reports/mor-ready-countries/",
            "license": "https://opensource.org/licenses/MIT",
        },
    )

    # Report 3: European Commodity Floor vs. Non-EU Representative Cliff
    eu_self_serve = [
        p for p in providers
        if p["model"] == "self_serve" and provider_status_for_country(p, "EU") == "live"
    ]
    gap_codes = ["EG", "SA", "AE", "VN", "ID", "EC", "RW", "DZ", "ZM", "JM", "TR", "TH", "KR", "CN", "SG", "RS"]
    by_code = {c["code"]: c for c in jurisdictions}
    gap_rows = []
    for code in gap_codes:
        c = by_code.get(code)
        if not c:
            continue
        live = [p["name"] for p in providers if provider_status_for_country(p, code) == "live"]
        planned = [p["name"] for p in providers if provider_status_for_country(p, code) == "planned"]
        ref = [p["name"] for p in providers if provider_status_for_country(p, code) == "referral"]
        gap_rows.append([
            f'<strong><a href="/countries/{code.lower()}/">{e(c["name"])}</a></strong> <code>{code}</code>',
            f'<b>{c["score"]["total"]}</b>/100',
            e(human(c["privacy_rep"]["local_rep_required"])),
            e(", ".join(live)) if live else "None",
            e(", ".join(planned)) if planned else "—",
            e(", ".join(ref)) if ref else "—",
        ])
    eu_rows = [
        [
            provider_link(p),
            starting_price(p, "EU", "live"),
            starting_price(p, "GB", provider_status_for_country(p, "GB")) if provider_status_for_country(p, "GB") != "none" else "—",
            starting_price(p, "CH", provider_status_for_country(p, "CH")) if provider_status_for_country(p, "CH") != "none" else "—",
            "Yes" if p["dpo_available"] else "No",
        ]
        for p in eu_self_serve
    ]
    gap_body = f"""
<a class="back" href="/reports/">{icon("back")} All reports</a>
<div class="intro">
  <div><h1>European commodity floor vs. the non-EU representative cliff</h1>
    <p>Across {len(providers)} benchmarked privacy representative providers, European GDPR/UK/Swiss representation is a transparent €150–€420/yr commodity — while major non-EU markets jump to $1,500–$4,190/yr, quote-only boutiques, or zero live vendor coverage.</p>
  </div>
  <div class="date">{icon("calendar")} Updated {e(pdoc["updated_at"])}</div>
</div>
<div class="insights">
  <p><strong>{len(eu_self_serve)} self-serve EU vendors</strong>Published annual entry rates start at €150/yr (DataRep), €290/yr (EU Shield), and €420/yr (Prighter, Engage Compliance).</p>
  <p><strong>0 live vendors in EG, SA, AE, VN, ID, EC, RW</strong>Across all {len(providers)} tracked providers, major MENA, ASEAN, African, and Andean markets have zero live self-serve checkouts.</p>
  <p><strong>1 of {len(providers)} with MCP tooling</strong>Only Porterly (prelaunch waitlist) publishes an open read-only MCP server; zero providers offer a filing API today.</p>
</div>
<section>
  <h2>Self-serve European pricing floor (EU / UK / Switzerland)</h2>
  {responsive_table(["Provider", "EU GDPR", "UK GDPR", "Switzerland FADP", "DPO"], eu_rows)}
</section>
<section>
  <h2>Non-EU market coverage reality across {len(providers)} providers</h2>
  <p class="lead">Live, planned waitlist, and partner/advisory coverage across 16 major non-EU privacy regimes. See <a href="/providers/">full provider benchmark →</a></p>
  {responsive_table(["Market", "Friction", "Local rep rule", "Live providers", "Waitlist / Planned", "Partner / Advisory"], gap_rows)}
</section>
"""
    gap_html = shell(
        "European Privacy Rep Pricing Floor vs. Non-EU Coverage Gap (2026)",
        f"Quantitative 2026 analysis across {len(providers)} privacy representative providers comparing €150–€420/yr EU GDPR pricing against non-EU coverage gaps in Egypt, Saudi Arabia, Thailand, Vietnam, Indonesia, Korea, and Türkiye.",
        "/reports/provider-coverage-gap/",
        "reports",
        gap_body,
        {
            "@context": "https://schema.org",
            "@type": "WebPage",
            "name": "European Privacy Rep Pricing Floor vs. Non-EU Coverage Gap (2026)",
            "url": f"{ORIGIN}/reports/provider-coverage-gap/",
        },
    )

    # Reports Hub (/reports/)
    hub_body = f"""
<div class="intro">
  <div><h1>Benchmark reports</h1>
    <p>Data-driven snapshots generated directly from RegBench’s open-source {jdoc["jurisdiction_count"]}-jurisdiction and {len(providers)}-provider datasets.</p>
  </div>
  <div class="date">{icon("calendar")} Updated {e(updated)}</div>
</div>
<div class="grid2">
  <div class="card">
    <h3><a href="/reports/local-privacy-representative-countries/">Countries requiring a local privacy representative →</a></h3>
    <p>All {len(rep_all)} jurisdictions with local privacy rep or domestic agent mandates — highlighting the {len(rep_mandatory_no_ss)} mandatory markets with zero self-serve providers.</p>
  </div>
  <div class="card">
    <h3><a href="/reports/mor-ready-countries/">{len(mor_ready)} MoR-Ready countries for foreign SaaS →</a></h3>
    <p>Every green-light jurisdiction where a US/foreign SaaS team can sell via a Merchant of Record ({len(mors)} MoR/tax engines reviewed) without hitting local privacy counsel blockers.</p>
  </div>
  <div class="card">
    <h3><a href="/reports/provider-coverage-gap/">European pricing floor vs. non-EU coverage gap →</a></h3>
    <p>Side-by-side comparison of {len(eu_self_serve)} self-serve European providers (€150–€420/yr floor) against live, planned, and partner-only coverage across 16 major non-EU markets.</p>
  </div>
  <div class="card">
    <h3><a href="/methodology/#monitor">Live regulator portal reachability monitor →</a></h3>
    <p>Daily automated foreign HTTP &amp; WAF/geo-block checks against 12 national privacy regulator portals, plus open MIT JSON &amp; CSV exports.</p>
  </div>
</div>
"""
    hub_html = shell(
        "SaaS Compliance Benchmark Reports (2026)",
        "Data-driven 2026 global SaaS compliance reports: local privacy representative countries, MoR-ready launch markets, and EU vs. non-EU provider coverage gaps.",
        "/reports/",
        "reports",
        hub_body,
        {
            "@context": "https://schema.org",
            "@type": "CollectionPage",
            "name": "RegBench 2026 Benchmark Reports",
            "url": f"{ORIGIN}/reports/",
        },
    )

    return {
        "reports/index.html": hub_html,
        "reports/local-privacy-representative-countries/index.html": rep_html,
        "reports/mor-ready-countries/index.html": mor_html,
        "reports/provider-coverage-gap/index.html": gap_html,
    }


def build_404() -> str:
    body = """
<section class="missing">
  <div class="meta">HTTP 404</div>
  <h1>Page not found</h1>
  <p>This address doesn’t match a page in RegBench.</p>
  <div class="exports"><a class="btn primary" href="/">Country index →</a><a class="btn" href="/providers/">Providers</a></div>
</section>
"""
    html_str = shell("Page not found", "Page not found on RegBench.", "/404.html", "", body, [])
    return html_str.replace('<meta name="viewport"', '<meta name="robots" content="noindex, nofollow">\n<meta name="viewport"', 1)


def build() -> None:
    jdoc = json.loads((DATA / "jurisdictions.json").read_text(encoding="utf-8"))
    pdoc = json.loads((DATA / "providers.json").read_text(encoding="utf-8"))
    world_map = json.loads((DATA / "world_map.json").read_text(encoding="utf-8"))
    portal_path = DATA / "portal-status.json"
    portal_doc = json.loads(portal_path.read_text(encoding="utf-8")) if portal_path.exists() else {"checked_at": "pending", "probes": []}

    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    shutil.copytree(ASSETS, OUT / "assets")
    for fav in ("favicon.ico", "favicon.svg", "favicon-96x96.png", "apple-touch-icon.png"):
        if (ASSETS / fav).is_file():
            shutil.copy2(ASSETS / fav, OUT / fav)
    land = world_map["unbenchmarked"] + "".join(world_map["jurisdictions"].values())
    (OUT / "assets/world.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg"><path id="land" d="{land}"/></svg>', encoding="utf-8"
    )
    medians = {key: median(c["score"][key] for c in jdoc["jurisdictions"]) for key in PILLARS}

    (OUT / "index.html").write_text(build_home(jdoc, world_map, len(pdoc["providers"])), encoding="utf-8")
    (OUT / "providers").mkdir()
    (OUT / "providers" / "index.html").write_text(build_providers_page(pdoc), encoding="utf-8")
    (OUT / "methodology").mkdir()
    (OUT / "methodology" / "index.html").write_text(build_methodology_page(portal_doc, len(jdoc["jurisdictions"])), encoding="utf-8")
    (OUT / "404.html").write_text(build_404(), encoding="utf-8")

    urls = [f"{ORIGIN}/", f"{ORIGIN}/providers/", f"{ORIGIN}/reports/", f"{ORIGIN}/methodology/"]
    by_code = {c["code"]: c for c in jdoc["jurisdictions"]}
    for p in pdoc["providers"]:
        pslug = provider_slug(p)
        pdir = OUT / "providers" / pslug
        pdir.mkdir(parents=True, exist_ok=True)
        (pdir / "index.html").write_text(
            build_provider_profile(p, len(pdoc["providers"]), by_code, pdoc["updated_at"]),
            encoding="utf-8",
        )
        urls.append(f"{ORIGIN}/providers/{pslug}/")
    for m in pdoc["mor_tax_providers"]:
        mslug = provider_slug(m)
        mdir = OUT / "providers" / mslug
        mdir.mkdir(parents=True, exist_ok=True)
        (mdir / "index.html").write_text(build_mor_profile(m, pdoc["updated_at"]), encoding="utf-8")
        urls.append(f"{ORIGIN}/providers/{mslug}/")

    for rel, html_doc in build_reports_pages(jdoc, pdoc).items():
        p = OUT / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(html_doc, encoding="utf-8")
        if rel != "reports/index.html":
            urls.append(f"{ORIGIN}/{rel[:-len('index.html')]}")
    total_count = len(jdoc["jurisdictions"])
    for c in jdoc["jurisdictions"]:
        slug = c["code"].lower()
        cdir = OUT / "countries" / slug
        cdir.mkdir(parents=True)
        (cdir / "index.html").write_text(build_country_page(c, pdoc["providers"], world_map, medians, total_count), encoding="utf-8")
        urls.append(f"{ORIGIN}/countries/{slug}/")

    # Machine-readable public JSON & CSV API exports
    api = OUT / "api" / "v1"
    api.mkdir(parents=True)
    (api / "jurisdictions.json").write_text(json.dumps(jdoc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (api / "providers.json").write_text(json.dumps(pdoc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (api / "portal-status.json").write_text(json.dumps(portal_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["rank", "code", "name", "region", "total_score", "direct_b2c_score", "tier", "tax_score", "rep_score", "portals_score", "cloud_score", "launch_verdict", "regulatory_maturity", "mandatory_gates", "legal_reviewed_at", "verification_tier", "digital_vat_rate", "mor_handles_cleanly", "local_rep_required", "self_serve_rep_available", "us_eu_cloud_allowed", "breach_notice_window"])
    for c in jdoc["jurisdictions"]:
        s = c["score"]
        rm = c.get("review_metadata") or {}
        w.writerow([
            c["rank"], c["code"], c["name"], c["region"], s["total"], s.get("direct_b2c_total", s["total"]), s["tier"],
            s["tax"], s["rep"], s["portals"], s["cloud"],
            c["launch_verdict"], c["regulatory_maturity"],
            "; ".join(c.get("mandatory_gates") or []),
            rm.get("legal_reviewed_at", ""),
            rm.get("verification_tier", ""),
            c["vat_billing"]["digital_vat_rate"], c["vat_billing"]["mor_handles_cleanly"],
            c["privacy_rep"]["local_rep_required"], c["privacy_rep"]["self_serve_rep_available"],
            c["cloud_transfers"]["us_eu_cloud_allowed"], c["cloud_transfers"]["breach_notice_window"],
        ])
    (api / "leaderboard.csv").write_text(buf.getvalue(), encoding="utf-8")

    # Discovery manifests: AI Catalog (specVersion 1.0) & SEP-2127 MCP Server Card
    wk = OUT / ".well-known"
    wk_mcp = wk / "mcp"
    wk_mcp.mkdir(parents=True, exist_ok=True)
    server_card = {
        "$schema": "https://static.modelcontextprotocol.io/schemas/v1/server-card.schema.json",
        "name": "dev.regbench/regbench",
        "title": "RegBench",
        "description": (
            f"Open-source 2026 Foreign SaaS Launch Friction Index across {jdoc['jurisdiction_count']} jurisdictions "
            f"({jdoc['countries_represented']} countries incl. EU-27), {len(pdoc['providers'])} scored privacy "
            f"representative providers, and {len(pdoc['mor_tax_providers'])} Merchant of Record / tax engines. "
            "No account needed."
        ),
        "version": "1.0.0",
        "websiteUrl": ORIGIN,
        "repository": {"url": REPO, "source": "github"},
        "remotes": [
            {
                "type": "streamable-http",
                "url": f"{ORIGIN}/mcp",
                "supportedProtocolVersions": [
                    "2026-07-28",
                    "2025-11-25",
                    "2025-06-18",
                    "2025-03-26",
                    "2024-11-05",
                ],
            }
        ],
    }
    ai_catalog = {
        "specVersion": "1.0",
        "host": {
            "identifier": ORIGIN,
            "displayName": "RegBench",
            "documentationUrl": f"{ORIGIN}/methodology/",
        },
        "entries": [
            {
                "identifier": "urn:air:regbench.dev:mcp:regbench",
                "displayName": "RegBench",
                "description": (
                    f"Queries the open-source RegBench 2026 Foreign SaaS Launch Friction Index across "
                    f"{jdoc['jurisdiction_count']} jurisdictions ({jdoc['countries_represented']} countries), "
                    f"{len(pdoc['providers'])} privacy representative providers, and {len(pdoc['mor_tax_providers'])} "
                    "Merchant of Record / tax engines. No account needed."
                ),
                "type": "application/mcp-server-card+json",
                "url": f"{ORIGIN}/.well-known/mcp/server-card.json",
            }
        ],
    }
    (wk_mcp / "server-card.json").write_text(json.dumps(server_card, indent=2) + "\n", encoding="utf-8")
    (wk / "ai-catalog.json").write_text(json.dumps(ai_catalog, indent=2) + "\n", encoding="utf-8")

    # Sitemap, robots.txt, llms.txt, IndexNow key, _headers
    sitemap = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(
        f"  <url><loc>{u}</loc></url>\n" for u in urls
    ) + "</urlset>\n"
    (OUT / "sitemap.xml").write_text(sitemap, encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {ORIGIN}/sitemap.xml\n", encoding="utf-8")
    (OUT / f"{INDEXNOW_KEY}.txt").write_text(INDEXNOW_KEY + "\n", encoding="utf-8")
    (OUT / "_headers").write_text(
        "/*\n"
        "  X-Content-Type-Options: nosniff\n"
        "  X-Frame-Options: DENY\n"
        "  Referrer-Policy: strict-origin-when-cross-origin\n"
        "  Strict-Transport-Security: max-age=31536000; includeSubDomains\n"
        "  Permissions-Policy: camera=(), microphone=(), geolocation=()\n"
        "  Content-Security-Policy: default-src 'none'; img-src 'self' data:; font-src 'self'; style-src 'self'; script-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'\n"
        "/.well-known/ai-catalog.json\n"
        "  Content-Type: application/ai-catalog+json; charset=utf-8\n"
        "  Access-Control-Allow-Origin: *\n"
        "/.well-known/mcp/server-card.json\n"
        "  Content-Type: application/mcp-server-card+json; charset=utf-8\n"
        "  Access-Control-Allow-Origin: *\n",
        encoding="utf-8",
    )
    (OUT / "llms.txt").write_text(
        f"# RegBench — Global SaaS Launch & Privacy Compliance Benchmark\n\n"
        f"Open-source 0-100 friction benchmark across {jdoc['jurisdiction_count']} jurisdictions ({jdoc['countries_represented']} countries incl. EU-27) and {len(pdoc['providers'])} privacy representative providers.\n"
        f"Maintained by Vitko, Inc. (makers of Porterly, https://porterly.ai). Operational reference, not legal advice.\n\n"
        f"## Core pages\n"
        f"- Country Friction Leaderboard & World Map: {ORIGIN}/\n"
        f"- Global Privacy Representative & MoR Provider Benchmark: {ORIGIN}/providers/\n"
        f"- Benchmark Reports Hub: {ORIGIN}/reports/\n"
        f"- Report: Countries Requiring a Local Privacy Representative (2026): {ORIGIN}/reports/local-privacy-representative-countries/\n"
        f"- Report: MoR-Ready Countries for Foreign SaaS (2026): {ORIGIN}/reports/mor-ready-countries/\n"
        f"- Report: European Pricing Floor vs. Non-EU Provider Coverage Gap: {ORIGIN}/reports/provider-coverage-gap/\n"
        f"- Scoring Methodology & Live Regulator Portal Monitor: {ORIGIN}/methodology/\n\n"
        f"## Remote MCP & AI Discovery\n"
        f"- Remote Streamable-HTTP MCP endpoint (no auth required): {ORIGIN}/mcp\n"
        f"- AI Catalog: {ORIGIN}/.well-known/ai-catalog.json\n"
        f"- MCP Server Card: {ORIGIN}/.well-known/mcp/server-card.json\n\n"
        f"## Machine-readable exports\n"
        f"- Jurisdictions JSON ({jdoc['jurisdiction_count']} jurisdictions): {ORIGIN}/api/v1/jurisdictions.json\n"
        f"- Providers JSON ({len(pdoc['providers'])} privacy rep + {len(pdoc['mor_tax_providers'])} MoR providers): {ORIGIN}/api/v1/providers.json\n"
        f"- Portal status JSON: {ORIGIN}/api/v1/portal-status.json\n"
        f"- Leaderboard CSV: {ORIGIN}/api/v1/leaderboard.csv\n"
        f"- Zenodo archival DOI (v1.0.0): https://doi.org/10.5281/zenodo.25785190\n"
        f"- Hugging Face Dataset mirror: https://huggingface.co/datasets/porterly/regbench\n"
        f"- Source repository (MIT): https://github.com/porterly-ai/regbench\n",
        encoding="utf-8",
    )
    print(f"Built regbench.dev into {OUT}: {len(urls)} canonical HTML pages + JSON/CSV API exports.")


if __name__ == "__main__":
    build()
