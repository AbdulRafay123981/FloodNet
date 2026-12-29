"""Build the extended FloodNet Packet Tracer topology with IP, VLAN, DHCP,
EIGRP and IOS IPS configuration.

Install: python -m pip install pkt-core
Run:     python scripts/build_floodnet_configured.py

IOS IPS is configured on the HQ 2911 router, as in Cisco Packet Tracer's
IOS IPS workflow; this is not a separate physical IPS appliance.
"""
from pathlib import Path
import xml.etree.ElementTree as ET

from pkt_core.builder.lab import Lab

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "network" / "FloodNet_Configured.pkt"

SITES = [
    ("Monitoring-A", 100, 550, 110, "10.20.10.0", "10.20.10.1", "10.255.0.1"),
    ("Monitoring-B", 400, 550, 120, "10.20.20.0", "10.20.20.1", "10.255.0.5"),
    ("Rescue-A", 700, 550, 130, "10.20.30.0", "10.20.30.1", "10.255.0.9"),
    ("Rescue-B", 1000, 550, 140, "10.20.40.0", "10.20.40.1", "10.255.0.13"),
    ("Hospital-A", 1300, 550, 150, "10.20.50.0", "10.20.50.1", "10.255.0.17"),
    ("Hospital-B", 1600, 550, 160, "10.20.60.0", "10.20.60.1", "10.255.0.21"),
]
HQ_SERIAL = [
    "Serial0/0/0", "Serial0/0/1", "Serial0/1/0",
    "Serial0/1/1", "Serial0/2/0", "Serial0/2/1",
]


def set_dhcp(lab, device_id):
    """Mark the end-device NIC to request an address from its router."""
    port = lab._els[device_id].find(".//PORT")
    if port is None:
        raise RuntimeError("No network port found for DHCP client")
    flag = port.find("PORT_DHCP_ENABLE")
    if flag is None:
        flag = ET.SubElement(port, "PORT_DHCP_ENABLE")
    flag.text = "true"


def router_config(hostname, interfaces, pools, enable_ips=False):
    lines = [
        "version 15.1", f"hostname {hostname}", "no ip domain-lookup",
        "service timestamps log datetime msec", "logging on",
        "router eigrp 100", " no auto-summary",
        " network 10.0.0.0 0.255.255.255",
    ]
    for interface, ip, mask, extras in interfaces:
        lines.append(f"interface {interface}")
        if ip:
            lines.append(f" ip address {ip} {mask}")
        lines.extend(extras)
        lines.extend([" no shutdown", "exit"])
    for pool, network, gateway in pools:
        lines.extend([
            f"ip dhcp excluded-address {gateway} {gateway}",
            f"ip dhcp pool {pool}", f" network {network} 255.255.255.0",
            f" default-router {gateway}", " dns-server 10.10.30.11", "exit",
        ])
    if enable_ips:
        lines.extend([
            "logging host 10.10.30.11",
            "ip ips config location flash:ipsdir",
            "ip ips name FLOODNET-IPS",
            "ip ips notify log",
            "ip ips signature-category", " category all", "  retired true",
            " exit", " category ios_ips basic", "  retired false", " exit", "exit",
        ])
        for serial in HQ_SERIAL:
            lines.extend([
                f"interface {serial}", " ip ips FLOODNET-IPS in", "exit",
            ])
    lines.append("end")
    return lines


def switch_config(hostname, vlans, access_ports, trunk=False):
    lines = [f"hostname {hostname}"]
    for vlan, label in vlans:
        lines.extend([f"vlan {vlan}", f" name {label}", "exit"])
    if trunk:
        lines.extend([
            "interface GigabitEthernet0/1", " switchport mode trunk",
            " switchport trunk allowed vlan 10,20,30", " no shutdown", "exit",
        ])
    for port, vlan in access_ports:
        lines.extend([
            f"interface {port}", " switchport mode access",
            f" switchport access vlan {vlan}", " spanning-tree portfast",
            " no shutdown", "exit",
        ])
    lines.append("end")
    return lines


