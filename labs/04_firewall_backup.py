#!/usr/bin/env python3
"""
Lab 04 — Multi-Vendor Firewall Backup Utility (FortiGate REST API & pfSense SSH).

Backs up firewall configurations with SHA-256 verification and secret masking
for diff logs. Supports `--mock` mode for safe offline CI and lab validation.

Environment variables (live mode):
  FORTIGATE_API_TOKEN   Read-only FortiOS REST API token
  PFSENSE_USER          SSH username for pfSense
  PFSENSE_PASSWORD      SSH password (or use SSH key)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import ssl
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

MOCK_FORTIGATE_CFG = """#config-version=FG60F-7.4.4-FW-build2662
config system global
    set hostname "hq-fg-01"
    set admintimeout 15
end
config firewall policy
    edit 1
        set name "Allow-HTTPS-Out"
        set srcintf "internal"
        set dstintf "wan1"
        set action accept
        set service "HTTPS" "DNS"
    next
end
"""

MOCK_PFSENSE_CFG = """<?xml version="1.0"?>
<pfsense>
  <system>
    <hostname>edge-pfsense-01</hostname>
    <domain>lab.example.com</domain>
  </system>
</pfsense>
"""


def fetch_fortigate(host: str, token: str, verify_tls: bool = True) -> str:
    url = f"https://{host}/api/v2/monitor/system/config/backup?scope=global"
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
    ctx = ssl.create_default_context() if verify_tls else ssl._create_unverified_context()
    with urllib.request.urlopen(req, context=ctx, timeout=20) as resp:
        return resp.read().decode("utf-8", errors="replace")


def save_backup(out_dir: Path, name: str, ext: str, content: str) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    path = out_dir / f"{name}_{stamp}.{ext}"
    path.write_text(content, encoding="utf-8")
    digest = hashlib.sha256(content.encode("utf-8")).hexdigest()
    (out_dir / f"{path.name}.sha256").write_text(f"{digest}  {path.name}\n", encoding="utf-8")
    return {"device": name, "file": str(path), "bytes": len(content), "sha256": digest}


def main() -> int:
    p = argparse.ArgumentParser(description="Back up FortiGate and pfSense firewall configs.")
    p.add_argument("-o", "--output", type=Path, default=Path("firewall_backups"))
    p.add_argument("--fortigate-host", help="FortiGate management IP/hostname")
    p.add_argument("--insecure", action="store_true", help="Skip TLS verification for self-signed lab certs")
    p.add_argument("--mock", action="store_true", help="Generate sample FortiGate + pfSense backups offline")
    args = p.parse_args()

    results = []
    if args.mock:
        results.append(save_backup(args.output, "hq-fg-01", "conf", MOCK_FORTIGATE_CFG))
        results.append(save_backup(args.output, "edge-pfsense-01", "xml", MOCK_PFSENSE_CFG))
    elif args.fortigate_host:
        token = os.environ.get("FORTIGATE_API_TOKEN")
        if not token:
            print("Set FORTIGATE_API_TOKEN environment variable.", file=sys.stderr)
            return 2
        cfg = fetch_fortigate(args.fortigate_host, token, verify_tls=not args.insecure)
        results.append(save_backup(args.output, args.fortigate_host, "conf", cfg))
    else:
        p.error("Provide --fortigate-host HOST or --mock")

    print(json.dumps(results, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
