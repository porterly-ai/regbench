#!/usr/bin/env python3
"""Static site generator for regbench.dev (Foreign SaaS Launch & Privacy Compliance Benchmark)."""

from __future__ import annotations
import csv
import html
import io
import json
import shutil
from pathlib import Path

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
}

EU_CODES = {
    "AT","BE","BG","HR","CY","CZ","DK","EE","FI","FR","DE","GR","HU","IE",
    "IT","LV","LT","LU","MT","NL","PL","PT","RO","SK","SI","ES","SE",
}

CSS = r"""
:root{
  --ink:#0f172a;--muted:#475569;--dim:#64748b;--paper:#f8fafc;--card:#ffffff;
  --line:#e2e8f0;--line-strong:#cbd5e1;--accent:#0f172a;--link:#1d4ed8;
  --low:#059669;--low-bg:#ecfdf5;--mod:#b45309;--mod-bg:#fffbeb;
  --high:#c2410c;--high-bg:#fff7ed;--sev:#b91c1c;--sev-bg:#fef2f2;
  --mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
  --sans:-apple-system,BlinkMacSystemFont,'Inter','Segoe UI',Roboto,sans-serif;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--paper);color:var(--ink);font:400 15.5px/1.55 var(--sans);-webkit-font-smoothing:antialiased}
a{color:var(--link);text-decoration:none}
a:hover{text-decoration:underline;text-underline-offset:3px}
.wrap{width:min(1220px,92%);margin:0 auto}
header{background:var(--card);border-bottom:1px solid var(--line);position:sticky;top:0;z-index:20}
.navRow{display:flex;align-items:center;justify-content:space-between;gap:12px 16px;min-height:64px;padding:10px 0;flex-wrap:wrap}
.brand{display:inline-flex;align-items:center;gap:9px;color:var(--ink);font-weight:800;font-size:1.12rem;letter-spacing:-.03em;text-decoration:none}
.brand:hover{text-decoration:none}
.brandMark{width:26px;height:26px;border-radius:6px;background:var(--ink);color:#fff;display:grid;place-items:center;font:700 13px/1 var(--mono)}
.brandSub{font:500 .75rem/1 var(--mono);color:var(--dim);background:#f1f5f9;padding:3px 7px;border-radius:4px;border:1px solid var(--line)}
nav{display:flex;align-items:center;gap:20px;flex-wrap:wrap}
nav a{color:var(--muted);font-weight:600;font-size:.92rem}
nav a[aria-current=page],nav a:hover{color:var(--ink)}
main{padding:34px 0 64px}
.eyebrow{font:600 .75rem/1.4 var(--mono);text-transform:uppercase;letter-spacing:.08em;color:var(--dim);margin-bottom:8px}
h1{font-size:clamp(1.85rem,3.6vw,2.75rem);line-height:1.1;letter-spacing:-.04em;margin:0 0 12px}
h2{font-size:clamp(1.3rem,2.2vw,1.65rem);line-height:1.2;letter-spacing:-.03em;margin:0 0 10px}
h3{font-size:1.05rem;line-height:1.3;letter-spacing:-.02em;margin:0 0 8px}
.lead{font-size:1.05rem;color:var(--muted);max-width:68ch;margin:0 0 24px}

.kpiGrid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px;margin:0 0 28px}
.kpi{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px 18px}
.kpi strong{display:block;font:700 1.65rem/1.1 var(--mono);font-variant-numeric:tabular-nums;color:var(--ink)}
.kpi span{display:block;font-size:.84rem;color:var(--dim);margin-top:4px}

.mapCard{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:18px 20px;margin:0 0 28px}
.mapTop{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;margin-bottom:12px}
.legend{display:flex;align-items:center;gap:14px;flex-wrap:wrap;font:500 .78rem/1 var(--mono);color:var(--muted)}
.leg{display:inline-flex;align-items:center;gap:6px}
.sw{width:11px;height:11px;border-radius:3px;display:inline-block}
.mapBox{position:relative;background:#f1f5f9;border:1px solid var(--line);border-radius:8px;overflow:hidden}
.mapSvg{display:block;width:100%;height:auto}
.mapOcean{fill:#f1f5f9;stroke:#cbd5e1;stroke-width:.8}
.mapGrat{fill:none;stroke:#cbd5e1;stroke-width:.55;stroke-dasharray:2 3;opacity:.75}
.mapUnbench{fill:#e2e8f0;stroke:#f8fafc;stroke-width:.5}
.mapCountry{stroke:#ffffff;stroke-width:.65;cursor:pointer;transition:opacity .15s,filter .15s}
.mapCountry:hover{filter:brightness(.88)}
.mapCountry.dim{opacity:.18}
.mapCountry[data-tier=Low]{fill:#10b981}
.mapCountry[data-tier=Moderate]{fill:#f59e0b}
.mapCountry[data-tier=High]{fill:#f97316}
.mapCountry[data-tier=Severe]{fill:#dc2626}
.mapPin{stroke:#fff;stroke-width:1.3;cursor:pointer}
.mapPin[data-tier=Low]{fill:#059669}
.mapPin[data-tier=Moderate]{fill:#d97706}
.mapPin[data-tier=High]{fill:#ea580c}
.mapPin[data-tier=Severe]{fill:#b91c1c}
.mapTip{position:absolute;pointer-events:none;background:#0f172a;color:#f8fafc;padding:8px 11px;border-radius:6px;font-size:.8rem;line-height:1.35;box-shadow:0 8px 24px #0f172a30;display:none;max-width:240px;z-index:5}
.mapTip strong{display:block;font-size:.86rem}
.mapTip small{color:#cbd5e1;font-family:var(--mono)}

.controls{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin:0 0 14px}
.controls input,.controls select{font:500 .88rem/1.3 var(--sans);padding:8px 12px;border:1px solid var(--line-strong);border-radius:6px;background:var(--card);color:var(--ink)}
.controls input{min-width:220px;flex:1 1 220px;max-width:340px}
.compareBar{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;background:#0f172a;color:#fff;padding:12px 16px;border-radius:8px;margin:0 0 14px;font-size:.88rem}
.compareBar button{background:#fff;color:#0f172a;border:0;border-radius:5px;padding:6px 12px;font-weight:700;cursor:pointer;font-size:.84rem}
.compareBar button.ghost{background:transparent;color:#cbd5e1;border:1px solid #475569}
.compareDrawer{background:var(--card);border:1px solid var(--line-strong);border-radius:10px;padding:18px;margin:0 0 22px;overflow-x:auto}
.compareGrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px}
.cmpCard{border:1px solid var(--line);border-radius:8px;padding:14px;background:var(--paper)}
.cmpRow{display:flex;justify-content:space-between;gap:8px;padding:6px 0;border-top:1px solid var(--line);font-size:.84rem}
.cmpRow span{color:var(--dim)}

.tableWrap{overflow-x:auto;background:var(--card);border:1px solid var(--line);border-radius:10px;margin:0 0 36px}
table{width:100%;border-collapse:collapse;font-size:.88rem;min-width:880px}
th,td{text-align:left;padding:11px 13px;border-bottom:1px solid var(--line);vertical-align:middle}
th{background:#f1f5f9;font:600 .74rem/1.3 var(--mono);text-transform:uppercase;letter-spacing:.04em;color:var(--muted);white-space:nowrap}
th.sortable{cursor:pointer;user-select:none}
th.sortable:hover{color:var(--ink)}
tbody tr:hover{background:#f8fafc}
tbody tr:last-child td{border-bottom:0}
.num{font-family:var(--mono);font-variant-numeric:tabular-nums;text-align:right;white-space:nowrap}
.scoreCell{min-width:130px}
.scoreFlex{display:flex;align-items:center;gap:8px}
.scoreVal{font:700 .92rem/1 var(--mono);min-width:26px;text-align:right}
.bar{flex:1;height:7px;background:#e2e8f0;border-radius:99px;overflow:hidden;min-width:64px}
.bar i{display:block;height:100%;border-radius:99px}
.bar i.Low{background:var(--low)}.bar i.Moderate{background:#f59e0b}.bar i.High{background:#f97316}.bar i.Severe{background:#dc2626}

.pill{display:inline-block;font:600 .72rem/1.3 var(--mono);padding:3px 7px;border-radius:4px;white-space:nowrap}
.pill.green_mor,.pill.live,.pill.reachable{background:var(--low-bg);color:var(--low);border:1px solid #a7f3d0}
.pill.yellow_caution,.pill.partial_or_pending,.pill.niche_expensive,.pill.sales_quote,.pill.waf_or_geo_blocked{background:var(--mod-bg);color:var(--mod);border:1px solid #fde68a}
.pill.red_local_counsel,.pill.Severe,.pill.unreachable{background:var(--sev-bg);color:var(--sev);border:1px solid #fecaca}
.pill.no_comprehensive_law,.pill.none,.pill.prelaunch_waitlist,.pill.degraded{background:#f1f5f9;color:var(--muted);border:1px solid var(--line-strong)}
.pill.enacted_active{background:#eff6ff;color:#1e40af;border:1px solid #bfdbfe}
.pill.High{background:var(--high-bg);color:var(--high);border:1px solid #fed7aa}

.grid2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px;margin:0 0 28px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:20px 22px}
.card p{margin:8px 0 0;color:var(--muted);font-size:.93rem}
.kv{display:grid;grid-template-columns:150px 1fr;gap:8px 14px;margin-top:14px;padding-top:12px;border-top:1px solid var(--line);font-size:.88rem}
.kv dt{color:var(--dim);font-weight:500}.kv dd{margin:0;color:var(--ink);font-weight:600}
.crumbs{font:500 .82rem/1.4 var(--mono);color:var(--dim);margin:0 0 18px;display:flex;gap:8px;flex-wrap:wrap}
.crumbs a{color:var(--dim)}
.heat td.cell-live{background:#ecfdf5;color:#047857;font-weight:700;text-align:center}
.heat td.cell-plan{background:#fffbeb;color:#b45309;font-weight:600;text-align:center}
.heat td.cell-ref{background:#eff6ff;color:#1d4ed8;font-weight:600;text-align:center}
.heat td.cell-none{color:#cbd5e1;text-align:center}
.heat th.cc{text-align:center;padding:9px 7px}
.heat td{padding:9px 7px}

footer{border-top:1px solid var(--line);background:var(--card);padding:26px 0 34px;font-size:.85rem;color:var(--dim)}
.footRow{display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap}
.footLinks{display:flex;gap:16px;flex-wrap:wrap}
.footLinks a{color:var(--muted);font-weight:600}
.footNote{margin-top:12px;padding-top:12px;border-top:1px solid var(--line);font-size:.8rem;color:var(--dim)}
@media(max-width:900px){.kpiGrid{grid-template-columns:repeat(2,minmax(0,1fr))}.grid2{grid-template-columns:1fr}}
@media(max-width:560px){.kpiGrid{grid-template-columns:1fr}.kv{grid-template-columns:1fr;gap:2px}}
"""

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
    "winding_down": "Winding down (closes Mar 2027)",
}


