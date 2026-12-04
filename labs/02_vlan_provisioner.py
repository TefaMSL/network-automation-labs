#!/usr/bin/env python3
"""
Lab 02 — Declarative Cisco IOS VLAN Provisioner.

Reads desired VLANs from a YAML file, generates idempotent Cisco IOS CLI
commands, and either prints them (`--dry-run`) or pushes them over SSH.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import yaml

try:
    from netmiko import ConnectHandler
except ImportError:
    ConnectHandler = None


def build_vlan_commands(vlans: list[dict]) -> list[str]:
    cmds: list[str] = []
    for v in vlans:
        vid = int(v["id"])
        if not (2 <= vid <= 4094):
            raise ValueError(f"Invalid VLAN ID: {vid}")
        name = str(v["name"]).strip().replace(" ", "_")[:32]
        cmds.extend([f"vlan {vid}", f" name {name}", " state active", "exit"])
    return cmds


def main() -> int:
    p = argparse.ArgumentParser(description="Provision VLANs on Cisco IOS switches from YAML.")
    p.add_argument("--vlans", type=Path, default=Path("vlans.example.yaml"))
    p.add_argument("--inventory", type=Path, default=Path("inventory.example.yaml"))
    p.add_argument("--dry-run", action="store_true", help="Print commands without connecting to switches")
    args = p.parse_args()

    vlan_data = yaml.safe_load(args.vlans.read_text(encoding="utf-8")) or {}
    cmds = build_vlan_commands(vlan_data.get("vlans", []))

    if args.dry_run:
        print("! --- Generated Cisco IOS VLAN Commands (dry-run) ---")
        print("\n".join(cmds))
        return 0

    if ConnectHandler is None:
        print("netmiko is required for live execution: pip install -r requirements.txt", file=sys.stderr)
        return 2

    user = os.environ.get("NET_USERNAME")
    pwd = os.environ.get("NET_PASSWORD")
    if not user or not pwd:
        print("Set NET_USERNAME and NET_PASSWORD environment variables.", file=sys.stderr)
        return 2

    inv = yaml.safe_load(args.inventory.read_text(encoding="utf-8")) or {}
    for dev in inv.get("devices", []):
        if dev.get("role") == "edge":
            continue
        print(f"==> Applying {len(vlan_data.get('vlans', []))} VLANs to {dev['name']} ({dev['host']})")
        with ConnectHandler(
            device_type=dev.get("device_type", "cisco_ios"),
            host=dev["host"],
            username=user,
            password=pwd,
            secret=os.environ.get("NET_SECRET", ""),
        ) as conn:
            conn.enable()
            output = conn.send_config_set(cmds)
            conn.save_config()
            print(output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