def main():
    lab = Lab()

    hq_interfaces = [
        ("GigabitEthernet0/0", None, None, [" no ip address"]),
        ("GigabitEthernet0/0.10", "10.10.10.1", "255.255.255.0", [" encapsulation dot1Q 10"]),
        ("GigabitEthernet0/0.20", "10.10.20.1", "255.255.255.0", [" encapsulation dot1Q 20"]),
        ("GigabitEthernet0/0.30", "10.10.30.1", "255.255.255.0", [" encapsulation dot1Q 30"]),
    ]
    wan_networks = [
        ("10.255.0.1", "10.255.0.2"),
        ("10.255.0.5", "10.255.0.6"),
        ("10.255.0.9", "10.255.0.10"),
        ("10.255.0.13", "10.255.0.14"),
        ("10.255.0.17", "10.255.0.18"),
        ("10.255.0.21", "10.255.0.22"),
    ]
    for port, (hq_ip, _remote_ip) in zip(HQ_SERIAL, wan_networks):
        hq_interfaces.append((port, hq_ip, "255.255.255.252", []))

    hq_pools = [
        ("HQ-ADMIN", "10.10.10.0", "10.10.10.1"),
        ("HQ-OPERATIONS", "10.10.20.0", "10.10.20.1"),
        ("HQ-SERVERS", "10.10.30.0", "10.10.30.1"),
    ]
    hq = lab.add_device(
        model="2911", name="HQ-Router", x=850, y=70,
        ios_config=router_config("HQ-Router", hq_interfaces, hq_pools, enable_ips=True),
    )
    for slot in range(3):
        lab.install_module(hq, "HWIC-2T", slot=slot)

    lab.add_device(
        model="2960-24TT", name="HQ-Switch", x=850, y=250,
        ios_config=switch_config(
            "HQ-Switch", [(10, "ADMIN"), (20, "OPERATIONS"), (30, "SERVERS")],
            [("FastEthernet0/2", 10), ("FastEthernet0/3", 10),
             ("FastEthernet0/4", 20), ("FastEthernet0/5", 20),
             ("FastEthernet0/6", 30), ("FastEthernet0/7", 30)],
            trunk=True,
        ),
    )

    remote_routers = {}
    for name, x, y, vlan, network, gateway, _hq_wan in SITES:
        remote_ip = wan_networks[[s[0] for s in SITES].index(name)][1]
        interfaces = [
            ("GigabitEthernet0/0", gateway, "255.255.255.0", []),
            ("Serial0/0/0", remote_ip, "255.255.255.252", []),
        ]
        pools = [(name.upper(), network, gateway)]
        router_id = lab.add_device(
            model="2911", name=f"{name}-Router", x=x, y=y,
            ios_config=router_config(f"{name}-Router", interfaces, pools),
        )
        lab.install_module(router_id, "HWIC-2T", slot=0)
        remote_routers[name] = router_id

        lab.add_device(
            model="2960-24TT", name=f"{name}-Switch", x=x, y=y + 180,
            ios_config=switch_config(
                f"{name}-Switch", [(vlan, name.upper().replace("-", "_"))],
                [("FastEthernet0/1", vlan), ("FastEthernet0/2", vlan), ("FastEthernet0/3", vlan)],
            ),
        )

    for (name, *_), hq_port in zip(SITES, HQ_SERIAL):
        lab.link(
            hq, hq_port, remote_routers[name], "Serial0/0/0",
            kind="serial", dce=hq, dce_port=hq_port, clock=64000,
        )

    lab.link(hq, "GigabitEthernet0/0", "HQ-Switch", "GigabitEthernet0/1", kind="copper")
    for name, *_ in SITES:
        lab.link(
            remote_routers[name], "GigabitEthernet0/0",
            f"{name}-Switch", "FastEthernet0/1", kind="copper",
        )

    hq_clients = [
        ("HQ-ADMIN-PC01", 570, 10, 2), ("HQ-ADMIN-PC02", 670, 10, 3),
        ("HQ-OPS-PC01", 870, 20, 4), ("HQ-OPS-PC02", 970, 20, 5),
    ]
    for name, x, _vlan, switch_port in hq_clients:
        pc_id = lab.add_device(model="PC-PT", name=name, x=x, y=390)
        set_dhcp(lab, pc_id)
        lab.link(pc_id, "FastEthernet0", "HQ-Switch", f"FastEthernet0/{switch_port}", kind="copper")

    email = lab.add_device(
        model="Server-PT", name="HQ-EMAIL-SERVER", x=1150, y=390,
        pc_ip=("10.10.30.10", "255.255.255.0", "10.10.30.1"),
    )
    services = lab.add_device(
        model="Server-PT", name="HQ-SERVICES-SERVER", x=1300, y=390,
        pc_ip=("10.10.30.11", "255.255.255.0", "10.10.30.1"),
    )
    lab.link(email, "FastEthernet0", "HQ-Switch", "FastEthernet0/6", kind="copper")
    lab.link(services, "FastEthernet0", "HQ-Switch", "FastEthernet0/7", kind="copper")

    for name, x, y, *_ in SITES:
        for number in range(1, 3):
            pc_name = f"{name}-PC0{number}"
            pc_id = lab.add_device(
                model="PC-PT", name=pc_name,
                x=x - 40 + number * 80, y=y + 380,
            )
            set_dhcp(lab, pc_id)
            lab.link(
                pc_id, "FastEthernet0", f"{name}-Switch",
                f"FastEthernet0/{number + 1}", kind="copper",
            )

    links = lab.net.find("LINKS")
    link_count = len(links.findall("LINK"))
    if link_count != 31:
        raise RuntimeError(f"Expected 31 links, generated {link_count}")

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    lab.save(str(OUTPUT), fmt="pkt")
    print("FloodNet configured topology generated.")
    print("Routers: 7 | Switches: 7 | PCs: 16 | Servers: 2 | Links: 31")
    print(f"Output: {OUTPUT}")
    print("Complete the Packet Tracer IOS IPS flash-directory/license steps in docs/IPS_SETUP.md.")


if __name__ == "__main__":
    main()