def human(val: object) -> str:
    s = str(val or "")
    return ENUM_LABEL.get(s, s.replace("_", " "))


def e(val: object) -> str:
    return html.escape(str(val or ""), quote=True)


def shell(title: str, desc: str, canonical_path: str, current: str, body: str, jsonld: object, extra_js: str = "") -> str:
    canonical = f"{ORIGIN}{canonical_path}"
    nav_items = [
        ("/", "Country Index", "home"),
        ("/providers/", "Provider Benchmark", "providers"),
        ("/methodology/", "Methodology & Portals", "methodology"),
        ("/api/v1/jurisdictions.json", "JSON API", "api"),
    ]
    nav_html = "".join(
        f'<a href="{href}"{" aria-current=\"page\"" if key == current else ""}>{label}</a>'
        for href, label, key in nav_items
    ) + '<a href="https://github.com/porterly-ai/regbench" target="_blank" rel="noopener noreferrer">GitHub</a>'

    script_tag = f"<script>{extra_js}</script>" if extra_js else ""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{e(canonical)}">
<meta property="og:site_name" content="RegBench">
<meta property="og:type" content="website">
<meta property="og:title" content="{e(title)} | RegBench">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{e(canonical)}">
<meta name="twitter:card" content="summary">
<meta name="twitter:title" content="{e(title)} | RegBench">
<meta name="twitter:description" content="{e(desc)}">
<title>{e(title)} | RegBench</title>
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='7' fill='%230f172a'/%3E%3Ctext x='16' y='21' text-anchor='middle' fill='%23ffffff' font-family='monospace' font-weight='700' font-size='15'%3ERB%3C/text%3E%3C/svg%3E">
<script type="application/ld+json">{json.dumps(jsonld, separators=(",", ":"))}</script>
<style>{CSS}</style>
</head>
<body>
<header>
<div class="wrap navRow">
  <a class="brand" href="/"><span class="brandMark">RB</span>RegBench <span class="brandSub">2026</span></a>
  <nav aria-label="Main">{nav_html}</nav>
