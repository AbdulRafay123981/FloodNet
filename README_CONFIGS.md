# FloodNet Implementation & Config Injection Guide

## Config Problem Fix (pkt_core)
`pkt_core.builder.lab.Lab` builds physical topology XML (`.pkt`), not IOS startup/running configs.
To solve this cleanly in your repo:
1. Run `build_floodnet.py` to generate `FloodNet_Connected_Base.pkt` (46 links with backup link) and `floodnet_manifest.json`.
2. Paste each device's `.cfg` file from `configs/` into the corresponding router/switch CLI (or use a Packet Tracer automation/script loader on your branch).
3. On `HQ-EMAIL-SERVER` (`192.168.12.10`, GW `192.168.12.1`):
   - Enable **Email** service and create mailboxes: `hq-ops`, `monitoring-a`, `monitoring-b`, `rescue-a`, `rescue-b`, `hospital-a`, `hospital-b`.
   - Enable **DNS** service for `floodnet.local` -> A records `mail.floodnet.local` = `192.168.12.10` and `portal.floodnet.local` = `192.168.12.10`.
   - Enable **HTTP** service for the basic flood-warning portal page.

## Verification Commands
- `show ip eigrp neighbors`
- `show ip route`
- `show vlan brief`
- `show interfaces trunk`
- Client `ipconfig /all` (confirm DHCP lease + DNS `192.168.12.10`)
- Failover test: shut down HQ `Serial0/0/0` (`Monitoring-A` WAN) and verify EIGRP reconverges via `10.0.0.24/30` (`Monitoring-B`).
