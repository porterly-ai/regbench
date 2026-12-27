#!/usr/bin/env python3
"""Daily automated reachability & TLS monitor for key national privacy regulator portals."""

from __future__ import annotations
import concurrent.futures
import datetime
import json
import ssl
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "portal-status.json"

PORTALS = [
    {"code": "EG", "country": "Egypt", "regulator": "PDPC", "url": "https://pdpc.gov.eg/"},
    {"code": "SA", "country": "Saudi Arabia", "regulator": "SDAIA", "url": "https://dgp.sdaia.gov.sa/"},
    {"code": "TH", "country": "Thailand", "regulator": "PDPC Thailand", "url": "https://www.pdpc.or.th/"},
    {"code": "TR", "country": "Türkiye", "regulator": "KVKK", "url": "https://www.kvkk.gov.tr/"},
    {"code": "KR", "country": "South Korea", "regulator": "PIPC", "url": "https://www.pipc.go.kr/"},
    {"code": "RW", "country": "Rwanda", "regulator": "NCSA DPO", "url": "https://dpo.gov.rw/"},
    {"code": "KE", "country": "Kenya", "regulator": "ODPC", "url": "https://www.odpc.go.ke/"},
    {"code": "GH", "country": "Ghana", "regulator": "DPC", "url": "https://www.dataprotection.org.gh/"},
    {"code": "ID", "country": "Indonesia", "regulator": "Komdigi", "url": "https://www.komdigi.go.id/"},
    {"code": "EC", "country": "Ecuador", "regulator": "SPDP", "url": "https://spdp.gob.ec/"},
    {"code": "BR", "country": "Brazil", "regulator": "ANPD", "url": "https://www.gov.br/anpd/"},
    {"code": "GB", "country": "United Kingdom", "regulator": "ICO", "url": "https://ico.org.uk/"},
]


def probe(item: dict) -> dict:
    start = time.monotonic()
    ctx = ssl.create_default_context()
    req = urllib.request.Request(
        item["url"],
        headers={"User-Agent": "RegBench-Portal-Monitor/1.0 (+https://regbench.dev/methodology/)"},
        method="GET",
    )
    status = "unreachable"
    http_code = None
    note = ""
    try:
        with urllib.request.urlopen(req, timeout=10, context=ctx) as resp:
            http_code = resp.status
            status = "reachable" if 200 <= resp.status < 400 else "degraded"
    except urllib.error.HTTPError as e:
        http_code = e.code
        # 403/405 often means geo-blocking or WAF blocking automated foreign requests!
        if e.code in (403, 405, 429):
            status = "waf_or_geo_blocked"
            note = f"HTTP {e.code} from foreign automated probe"
        else:
            status = "degraded"
            note = f"HTTP {e.code}"
    except Exception as e:
        note = type(e).__name__
    ms = int((time.monotonic() - start) * 1000)
    return {
        **item,
        "status": status,
        "http_code": http_code,
        "latency_ms": ms,
        "note": note,
    }


def main() -> None:
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        results = list(ex.map(probe, PORTALS))
    doc = {
        "checked_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "probes": results,
    }
    OUT.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for r in results:
        print(f"  {r['code']} {r['regulator']:14s} {r['status']:18s} http={r['http_code']} {r['latency_ms']}ms {r['note']}")


if __name__ == "__main__":
    main()