</div>
</header>
<main class="wrap">{body}</main>
<footer>
<div class="wrap">
  <div class="footRow">
    <div class="footLinks">
      <a href="/">Country Index</a>
      <a href="/providers/">Provider Benchmark</a>
      <a href="/methodology/">Methodology</a>
      <a href="/api/v1/jurisdictions.json">JSON</a>
      <a href="/api/v1/leaderboard.csv">CSV</a>
      <a href="https://github.com/porterly-ai/regbench" target="_blank" rel="noopener noreferrer">GitHub (MIT)</a>
    </div>
    <div>Open-source benchmark maintained by <a href="https://vitko.inc" target="_blank" rel="noopener noreferrer">Vitko, Inc.</a> (makers of <a href="https://porterly.ai" target="_blank" rel="noopener noreferrer">Porterly</a>)</div>
  </div>
  <div class="footNote">Operational benchmark reference as of December 27, 2026; not legal or tax advice. Verify official statutory texts and regulator instructions with qualified local counsel. Zero tracking cookies or third-party analytics.</div>
</div>
</footer>
{script_tag}
</body>
</html>
"""


def build_map_svg(world_map: dict, jurisdictions: list[dict]) -> str:
    by_code = {c["code"]: c for c in jurisdictions}
    shapes = []
    for code, d in world_map["jurisdictions"].items():
        c = by_code.get(code)
        if not c:
            continue
        s = c["score"]
        label = f"{c['name']} ({code}): Friction {s['total']}/100 ({s['tier']}) — {VERDICT_LABEL[c['launch_verdict']]}"
        shapes.append(
            f'<path class="mapCountry" data-code="{code}" data-name="{e(c["name"])}" '
            f'data-score="{s["total"]}" data-tier="{s["tier"]}" data-verdict="{VERDICT_LABEL[c["launch_verdict"]]}" '
            f'data-maturity="{MATURITY_LABEL[c["regulatory_maturity"]]}" data-href="/countries/{code.lower()}/" '
            f'd="{d}"><title>{e(label)}</title></path>'
        )
    pins = []
    for code, (px, py) in world_map["pins"].items():
        c = by_code.get(code)
        if not c:
            continue
        s = c["score"]
        label = f"{c['name']} ({code}): Friction {s['total']}/100 ({s['tier']}) — {VERDICT_LABEL[c['launch_verdict']]}"
        pins.append(
            f'<circle class="mapPin" cx="{px}" cy="{py}" r="4.2" data-code="{code}" data-name="{e(c["name"])}" '
            f'data-score="{s["total"]}" data-tier="{s["tier"]}" data-verdict="{VERDICT_LABEL[c["launch_verdict"]]}" '
            f'data-maturity="{MATURITY_LABEL[c["regulatory_maturity"]]}" data-href="/countries/{code.lower()}/">'
            f'<title>{e(label)}</title></circle>'
        )
    return (
        f'<svg class="mapSvg" viewBox="{world_map["viewBox"]}" role="img" aria-label="World map of 60 benchmarked SaaS jurisdictions (86 countries including EU-27)">'
        f'<path class="mapOcean" d="{world_map["outline"]}"/>'
        f'<path class="mapGrat" d="{world_map["graticule"]}"/>'
        f'<path class="mapUnbench" d="{world_map["unbenchmarked"]}"><title>Not yet benchmarked — open a PR on GitHub</title></path>'
        + "".join(shapes)
        + "".join(pins)
        + "</svg>"
    )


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


def build_home(jdoc: dict, pdoc: dict, world_map: dict) -> str:
    jurisdictions = jdoc["jurisdictions"]
    mor_ready = sum(1 for c in jurisdictions if c["launch_verdict"] == "green_mor")
    red_count = sum(1 for c in jurisdictions if c["launch_verdict"] == "red_local_counsel")

    rows = []
    for c in jurisdictions:
        s = c["score"]
        code = c["code"]
        mat = c["regulatory_maturity"]
        ver = c["launch_verdict"]
        rows.append(
            f'<tr data-code="{code}" data-name="{e(c["name"].lower())}" data-region="{e(c["region"])}" '
            f'data-verdict="{ver}" data-maturity="{mat}" data-rank="{c["rank"]}" '
            f'data-total="{s["total"]}" data-tax="{s["tax"]}" data-rep="{s["rep"]}" data-portals="{s["portals"]}" data-cloud="{s["cloud"]}">'
            f'<td><input type="checkbox" class="cmpCheck" value="{code}" aria-label="Compare {e(c["name"])}"></td>'
            f'<td class="num">{c["rank"]}</td>'
            f'<td><strong><a href="/countries/{code.lower()}/">{e(c["name"])}</a></strong> <span style="color:var(--dim);font-family:var(--mono);font-size:.78rem">{code}</span></td>'
            f'<td>{e(c["region"])}</td>'
            f'<td class="scoreCell"><div class="scoreFlex"><span class="scoreVal">{s["total"]}</span><span class="bar"><i class="{s["tier"]}" style="width:{s["total"]}%"></i></span></div></td>'
            f'<td class="num">{s["tax"]}<span style="color:var(--dim)">/20</span></td>'
            f'<td class="num">{s["rep"]}<span style="color:var(--dim)">/25</span></td>'
            f'<td class="num">{s["portals"]}<span style="color:var(--dim)">/30</span></td>'
            f'<td class="num">{s["cloud"]}<span style="color:var(--dim)">/25</span></td>'
            f'<td><span class="pill {ver}">{VERDICT_LABEL[ver]}</span></td>'
            f'<td><span class="pill {mat}">{MATURITY_LABEL[mat]}</span></td>'
            f"</tr>"
        )

    compact_compare = {
        c["code"]: {
            "name": c["name"],
            "score": c["score"],
            "verdict": VERDICT_LABEL[c["launch_verdict"]],
            "maturity": MATURITY_LABEL[c["regulatory_maturity"]],
            "vat": c["vat_billing"]["digital_vat_rate"],
            "mor": "Yes" if c["vat_billing"]["mor_handles_cleanly"] else "No / Partial",
            "rep": human(c["privacy_rep"]["local_rep_required"]),
            "self_serve": human(c["privacy_rep"]["self_serve_rep_available"]),
            "cloud": human(c["cloud_transfers"]["us_eu_cloud_allowed"]),
            "breach": c["cloud_transfers"]["breach_notice_window"],
            "href": f"/countries/{c['code'].lower()}/",
        }
        for c in jurisdictions
    }

    body = f"""
<div class="eyebrow">Open-Source Global SaaS Compliance Benchmark · Updated {jdoc["updated_at"]}</div>
<h1>Foreign SaaS Launch &amp; Privacy Friction Index</h1>
<p class="lead">Objective, source-cited 0–100 friction benchmark across <strong>{jdoc["jurisdiction_count"]} jurisdictions ({jdoc["countries_represented"]} countries incl. EU-27)</strong> and <strong>{len(pdoc["providers"])} privacy representative providers</strong>. Measures what actually blocks a foreign SaaS or dev tool with no local entity: digital VAT, local privacy reps, government portal walls, and cross-border cloud rules.</p>

