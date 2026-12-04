# Network Automation Labs (NetDevOps · Python · Netmiko · Ansible)

![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)
![Cisco](https://img.shields.io/badge/Cisco-IOS%20%2F%20IOS--XE-1BA0D7?logo=cisco&logoColor=white)
![Ansible](https://img.shields.io/badge/Ansible-cisco.ios-EE0000?logo=ansible&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green)

Practical **NetDevOps** automation labs for Cisco IOS / IOS-XE networks built for EVE-NG, GNS3, CML, and production change-control workflows. Every lab supports `--dry-run` / offline testing mode so you can validate logic safely before touching live gear.

```mermaid
flowchart LR
  inv["inventory.yaml\nvlans.yaml"] --> py["Python NetDevOps Labs\n(Netmiko / Paramiko)"]
  inv --> ans["Ansible Playbooks\n(cisco.ios)"]
  py --> core["Core & Edge Routers\n(OSPF / BGP / ACL Audit)"]
  ans --> sw["Access Switches\n(VLANs & Baseline)"]
```

## Labs Included

| Lab | Purpose |
| :--- | :--- |
| `labs/01_ospf_bgp_health.py` | Verifies OSPF neighbor states (`FULL`) and BGP peer sessions across routers; outputs JSON report and non-zero exit code if any adjacency is degraded. Includes `--mock` mode for CI/offline testing. |
| `labs/02_vlan_provisioner.py` | Reads desired VLANs from `vlans.example.yaml` and generates or applies Cisco IOS VLAN + SVI + trunk configuration with `--dry-run` preview. |
| `labs/03_acl_compliance_audit.py` | Audits Cisco IOS configurations against CIS-aligned hardening checks (SSHv2, `no ip http server`, `service password-encryption`, VTY SSH-only + ACL, Syslog, NTP) and computes a compliance score. |
| `ansible/deploy_vlans.yml` | Declarative Ansible playbook (`cisco.ios.ios_vlans`) for multi-switch VLAN deployment. |

## Quick Start

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 1. Test OSPF/BGP health parser offline with mock outputs
python3 labs/01_ospf_bgp_health.py --mock

# 2. Preview generated Cisco IOS VLAN commands without connecting
python3 labs/02_vlan_provisioner.py --vlans vlans.example.yaml --dry-run

# 3. Audit a sample Cisco IOS config file for security compliance
python3 labs/03_acl_compliance_audit.py --config samples/core-sw-01.cfg
```

> [!NOTE]
> All IP addresses use RFC 5737 documentation ranges (`192.0.2.0/24`, `198.51.100.0/24`). Credentials are read exclusively from environment variables (`NET_USERNAME`, `NET_PASSWORD`, `NET_SECRET`).

## License

[MIT](./LICENSE)
