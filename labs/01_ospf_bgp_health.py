#!/usr/bin/env python3
"""
Lab 01 — OSPF & BGP Routing Health Checker for Cisco IOS / IOS-XE.

Parses `show ip ospf neighbor` and `show ip bgp summary`, flags any neighbor
not in FULL (OSPF) or numeric prefix-received state (BGP), and returns exit code
0 when healthy or 1 when degraded.

Use `--mock` to run against built-in sample outputs without live hardware.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

import yaml

try:
    from netmiko import ConnectHandler
except ImportError:
    ConnectHandler = None

MOCK_OSPF = """
Neighbor ID     Pri   State           Dead Time   Address         Interface
192.0.2.2         1   FULL/DR         00:00:34    192.0.2.2       GigabitEthernet0/0
192.0.2.3         1   FULL/BDR        00:00:38    192.0.2.3       GigabitEthernet0/1
"""

MOCK_BGP = """
Neighbor        V           AS MsgRcvd MsgSent   TblVer  InQ OutQ Up/Down  State/PfxRcd
198.51.100.2    4        65002    1420    1418       42    0    0 3d12h          128
203.0.113.2     4        65003     890     892       42    0    0 1d04h           64
"""

OSPF_ROW = re.compile(r"^(?P<id>\d+\.\d+\.\d+\.\d+)\s+\d+\s+(?P<state>\S+)\s+\S+\s+(?P<addr>\d+\.\d+\.\d+\.\d+)\s+(?P<intf>\S+)")
BGP_ROW = re.compile(r"^(?P<peer>\d+\.\d+\.\d+\.\d+)\s+4\s+(?P<asn>\d+)\s+\d+\s+\d+\s+\d+\s+\d+\s+\d+\s+\S+\s+(?P<state>\S+)$")


def parse_ospf(output: str) -> list[dict]:
    peers = []
    for line in output.splitlines():
        m = OSPF_ROW.match(line.strip())
        if m:
            state = m.group("state")
            peers.append({
                "neighbor_id": m.group("id"),
                "address": m.group("addr"),
                "interface": m.group("intf"),
                "state": state,
                "healthy": state.startswith("FULL"),
            })
    return peers


def parse_bgp(output: str) -> list[dict]:
    peers = []
    for line in output.splitlines():
        m = BGP_ROW.match(line.strip())
        if m:
            state = m.group("state")
            peers.append({
                "neighbor": m.group("peer"),
                "asn": int(m.group("asn")),
                "state_or_pfx": state,
                "healthy": state.isdigit(),
            })
    return peers


def check_device(dev: dict, mock: bool) -> dict:
    if mock:
        ospf_raw, bgp_raw = MOCK_OSPF, MOCK_BGP
    else:
        if ConnectHandler is None:
            raise RuntimeError("netmiko is not installed — run: pip install -r requirements.txt")
        user = os.environ.get("NET_USERNAME")
        pwd = os.environ.get("NET_PASSWORD")
        if not user or not pwd:
            raise RuntimeError("Set NET_USERNAME and NET_PASSWORD environment variables.")
        with ConnectHandler(
            device_type=dev.get("device_type", "cisco_ios"),
            host=dev["host"],
            username=user,
            password=pwd,
            secret=os.environ.get("NET_SECRET", ""),
        ) as conn:
            ospf_raw = conn.send_command("show ip ospf neighbor")
            bgp_raw = conn.send_command("show ip bgp summary")

    ospf = parse_ospf(ospf_raw)
    bgp = parse_bgp(bgp_raw)
    degraded = [p for p in ospf + bgp if not p["healthy"]]
    return {
        "device": dev["name"],
        "host": dev["host"],
        "ospf_neighbors": ospf,
        "bgp_peers": bgp,
        "status": "HEALTHY" if not degraded else "DEGRADED",
    }


def main() -> int:
    p = argparse.ArgumentParser(description="Verify OSPF and BGP routing health on Cisco routers.")
    p.add_argument("-i", "--inventory", type=Path, default=Path("inventory.example.yaml"))
    p.add_argument("--mock", action="store_true", help="Run offline with built-in sample router outputs")
    args = p.parse_args()

    inv = yaml.safe_load(args.inventory.read_text(encoding="utf-8")) or {}
    report = [check_device(d, args.mock) for d in inv.get("devices", [])]
    print(json.dumps(report, indent=2))
    return 1 if any(r["status"] != "HEALTHY" for r in report) else 0


if __name__ == "__main__":
    sys.exit(main())