<div class="kpiGrid">
  <div class="kpi"><strong>{jdoc["countries_represented"]}</strong><span>Countries covered ({jdoc["jurisdiction_count"]} ranked rows)</span></div>
  <div class="kpi"><strong>{mor_ready}</strong><span>MoR-Ready green-light markets</span></div>
  <div class="kpi"><strong>{red_count}</strong><span>Local-counsel-required markets</span></div>
  <div class="kpi"><strong>{len(pdoc["providers"])}</strong><span>Privacy rep providers benchmarked</span></div>
</div>

<section class="mapCard" aria-label="Global compliance friction map">
  <div class="mapTop">
    <h2>Global friction map</h2>
    <div class="legend">
      <span class="leg"><span class="sw" style="background:#dc2626"></span>Severe (60–100)</span>
      <span class="leg"><span class="sw" style="background:#f97316"></span>High (38–59)</span>
      <span class="leg"><span class="sw" style="background:#f59e0b"></span>Moderate (18–37)</span>
      <span class="leg"><span class="sw" style="background:#10b981"></span>Low (0–17)</span>
      <span class="leg"><span class="sw" style="background:#e2e8f0;border:1px solid #cbd5e1"></span>Not benchmarked yet</span>
    </div>
  </div>
  <div class="mapBox" id="mapBox">
    {build_map_svg(world_map, jurisdictions)}
    <div class="mapTip" id="mapTip"></div>
  </div>
</section>

<section aria-label="Country friction leaderboard">
  <div class="mapTop">
    <h2>Jurisdiction friction leaderboard</h2>
    <span style="font-size:.86rem;color:var(--dim)">Click any country for its full 4-pillar dossier &amp; provider coverage, or select 2–4 checkboxes to compare.</span>
  </div>
  <div class="controls">
    <input id="q" type="search" placeholder="Filter by country or code (e.g. Egypt, VN, Brazil)..." aria-label="Filter jurisdictions">
    <select id="fRegion" aria-label="Filter by region">
      <option value="">All regions</option>
      <option value="MENA">MENA</option>
      <option value="Africa">Africa</option>
      <option value="APAC">APAC</option>
      <option value="Europe">Europe</option>
      <option value="Eurasia">Eurasia</option>
      <option value="Americas">Americas</option>
    </select>
    <select id="fVerdict" aria-label="Filter by launch verdict">
      <option value="">All verdicts</option>
      <option value="green_mor">MoR-Ready</option>
      <option value="yellow_caution">Caution</option>
      <option value="red_local_counsel">Local Counsel</option>
    </select>
    <select id="fMaturity" aria-label="Filter by regulatory maturity">
      <option value="">All maturity levels</option>
      <option value="enacted_active">Enacted</option>
      <option value="partial_or_pending">Partial / Pending</option>
      <option value="no_comprehensive_law">No Omnibus Law</option>
    </select>
  </div>
  <div class="compareBar" id="compareBar" hidden>
    <span id="compareCount">0 countries selected</span>
    <div style="display:flex;gap:8px">
      <button type="button" id="compareBtn">Compare side by side</button>
      <button type="button" class="ghost" id="clearCmp">Clear</button>
    </div>
  </div>
  <div class="compareDrawer" id="compareDrawer" hidden></div>
  <div class="tableWrap">
    <table id="lb">
      <thead>
        <tr>
          <th style="width:32px"></th>
          <th class="sortable num" data-sort="rank">#</th>
          <th>Jurisdiction</th>
          <th>Region</th>
          <th class="sortable" data-sort="total">Friction (0–100)</th>
          <th class="sortable num" data-sort="tax">Tax</th>
          <th class="sortable num" data-sort="rep">Rep</th>
          <th class="sortable num" data-sort="portals">Portals</th>
          <th class="sortable num" data-sort="cloud">Cloud</th>
          <th>Launch verdict</th>
          <th>Law maturity</th>
        </tr>
      </thead>
      <tbody>{"".join(rows)}</tbody>
    </table>
  </div>
</section>
"""

    js = f"""
const CMP = {json.dumps(compact_compare, separators=(",", ":"))};
const tip = document.getElementById('mapTip'), box = document.getElementById('mapBox');
for (const el of document.querySelectorAll('.mapCountry, .mapPin')) {{
  el.addEventListener('mousemove', ev => {{
    const r = box.getBoundingClientRect();
    tip.innerHTML = '<strong>' + el.dataset.name + ' (' + el.dataset.code + ')</strong>' +
      'Friction: ' + el.dataset.score + '/100 (' + el.dataset.tier + ')<br><small>' +
      el.dataset.verdict + ' · ' + el.dataset.maturity + '</small>';
    tip.style.display = 'block';
    const x = Math.min(r.width - 250, Math.max(8, ev.clientX - r.left + 14));
    const y = Math.max(8, ev.clientY - r.top - 52);
    tip.style.left = x + 'px'; tip.style.top = y + 'px';
  }});
  el.addEventListener('mouseleave', () => {{ tip.style.display = 'none'; }});
  el.addEventListener('click', () => {{ location.href = el.dataset.href; }});
}}
const q = document.getElementById('q'), fr = document.getElementById('fRegion'), fv = document.getElementById('fVerdict'), fm = document.getElementById('fMaturity');
const tbody = document.querySelector('#lb tbody');
const allRows = [...tbody.querySelectorAll('tr')];
function filterRows() {{
  const term = q.value.trim().toLowerCase(), reg = fr.value, ver = fv.value, mat = fm.value;
  const visibleCodes = new Set();
  for (const tr of allRows) {{
    const ok = (!term || tr.dataset.name.includes(term) || tr.dataset.code.toLowerCase().includes(term))
      && (!reg || tr.dataset.region === reg)
      && (!ver || tr.dataset.verdict === ver)
      && (!mat || tr.dataset.maturity === mat);
    tr.hidden = !ok;
    if (ok) visibleCodes.add(tr.dataset.code);
  }}
  for (const el of document.querySelectorAll('.mapCountry, .mapPin')) {{
    el.classList.toggle('dim', !visibleCodes.has(el.dataset.code));
  }}
}}
for (const inp of [q, fr, fv, fm]) inp.addEventListener('input', filterRows);

let sortKey = 'total', sortDir = -1;
for (const th of document.querySelectorAll('th.sortable')) {{
  th.addEventListener('click', () => {{
    const k = th.dataset.sort;
    sortDir = (sortKey === k) ? -sortDir : (k === 'rank' ? 1 : -1);
    sortKey = k;
    allRows.sort((a, b) => (Number(a.dataset[k]) - Number(b.dataset[k])) * sortDir);
    for (const tr of allRows) tbody.appendChild(tr);
  }});
}}

