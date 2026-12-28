#!/usr/bin/env python3
"""Transparent, rules-based Foreign SaaS Launch Friction scoring engine (0-100).

Headline scores assume Merchant of Record (MoR) B2C billing (e.g. Paddle, FastSpring,
Stripe Managed Payments). Direct B2C / Stripe Tax scores (where the seller still owns
tax registration, filing, and remittance) and mandatory regulatory gates are computed
alongside the headline score so triage scores are never confused with launch clearance.
"""

from __future__ import annotations
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

NO_TAX_RE = re.compile(r"^(0%|none\b|no\s+(digital|vat|gst|sales|indirect)|exempt\b)", re.I)


def has_foreign_digital_tax(vb: dict) -> bool:
    """Return True when a jurisdiction imposes indirect tax on non-resident SaaS sales."""
    rate = str(vb.get("digital_vat_rate") or "").strip()
    if not rate:
        return False
    # Range starting at 0% (e.g. US "0%–10.25%+ state/local sales tax") taxes SaaS in non-zero states.
    if re.match(r"^0%\s*[–\-]", rate):
        return True
    if NO_TAX_RE.match(rate):
        return False
    return True


def compute_mandatory_gates(c: dict) -> list[str]:
    """Enumerate discrete legal/operational gates separate from the aggregate friction score."""
    vb = c["vat_billing"]
    pr = c["privacy_rep"]
    pf = c["portals_filings"]
    ct = c["cloud_transfers"]
    maturity = c.get("regulatory_maturity", "enacted_active")

    gates: list[str] = []
    if maturity != "no_comprehensive_law" and pr["local_rep_required"] == "mandatory":
        gates.append("Mandatory local privacy representative")
    if pf["mandatory_registration"]:
        gates.append("Mandatory regulator registration")
    if pf["local_id_or_attestation_wall"]:
        gates.append("Local ID or attestation portal wall")
    if pf["pre_approval_license_or_dossier"] or ct["overseas_storage_permit_required"] or ct["us_eu_cloud_allowed"] == "permit_or_tia_required":
        gates.append("Prior approval license or transfer permit")
    if ct["us_eu_cloud_allowed"] == "strict_localization":
        gates.append("Strict data localization")
    if pf["isp_blocking_risk"]:
        gates.append("ISP / network blocking risk")
    if vb["fiscal_rep_required"]:
        gates.append("Local fiscal rep for direct tax sales")
    return gates


def compute_score(c: dict) -> dict:
    vb = c["vat_billing"]
    pr = c["privacy_rep"]
    pf = c["portals_filings"]
    ct = c["cloud_transfers"]
    maturity = c.get("regulatory_maturity", "enacted_active")

    # Pillar 1: Billing & Digital Tax (0-20) under Merchant of Record (MoR) baseline
    tax = (
        (0 if vb["mor_handles_cleanly"] else 12)
        + (6 if vb["fiscal_rep_required"] else 0)
        + (0 if vb["b2b_reverse_charge"] else 2)
    )
    # Direct B2C / Stripe Tax seller (calculation only, no MoR remittance)
    direct_b2c_tax = (
        (12 if has_foreign_digital_tax(vb) else 0)
        + (6 if vb["fiscal_rep_required"] else 0)
        + (0 if vb["b2b_reverse_charge"] else 2)
    )
    direct_b2c_tax = min(20, max(tax, direct_b2c_tax))

    # Pillar 2: Local Privacy Representative (0-25)
    # Never score unenacted drafts when no comprehensive privacy law exists.
    if maturity == "no_comprehensive_law":
        rep = 0
    else:
        rep_base = {"mandatory": 11, "draft_or_partial": 6, "threshold": 4, "none": 0}[
            pr["local_rep_required"]
        ]
        ss_pen = 0
        if pr["local_rep_required"] != "none":
            ss_pen = {"none": 9, "niche_expensive": 6, "live": 0}[
                pr["self_serve_rep_available"]
            ]
        rep = min(25, rep_base + (5 if pr["unlimited_rep_liability"] else 0) + ss_pen)

    # Pillar 3: Government Portals, Licenses & Blocking (0-30)
    portals = (
        (8 if pf["mandatory_registration"] else 0)
        + (8 if pf["local_id_or_attestation_wall"] else 0)
        + (8 if pf["pre_approval_license_or_dossier"] else 0)
        + (6 if pf["isp_blocking_risk"] else 0)
    )

    # Pillar 4: Cloud Hosting & Cross-Border Transfers (0-25)
    cloud_base = {
        "strict_localization": 18,
        "permit_or_tia_required": 12,
        "with_safeguards_or_sccs": 5,
        "free": 0,
    }[ct["us_eu_cloud_allowed"]]
    dpo_pts = {"mandatory": 3, "conditional": 1, "none": 0}[ct["dpo_required"]]
    cloud = min(
        25,
        cloud_base + (4 if ct["overseas_storage_permit_required"] else 0) + dpo_pts,
    )

    total = tax + rep + portals + cloud
    direct_b2c_total = min(100, direct_b2c_tax + rep + portals + cloud)
    tier = (
        "Severe"
        if total >= 60
        else ("High" if total >= 38 else ("Moderate" if total >= 18 else "Low"))
    )
    return {
        "total": total,
        "tier": tier,
        "tax": tax,
        "rep": rep,
        "portals": portals,
        "cloud": cloud,
        "assumed_sales_model": "mor_b2c",
        "direct_b2c_tax": direct_b2c_tax,
        "direct_b2c_total": direct_b2c_total,
        "direct_b2c_delta": direct_b2c_total - total,
    }


