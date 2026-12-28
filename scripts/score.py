#!/usr/bin/env python3
"""Deterministic, transparent Foreign SaaS Launch Friction scoring engine (0-100)."""

from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"


def compute_score(c: dict) -> dict:
    vb = c["vat_billing"]
    pr = c["privacy_rep"]
    pf = c["portals_filings"]
    ct = c["cloud_transfers"]
    maturity = c.get("regulatory_maturity", "enacted_active")

    # Pillar 1: Billing & Digital Tax (0-20)
    tax = (
        (0 if vb["mor_handles_cleanly"] else 12)
        + (6 if vb["fiscal_rep_required"] else 0)
        + (0 if vb["b2b_reverse_charge"] else 2)
    )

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