const bar = document.getElementById('compareBar'), cnt = document.getElementById('compareCount'), drawer = document.getElementById('compareDrawer');
const chosen = () => [...document.querySelectorAll('.cmpCheck:checked')].map(c => c.value);
function syncCompare() {{
  const picks = chosen();
  bar.hidden = picks.length < 2;
  cnt.textContent = picks.length + ' countries selected (pick 2–4)';
  if (picks.length < 2) drawer.hidden = true;
}}
for (const chk of document.querySelectorAll('.cmpCheck')) {{
  chk.addEventListener('change', () => {{
    if (chosen().length > 4) chk.checked = false;
    syncCompare();
  }});
}}
document.getElementById('clearCmp').addEventListener('click', () => {{
  for (const chk of document.querySelectorAll('.cmpCheck:checked')) chk.checked = false;
  syncCompare();
}});
document.getElementById('compareBtn').addEventListener('click', () => {{
  const picks = chosen();
  drawer.innerHTML = '<div class="compareGrid">' + picks.map(code => {{
    const c = CMP[code];
    return '<div class="cmpCard"><h3><a href="' + c.href + '">' + c.name + ' (' + code + ')</a></h3>' +
      '<div class="cmpRow"><span>Friction score</span><strong>' + c.score.total + '/100 (' + c.score.tier + ')</strong></div>' +
      '<div class="cmpRow"><span>Launch verdict</span><strong>' + c.verdict + '</strong></div>' +
      '<div class="cmpRow"><span>Digital VAT</span><strong>' + c.vat + '</strong></div>' +
      '<div class="cmpRow"><span>MoR solves tax?</span><strong>' + c.mor + '</strong></div>' +
      '<div class="cmpRow"><span>Local rep</span><strong>' + c.rep + ' (' + c.self_serve + ')</strong></div>' +
      '<div class="cmpRow"><span>US/EU cloud</span><strong>' + c.cloud + '</strong></div>' +
      '<div class="cmpRow"><span>Breach window</span><strong>' + c.breach + '</strong></div></div>';
  }}).join('') + '</div>';
  drawer.hidden = false;
}});
"""

    jsonld = [
        {
            "@context": "https://schema.org",
            "@type": "WebSite",
            "name": "RegBench",
            "url": ORIGIN,
            "description": "Open-source global SaaS launch and privacy compliance friction benchmark across 60 jurisdictions and 10 representative providers.",
        },
        {
            "@context": "https://schema.org",
            "@type": "Dataset",
            "name": "RegBench Foreign SaaS Launch & Privacy Compliance Index (2026)",
            "description": "Source-cited 0-100 friction scores across 60 jurisdictions (86 countries including EU-27) covering digital VAT, local privacy representation, government portals, and cross-border cloud transfers.",
            "url": ORIGIN + "/",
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
        "Objective 0-100 foreign SaaS compliance friction index across 60 jurisdictions (86 countries) and 10 privacy representative providers.",
        "/",
        "home",
        body,
        jsonld,
        js,
    )


def build_country_page(c: dict, providers: list[dict]) -> str:
    code = c["code"]
    s = c["score"]
    vb, pr, pf, ct = c["vat_billing"], c["privacy_rep"], c["portals_filings"], c["cloud_transfers"]
    ver, mat = c["launch_verdict"], c["regulatory_maturity"]

    prov_rows = []
    for p in providers:
        st = provider_status_for_country(p, code)
        if st == "none":
            continue
        st_label = {"live": "Live", "planned": "Planned / Waitlist", "referral": "Partner / Advisory"}[st]
        st_cls = {"live": "live", "planned": "prelaunch_waitlist", "referral": "enacted_active"}[st]
        prov_rows.append(
            f'<tr><td><strong><a href="{e(p["url"])}" target="_blank" rel="noopener noreferrer">{e(p["name"])}</a></strong></td>'
            f'<td><span class="pill {st_cls}">{st_label}</span></td>'
            f'<td>{e(p["starting_price_display"])}</td>'
            f'<td>{e(human(p["handles_portal_filings"]))}</td>'
            f'<td>{"Yes" if p["dpo_available"] else "No"}</td>'
            f'<td>{e(human(p["api_or_mcp"]))}</td></tr>'
        )
    if not prov_rows:
        prov_table = '<p style="color:var(--muted);margin:8px 0 0">No tracked self-serve or specialist privacy representative provider currently lists live coverage for this jurisdiction. Foreign SaaS teams typically rely on local law firms or verify whether exemptions apply.</p>'
    else:
        prov_table = (
            '<div class="tableWrap" style="margin-bottom:0"><table>'
            '<thead><tr><th>Provider</th><th>Status</th><th>Published starting price</th><th>Portal filings</th><th>DPO</th><th>API / MCP</th></tr></thead>'
            f'<tbody>{"".join(prov_rows)}</tbody></table></div>'
        )

    deep_guide = PORTERLY_GUIDES.get(code)
    guide_callout = (
        f'<div class="card" style="margin-bottom:24px;border-left:4px solid var(--ink)"><h3>Operational deep-dive guide</h3>'
        f'<p>Read the full foreign-SaaS operational walkthrough and preparation checklist on Porterly: '
        f'<a href="{e(deep_guide)}" target="_blank" rel="noopener noreferrer">{e(deep_guide)} &rarr;</a></p></div>'
        if deep_guide
        else ""
    )

    sources_html = "".join(
        f'<li>{f"<a href=\"{e(src)}\" target=\"_blank\" rel=\"noopener noreferrer\">{e(src)}</a>" if str(src).startswith("http") else e(src)}</li>'
        for src in (c.get("primary_sources") or [])
    )

    body = f"""
<div class="crumbs"><a href="/">Country Index</a><span>/</span><span>{e(c["name"])} ({code})</span></div>
<div class="eyebrow">{e(c["region"])} · Rank #{c["rank"]} of 60 · {e(c["status_2026"])}</div>
<h1>{e(c["name"])} — Foreign SaaS Compliance Profile</h1>
<div style="display:flex;gap:8px;flex-wrap:wrap;margin:0 0 22px">
  <span class="pill {s["tier"]}">Friction {s["total"]}/100 ({s["tier"]})</span>
  <span class="pill {ver}">{VERDICT_LABEL[ver]}</span>
  <span class="pill {mat}">{MATURITY_LABEL[mat]}</span>
</div>

<div class="kpiGrid">
  <div class="kpi"><strong>{s["tax"]}/20</strong><span>Billing &amp; Digital Tax</span></div>
  <div class="kpi"><strong>{s["rep"]}/25</strong><span>Local Privacy Rep</span></div>
  <div class="kpi"><strong>{s["portals"]}/30</strong><span>Portals, Licenses &amp; Blocking</span></div>
  <div class="kpi"><strong>{s["cloud"]}/25</strong><span>Cloud &amp; Transfers</span></div>
</div>

