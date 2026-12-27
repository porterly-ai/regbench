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


if __name__ == "__main__":
    rescore()
