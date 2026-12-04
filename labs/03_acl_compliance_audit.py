#!/usr/bin/env python3
"""
Lab 03 — Cisco IOS Security & ACL Compliance Auditor.

Evaluates a Cisco IOS running-config file against CIS-aligned hardening controls
and prints a JSON compliance report with score percentage.
Exit code: 0 if 100% compliant, 1 if any control failed.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

CONTROLS = [
    ("CIS-1.1", "SSH Version 2 enforced", r"^ip ssh version 2\b"),
    ("CIS-1.2", "Password encryption enabled", r"^service password-encryption\b"),
    ("CIS-1.3", "Insecure HTTP server disabled", r"^no ip http server\b"),
    ("CIS-1.4", "AAA new-model enabled", r"^aaa new-model\b"),
    ("CIS-1.5", "VTY restricted to SSH only", r"^\s*transport input ssh\b"),
    ("CIS-1.6", "VTY access-class ACL applied", r"^\s*access-class \S+ in\b"),
    ("CIS-1.7", "Centralized Syslog configured", r"^logging host \S+"),
    ("CIS-1.8", "NTP server configured", r"^ntp server \S+"),
]


def audit_config(text: str) -> dict:
    results = []
    passed = 0
    for cid, title, pattern in CONTROLS:
        ok = bool(re.search(pattern, text, flags=re.MULTILINE))
        if ok:
            passed += 1
        results.append({"id": cid, "control": title, "status": "PASS" if ok else "FAIL"})

    score = round((passed / len(CONTROLS)) * 100, 1)
    return {
        "score_percent": score,
        "passed": passed,
        "total": len(CONTROLS),
        "controls": results,
    }


def main() -> int:
    p = argparse.ArgumentParser(description="Audit Cisco IOS config file for security compliance.")
    p.add_argument("--config", type=Path, required=True, help="Path to Cisco IOS .cfg file")
    args = p.parse_args()

    report = audit_config(args.config.read_text(encoding="utf-8", errors="replace"))
    print(json.dumps(report, indent=2))
    return 0 if report["passed"] == report["total"] else 1


if __name__ == "__main__":
    sys.exit(main())