<div class="grid2">
  <div class="card">
    <h3>1. Billing &amp; Digital Tax ({s["tax"]}/20)</h3>
    <p>{e(vb["notes"])}</p>
    <dl class="kv">
      <dt>Digital VAT / GST</dt><dd>{e(vb["digital_vat_rate"])}</dd>
      <dt>Threshold</dt><dd>{e(vb["non_resident_threshold"])}</dd>
      <dt>B2B reverse charge</dt><dd>{"Yes" if vb["b2b_reverse_charge"] else "No / Conditional"}</dd>
      <dt>Local fiscal rep</dt><dd>{"Required (direct)" if vb["fiscal_rep_required"] else "Not required"}</dd>
      <dt>MoR handles cleanly</dt><dd>{"Yes (e.g. Paddle)" if vb["mor_handles_cleanly"] else "No / Partial"}</dd>
    </dl>
  </div>
  <div class="card">
    <h3>2. Privacy &amp; Local Representative ({s["rep"]}/25)</h3>
    <p>{e(pr["notes"])}</p>
    <dl class="kv">
      <dt>Statute</dt><dd>{e(pr["statute"])}</dd>
      <dt>Regulator</dt><dd><a href="{e(pr["regulator_url"])}" target="_blank" rel="noopener noreferrer">{e(pr["regulator"])}</a></dd>
      <dt>Local rep rule</dt><dd>{e(human(pr["local_rep_required"]))}{f" ({e(pr['local_rep_threshold'])})" if pr.get("local_rep_threshold") else ""}</dd>
      <dt>Unlimited rep liability</dt><dd>{"Yes" if pr["unlimited_rep_liability"] else "No"}</dd>
      <dt>Self-serve rep today</dt><dd>{e(human(pr["self_serve_rep_available"]))}</dd>
    </dl>
  </div>
  <div class="card">
    <h3>3. Government Portals &amp; Filings ({s["portals"]}/30)</h3>
    <p>{e(pf["notes"])}</p>
    <dl class="kv">
      <dt>Mandatory registration</dt><dd>{"Yes" if pf["mandatory_registration"] else "No"}</dd>
      <dt>Local ID / attestation wall</dt><dd>{"Yes" if pf["local_id_or_attestation_wall"] else "No"}</dd>
      <dt>Pre-approval / dossier</dt><dd>{"Yes" if pf["pre_approval_license_or_dossier"] else "No"}</dd>
      <dt>ISP blocking risk</dt><dd>{"Yes" if pf["isp_blocking_risk"] else "No"}</dd>
      <dt>Filing clock / SLA</dt><dd>{e(pf["filing_clock_or_sla"])}</dd>
    </dl>
  </div>
  <div class="card">
    <h3>4. Cloud Hosting &amp; Transfers ({s["cloud"]}/25)</h3>
    <p>{e(ct["notes"])}</p>
    <dl class="kv">
      <dt>US/EU cloud hosting</dt><dd>{e(human(ct["us_eu_cloud_allowed"]))}</dd>
      <dt>Overseas storage permit</dt><dd>{"Required" if ct["overseas_storage_permit_required"] else "Not required"}</dd>
      <dt>Breach notice clock</dt><dd>{e(ct["breach_notice_window"])}</dd>
      <dt>DPO requirement</dt><dd>{e(human(ct["dpo_required"]))}</dd>
    </dl>
  </div>
</div>

{guide_callout}

<section style="margin-bottom:28px">
  <h2>Benchmarked providers for {e(c["name"])}</h2>
  {prov_table}
</section>

<section class="card">
  <h3>Primary sources</h3>
  <ul style="margin:10px 0 0;padding-left:20px;line-height:1.7">{sources_html}</ul>
</section>
"""

    jsonld = [
        {
            "@context": "https://schema.org",
            "@type": "WebPage",
            "name": f"{c['name']} Foreign SaaS Launch & Privacy Compliance Benchmark (2026)",
            "url": f"{ORIGIN}/countries/{code.lower()}/",
            "description": f"{c['name']} scores {s['total']}/100 ({s['tier']}) on the RegBench Foreign SaaS Launch Friction Index. {c['status_2026']}.",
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


def build_providers_page(pdoc: dict) -> str:
    providers = pdoc["providers"]
    mors = pdoc["mor_tax_providers"]

    prows = []
    for p in providers:
        live = p.get("countries_live") or []
        planned = p.get("countries_planned") or []
        non_eu_live = [x for x in live if x not in EU_CODES and x not in {"GB", "CH", "NO", "IS", "LI", "MC"}]
        price_cell = (
            f'<a href="{e(p["pricing_url"])}" target="_blank" rel="noopener noreferrer">{e(p["starting_price_display"])}</a>'
            if p.get("pricing_url")
            else e(p["starting_price_display"])
        )
        prows.append(
            f'<tr>'
            f'<td><strong><a href="{e(p["url"])}" target="_blank" rel="noopener noreferrer">{e(p["name"])}</a></strong></td>'
            f'<td><span class="pill {e(p["model"])}">{e(human(p["model"]))}</span></td>'
            f'<td>{price_cell}</td>'
            f'<td class="num">{len(live)}</td>'
            f'<td>{", ".join(non_eu_live) if non_eu_live else "—"}</td>'
            f'<td>{", ".join(planned) if planned else "—"}</td>'
            f'<td>{e(human(p["handles_portal_filings"]))}</td>'
            f'<td>{"Yes" if p["dpo_available"] else "No"}</td>'
            f'<td>{e(human(p["api_or_mcp"]))}</td>'
            f'</tr>'
        )

    key_markets = ["EU", "GB", "CH", "TR", "TH", "KR", "CN", "EG", "SA", "AE", "VN", "ID", "EC", "PE", "RW"]
    heat_head = "".join(f'<th class="cc"><a href="/countries/{m.lower()}/">{m}</a></th>' for m in key_markets)
    heat_rows = []
    for p in providers:
        cells = []
        for m in key_markets:
            st = provider_status_for_country(p, m)
            if st == "live":
                cells.append('<td class="cell-live">Live</td>')
            elif st == "planned":
                cells.append('<td class="cell-plan">Waitlist</td>')
            elif st == "referral":
                cells.append('<td class="cell-ref">Partner</td>')
            else:
                cells.append('<td class="cell-none">·</td>')
        heat_rows.append(f'<tr><td><strong>{e(p["name"])}</strong></td>{"".join(cells)}</tr>')

    mor_cards = "".join(
        f'<div class="card"><h3><a href="{e(m.get("url", "#"))}" target="_blank" rel="noopener noreferrer">{e(m["name"])}</a>'
        f' <span class="pill {"green_mor" if m.get("status_2026") == "active" else "yellow_caution"}" style="vertical-align:middle;margin-left:6px">{e(human(m.get("status_2026", "active")))}</span></h3>'
        f'<p>{e(m.get("notes") or "")}</p>'
        f'<dl class="kv"><dt>Model</dt><dd>{e(human(m.get("model", "")))}</dd>'
        f'<dt>Tax / VAT scope</dt><dd>{e(m.get("vat_tax_countries_coverage") or "Indirect tax / VAT")}</dd>'
        f'<dt>Remits tax for you?</dt><dd>{"Yes (as Merchant of Record)" if m.get("handles_tax_remittance") else "No (calculation only — merchant files)"}</dd>'
        f'<dt>Privacy / PDPL rep</dt><dd>None (does not cover GDPR Art. 27, PDPL, or local privacy filings)</dd></dl></div>'
        for m in mors
    )

    body = f"""
