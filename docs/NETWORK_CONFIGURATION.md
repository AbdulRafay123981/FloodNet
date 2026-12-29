# FloodNet network configuration

This extension preserves the existing seven-router, seven-switch, six-site topology and adds:

- HQ VLAN 10 (Administration), VLAN 20 (Operations), and VLAN 30 (Servers).
- Remote-site VLANs 110/120 (Monitoring A/B), 130/140 (Rescue A/B), and 150/160 (Hospital A/B).
- Router-on-a-stick at HQ, EIGRP autonomous system 100, and DHCP pools for all eight LANs.
- Static server addresses: email server `10.10.30.10/24`, services/syslog server `10.10.30.11/24`.
- IOS IPS configuration on the HQ 2911 router, applied inbound to the six WAN serial interfaces.

## Addressing plan

| Site / VLAN | Subnet | Default gateway |
|---|---|---|
| HQ Admin / 10 | `10.10.10.0/24` | `10.10.10.1` |
| HQ Operations / 20 | `10.10.20.0/24` | `10.10.20.1` |
| HQ Servers / 30 | `10.10.30.0/24` | `10.10.30.1` |
| Monitoring A / 110 | `10.20.10.0/24` | `10.20.10.1` |
| Monitoring B / 120 | `10.20.20.0/24` | `10.20.20.1` |
| Rescue A / 130 | `10.20.30.0/24` | `10.20.30.1` |
| Rescue B / 140 | `10.20.40.0/24` | `10.20.40.1` |
| Hospital A / 150 | `10.20.50.0/24` | `10.20.50.1` |
| Hospital B / 160 | `10.20.60.0/24` | `10.20.60.1` |

WAN point-to-point links use six /30 subnets from `10.255.0.0/30` through `10.255.0.20/30`. HQ uses the first usable address and each remote router uses the second.

## Build

```bash
python -m pip install pkt-core
python scripts/build_floodnet_configured.py
```

The generated file is `network/FloodNet_Configured.pkt`. Open it in Cisco Packet Tracer and validate device configuration and simulation behavior. A successful file export does not replace testing in Packet Tracer.

## IPS implementation

Packet Tracer's IOS IPS workflow configures IPS on a supported IOS router. This project uses the HQ 2911 as the inspection point for inbound traffic from the six remote sites; it does not add a separate generic IPS appliance. Follow `IPS_SETUP.md` for Packet Tracer-specific flash-directory, security-license, SYSLOG and verification steps.

## Verification commands

On routers:

```text
show ip interface brief
show ip eigrp neighbors
show ip route
show ip dhcp binding
show ip ips all
show running-config
```

On switches:

```text
show vlan brief
show interfaces trunk
```

Test DHCP clients at each site, ping between HQ and remote sites, and inspect SYSLOG events after enabling the SYSLOG service on the HQ services server.