EU_PLUS_EURO_CORE = {
    "AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE",
    "IT", "LV", "LT", "LU", "MT", "NL", "PL", "PT", "RO", "SK", "SI", "ES", "SE",
    "GB", "CH", "NO", "IS", "LI", "MC",
}


def compute_provider_score(p: dict) -> dict:
    """Deterministic 0-100 Provider Readiness & Global Coverage Score.

    Four auditable pillars (higher = stronger self-serve global coverage):
      1. Pricing & Onboarding Transparency (0-25): published pricing (+15) + self-serve (+10)
      2. Geographic & Non-EU Reach (0-30): live footprint (0-15) + non-EU live markets (0-15)
      3. Operational Filing & DPO Depth (0-30): portal filings (0-20) + DPO available (+10)
      4. Developer & AI-Agent Readiness (0-15): API/MCP capability (0-15)
    """
    transparency = (15 if p.get("pricing_transparent") else 0) + (10 if p.get("model") == "self_serve" else 0)

    live = list(p.get("countries_live") or [])
    live_n = len(live)
    footprint = 15 if live_n >= 30 else (12 if live_n >= 20 else (9 if live_n >= 5 else (6 if live_n >= 1 else 0)))
    non_eu_n = sum(1 for code in live if code not in EU_PLUS_EURO_CORE)
    non_eu = min(15, 5 + (non_eu_n - 1) * 2) if non_eu_n >= 1 else 0
    coverage = footprint + non_eu

    filings = {"yes": 20, "partial": 12, "address_only": 5, "planned": 0, "none": 0}.get(
        p.get("handles_portal_filings", "none"), 0
    )
    dpo = 10 if p.get("dpo_available") else 0
    operations = filings + dpo

    developer = {"api_and_mcp": 15, "api": 12, "read_only_mcp": 8, "none": 0}.get(
        p.get("api_or_mcp", "none"), 0
    )

    total = transparency + coverage + operations + developer
    tier = (
        "Comprehensive"
        if total >= 70
        else ("Strong" if total >= 55 else ("Focused" if total >= 35 else ("Prelaunch" if p.get("model") == "prelaunch_waitlist" else "Limited")))
    )
    return {
        "total": total,
        "tier": tier,
        "transparency": transparency,
        "coverage": coverage,
        "operations": operations,
        "developer": developer,
        "non_eu_live_count": non_eu_n,
    }


def rescore() -> None:
    path = DATA / "jurisdictions.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    for c in doc["jurisdictions"]:
        c["score"] = compute_score(c)
        c["mandatory_gates"] = compute_mandatory_gates(c)
    doc["jurisdictions"].sort(key=lambda c: (-c["score"]["total"], c["name"]))
    for idx, c in enumerate(doc["jurisdictions"], 1):
        c["rank"] = idx
    path.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Rescored {len(doc['jurisdictions'])} jurisdictions in {path.name}")

    ppath = DATA / "providers.json"
    pdoc = json.loads(ppath.read_text(encoding="utf-8"))
    pdoc["methodology"] = {
        "max_score": 100,
        "pillars": {
            "transparency": {"max": 25, "label": "Pricing & Onboarding"},
            "coverage": {"max": 30, "label": "Geographic & Non-EU Reach"},
            "operations": {"max": 30, "label": "Filings & DPO Depth"},
            "developer": {"max": 15, "label": "API & MCP Readiness"},
        },
    }
    for p in pdoc["providers"]:
        p["score"] = compute_provider_score(p)
    pdoc["providers"].sort(key=lambda p: (-p["score"]["total"], p["name"]))
    for idx, p in enumerate(pdoc["providers"], 1):
        p["rank"] = idx
    ppath.write_text(json.dumps(pdoc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Rescored {len(pdoc['providers'])} providers in {ppath.name}")


if __name__ == "__main__":
    rescore()