<div class="eyebrow">Objective Provider Coverage &amp; Transparency Matrix · Updated {pdoc["updated_at"]}</div>
<h1>Global Privacy Representative Provider Benchmark</h1>
<p class="lead">Quantitative comparison of <strong>{len(providers)} privacy representative providers</strong> across published pricing transparency, live vs. planned country coverage, government portal filing depth, DPO bundling, and developer tooling (API/MCP).</p>

<section style="margin-bottom:32px">
  <h2>Provider comparison table</h2>
  <div class="tableWrap">
    <table>
      <thead>
        <tr>
          <th>Provider</th><th>Model</th><th>Published starting price</th><th class="num">Live countries</th>
          <th>Non-EU live</th><th>Planned / Waitlist</th><th>Portal filings</th><th>DPO</th><th>API / MCP</th>
        </tr>
      </thead>
      <tbody>{"".join(prows)}</tbody>
    </table>
  </div>
</section>

<section style="margin-bottom:32px">
  <h2>Coverage heatmap: European commodity floor vs. non-EU gap</h2>
  <p class="lead" style="margin-bottom:14px">Live self-serve coverage clusters heavily in Europe (EU, UK, Switzerland) and Türkiye. Outside Europe, only Thailand (Kooru/Formiti) and South Korea (KoreaAgent) have dedicated local-rep providers—leaving Egypt, Saudi Arabia, Vietnam, Indonesia, Ecuador, Peru, and Rwanda without live self-serve checkouts.</p>
  <div class="tableWrap">
    <table class="heat">
      <thead><tr><th>Provider</th>{heat_head}</tr></thead>
      <tbody>{"".join(heat_rows)}</tbody>
    </table>
  </div>
</section>

<section>
  <h2>Merchant of Record &amp; tax engines (Pillar 1 only)</h2>
  <p class="lead" style="margin-bottom:16px">MoRs cleanly absorb non-resident B2C digital VAT in most countries (solving Pillar 1), but none act as a statutory local privacy representative or file PDPL/PDPA regulator registrations.</p>
  <div class="grid2">{mor_cards}</div>
</section>
"""
    jsonld = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": "Global Privacy Representative Provider Benchmark (2026)",
        "url": f"{ORIGIN}/providers/",
        "description": "Objective 2026 comparison of Prighter, DataRep, EDPO, Kooru, Formiti, Engage Compliance, GDPRLocal, VeraSafe, KoreaAgent, and Porterly.",
    }
    return shell(
        "Privacy Representative Provider Benchmark (2026)",
        "Quantitative 2026 comparison of Prighter, DataRep, EDPO, Kooru, Formiti, Engage Compliance, GDPRLocal, VeraSafe, KoreaAgent, and Porterly across pricing and non-EU coverage.",
        "/providers/",
        "providers",
        body,
        jsonld,
    )


def build_methodology_page(portal_doc: dict) -> str:
    probes = portal_doc.get("probes") or []
    probe_rows = "".join(
        f'<tr><td><strong><a href="/countries/{r["code"].lower()}/">{e(r["country"])}</a></strong></td>'
        f'<td>{e(r["regulator"])}</td>'
        f'<td><a href="{e(r["url"])}" target="_blank" rel="noopener noreferrer">{e(r["url"])}</a></td>'
        f'<td><span class="pill {e(r["status"])}">{e(human(r["status"]))}</span></td>'
        f'<td class="num">{e(r["http_code"] or "—")}</td>'
        f'<td class="num">{r["latency_ms"]} ms</td>'
        f'<td style="color:var(--dim)">{e(r["note"])}</td></tr>'
        for r in probes
    )
    body = f"""
<div class="eyebrow">Open-Source Rubric · MIT Licensed</div>
<h1>Methodology &amp; Live Regulator Portal Monitor</h1>
<p class="lead">Every score on RegBench is computed deterministically by <a href="https://github.com/porterly-ai/regbench/blob/main/scripts/score.py" target="_blank" rel="noopener noreferrer"><code>scripts/score.py</code></a> from auditable JSON in GitHub. Pull requests with primary statutory citations are welcome.</p>

<div class="grid2">
  <div class="card">
    <h3>Pillar 1: Billing &amp; Digital Tax (0–20)</h3>
    <ul style="margin:10px 0 0;padding-left:18px;color:var(--muted);line-height:1.65">
      <li><strong>+12</strong> if major Merchants of Record (e.g. Paddle) cannot cleanly handle B2C digital VAT/tax</li>
      <li><strong>+6</strong> if direct non-resident registration requires a local fiscal representative</li>
      <li><strong>+2</strong> if no clean B2B reverse-charge exclusion applies</li>
    </ul>
  </div>
  <div class="card">
    <h3>Pillar 2: Local Privacy Representative (0–25)</h3>
    <ul style="margin:10px 0 0;padding-left:18px;color:var(--muted);line-height:1.65">
      <li><strong>+11</strong> mandatory rep / <strong>+6</strong> draft or partial / <strong>+4</strong> high-threshold only (0 if no omnibus privacy law is enacted)</li>
      <li><strong>+5</strong> if statute imposes unlimited liability on the local representative (e.g. Thailand PDPA §37(5))</li>
      <li><strong>+9</strong> if no self-serve rep provider exists / <strong>+6</strong> niche high-cost or quote-only / <strong>+0</strong> commodity self-serve live</li>
    </ul>
  </div>
  <div class="card">
    <h3>Pillar 3: Portals, Licenses &amp; Blocking (0–30)</h3>
    <ul style="margin:10px 0 0;padding-left:18px;color:var(--muted);line-height:1.65">
      <li><strong>+8</strong> mandatory regulator database/controller registration</li>
      <li><strong>+8</strong> local National ID, consular/MOFA attestation, or local-branch portal wall</li>
      <li><strong>+8</strong> pre-approval license or mandatory fixed-clock filing dossier</li>
      <li><strong>+6</strong> statutory ISP / network blocking enforcement risk</li>
    </ul>
  </div>
  <div class="card">
    <h3>Pillar 4: Cloud &amp; Cross-Border Transfers (0–25)</h3>
    <ul style="margin:10px 0 0;padding-left:18px;color:var(--muted);line-height:1.65">
      <li><strong>+18</strong> strict data localization / <strong>+12</strong> prior transfer permit or mandatory government TIA / <strong>+5</strong> SCCs or safeguards / <strong>+0</strong> free transfer</li>
      <li><strong>+4</strong> explicit overseas-storage authorization certificate required</li>
      <li><strong>+3</strong> mandatory DPO / <strong>+1</strong> conditional DPO</li>
    </ul>
  </div>
</div>

<section class="card" style="margin-bottom:28px">
  <h3>Regulatory maturity &amp; missing-country flags</h3>
  <p>We never guess rules for countries without enacted statutes. Every row is tagged as <span class="pill enacted_active">Enacted</span>, <span class="pill partial_or_pending">Partial / Pending</span>, or <span class="pill no_comprehensive_law">No Omnibus Law</span> (unenacted draft bills never add local-rep friction points). Countries not yet researched appear grey on the map as <em>Not benchmarked yet</em>.</p>
</section>

<section style="margin-bottom:28px">
  <h2>Live regulator portal reachability monitor</h2>
  <p class="lead" style="margin-bottom:14px">Automated foreign HTTP check last run <code>{e(portal_doc.get("checked_at", "—"))}</code> via GitHub Actions. A <code>waf_or_geo_blocked</code> status indicates the regulator portal returned HTTP 403/405/429 to an automated foreign request—a practical friction signal for overseas teams.</p>
  <div class="tableWrap">
    <table>
      <thead><tr><th>Country</th><th>Regulator</th><th>Portal URL</th><th>Status</th><th class="num">HTTP</th><th class="num">Latency</th><th>Note</th></tr></thead>
      <tbody>{probe_rows}</tbody>
    </table>
  </div>
</section>

<section class="card">
  <h3>Raw open-source exports &amp; governance</h3>
  <p>Download raw machine-readable snapshots directly: <a href="/api/v1/jurisdictions.json">/api/v1/jurisdictions.json</a> · <a href="/api/v1/providers.json">/api/v1/providers.json</a> · <a href="/api/v1/leaderboard.csv">/api/v1/leaderboard.csv</a>. RegBench is maintained as an open-source MIT project by <a href="https://vitko.inc" target="_blank" rel="noopener noreferrer">Vitko, Inc.</a> (makers of <a href="https://porterly.ai" target="_blank" rel="noopener noreferrer">Porterly</a>). Porterly is scored under the exact same objective rules and clearly marked as a prelaunch waitlist.</p>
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


def build_404() -> str:
    body = """
<div class="eyebrow">404 · Not found</div>
<h1>Page not found</h1>
<p class="lead">That benchmark page does not exist. Return to the 60-jurisdiction leaderboard or provider matrix.</p>
<p><a href="/">Go to Country Index &rarr;</a> · <a href="/providers/">Provider Benchmark &rarr;</a></p>
"""
    html_str = shell("Page not found", "Page not found on RegBench.", "/", "home", body, {})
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

    (OUT / "index.html").write_text(build_home(jdoc, pdoc, world_map), encoding="utf-8")
    (OUT / "providers").mkdir()
    (OUT / "providers" / "index.html").write_text(build_providers_page(pdoc), encoding="utf-8")
    (OUT / "methodology").mkdir()
    (OUT / "methodology" / "index.html").write_text(build_methodology_page(portal_doc), encoding="utf-8")
    (OUT / "404.html").write_text(build_404(), encoding="utf-8")

    urls = [f"{ORIGIN}/", f"{ORIGIN}/providers/", f"{ORIGIN}/methodology/"]
    for c in jdoc["jurisdictions"]:
        slug = c["code"].lower()
        cdir = OUT / "countries" / slug
        cdir.mkdir(parents=True)
        (cdir / "index.html").write_text(build_country_page(c, pdoc["providers"]), encoding="utf-8")
        urls.append(f"{ORIGIN}/countries/{slug}/")

    # Machine-readable public JSON & CSV API exports
    api = OUT / "api" / "v1"
    api.mkdir(parents=True)
    (api / "jurisdictions.json").write_text(json.dumps(jdoc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (api / "providers.json").write_text(json.dumps(pdoc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (api / "portal-status.json").write_text(json.dumps(portal_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["rank", "code", "name", "region", "total_score", "tier", "tax_score", "rep_score", "portals_score", "cloud_score", "launch_verdict", "regulatory_maturity", "digital_vat_rate", "mor_handles_cleanly", "local_rep_required", "self_serve_rep_available", "us_eu_cloud_allowed", "breach_notice_window"])
    for c in jdoc["jurisdictions"]:
        s = c["score"]
        w.writerow([
            c["rank"], c["code"], c["name"], c["region"], s["total"], s["tier"],
            s["tax"], s["rep"], s["portals"], s["cloud"],
            c["launch_verdict"], c["regulatory_maturity"],
            c["vat_billing"]["digital_vat_rate"], c["vat_billing"]["mor_handles_cleanly"],
            c["privacy_rep"]["local_rep_required"], c["privacy_rep"]["self_serve_rep_available"],
            c["cloud_transfers"]["us_eu_cloud_allowed"], c["cloud_transfers"]["breach_notice_window"],
        ])
    (api / "leaderboard.csv").write_text(buf.getvalue(), encoding="utf-8")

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
        "  Content-Security-Policy: default-src 'none'; img-src 'self' data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'\n",
        encoding="utf-8",
    )
    (OUT / "llms.txt").write_text(
        f"# RegBench — Global SaaS Launch & Privacy Compliance Benchmark\n\n"
        f"Open-source 0-100 friction benchmark across {jdoc['jurisdiction_count']} jurisdictions ({jdoc['countries_represented']} countries incl. EU-27) and {len(pdoc['providers'])} privacy representative providers.\n"
        f"Maintained by Vitko, Inc. (makers of Porterly, https://porterly.ai). Operational reference, not legal advice.\n\n"
        f"## Core pages\n"
        f"- Country Friction Leaderboard & World Map: {ORIGIN}/\n"
        f"- Global Privacy Representative & MoR Provider Benchmark: {ORIGIN}/providers/\n"
        f"- Scoring Methodology & Live Regulator Portal Monitor: {ORIGIN}/methodology/\n\n"
        f"## Machine-readable exports\n"
        f"- Jurisdictions JSON (60 jurisdictions): {ORIGIN}/api/v1/jurisdictions.json\n"
        f"- Providers JSON (10 privacy rep + 4 MoR providers): {ORIGIN}/api/v1/providers.json\n"
        f"- Leaderboard CSV: {ORIGIN}/api/v1/leaderboard.csv\n"
        f"- Source repository (MIT): https://github.com/porterly-ai/regbench\n",
        encoding="utf-8",
    )
    print(f"Built regbench.dev into {OUT}: {len(urls)} canonical HTML pages + JSON/CSV API exports.")


if __name__ == "__main__":
    build()
