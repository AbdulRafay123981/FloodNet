from pathlib import Path

from pkt_core.builder.lab import Lab


# Network configuration used by the original topology below.
HQ_SERIAL_PORTS = [
    "Serial0/0/0", "Serial0/0/1", "Serial0/1/0",
    "Serial0/1/1", "Serial0/2/0", "Serial0/2/1",
]
WAN_LINKS = [
    ("10.255.0.1", "10.255.0.2"),
    ("10.255.0.5", "10.255.0.6"),
    ("10.255.0.9", "10.255.0.10"),
    ("10.255.0.13", "10.255.0.14"),
    ("10.255.0.17", "10.255.0.18"),
    ("10.255.0.21", "10.255.0.22"),
]
SITE_NETWORKS = {
    "Monitoring-A": (110, "10.20.10.0", "10.20.10.1"),
    "Monitoring-B": (120, "10.20.20.0", "10.20.20.1"),
    "Rescue-A": (130, "10.20.30.0", "10.20.30.1"),
    "Rescue-B": (140, "10.20.40.0", "10.20.40.1"),
    "Hospital-A": (150, "10.20.50.0", "10.20.50.1"),
    "Hospital-B": (160, "10.20.60.0", "10.20.60.1"),
}


def make_router_config(hostname, interfaces, pools, enable_ips=False):
    commands = [
        "version 15.1", f"hostname {hostname}", "no ip domain-lookup",
        "service timestamps log datetime msec",
        "router eigrp 100", " no auto-summary",
        " network 10.0.0.0 0.255.255.255",
    ]
    for interface, ip, mask, extras in interfaces:
        commands.append(f"interface {interface}")
        if ip:
            commands.append(f" ip address {ip} {mask}")
        commands.extend(extras)
        commands.extend([" no shutdown", "exit"])
    for pool, network, gateway in pools:
        commands.extend([
            f"ip dhcp excluded-address {gateway} {gateway}",
            f"ip dhcp pool {pool}", f" network {network} 255.255.255.0",
            f" default-router {gateway}", " dns-server 10.10.30.11", "exit",
        ])
    if enable_ips:
        commands.extend([
            "logging host 10.10.30.11",
            "ip ips config location flash:ipsdir",
            "ip ips name FLOODNET-IPS",
            "ip ips notify log",
            "ip ips signature-category",
            " category all", "  retired true", " exit",
            " category ios_ips basic", "  retired false", " exit",
            "exit",
        ])
        for serial_port in HQ_SERIAL_PORTS:
            commands.extend([
                f"interface {serial_port}",
                " ip ips FLOODNET-IPS in",
                "exit",
            ])
    commands.append("end")
    return commands


def make_switch_config(hostname, vlans, access_ports, trunk=False):
    commands = [f"hostname {hostname}"]
    for vlan_id, vlan_name in vlans:
        commands.extend([f"vlan {vlan_id}", f" name {vlan_name}", "exit"])
    if trunk:
        commands.extend([
            "interface GigabitEthernet0/1",
            " switchport mode trunk",
            " switchport trunk allowed vlan 10,20,30",
            " no shutdown", "exit",
        ])
    for port_name, vlan_id in access_ports:
        commands.extend([
            f"interface {port_name}",
            " switchport mode access",
            f" switchport access vlan {vlan_id}",
            " spanning-tree portfast",
            " no shutdown", "exit",
        ])
    commands.append("end")
    return commands


def enable_dhcp_on_pc(device_id):
    port = lab._els[device_id].find(".//PORT")
    if port is None:
        raise RuntimeError("PC network port was not found")
    flag = port.find("PORT_DHCP_ENABLE")
    if flag is None:
        from xml.etree import ElementTree as ET
        flag = ET.SubElement(port, "PORT_DHCP_ENABLE")
    flag.text = "true"


lab = Lab()

# ==========================================
# 1. HEADQUARTERS
# ==========================================

hq_interfaces = [
    ("GigabitEthernet0/0", None, None, [" no ip address"]),
    ("GigabitEthernet0/0.10", "10.10.10.1", "255.255.255.0", [" encapsulation dot1Q 10"]),
    ("GigabitEthernet0/0.20", "10.10.20.1", "255.255.255.0", [" encapsulation dot1Q 20"]),
    ("GigabitEthernet0/0.30", "10.10.30.1", "255.255.255.0", [" encapsulation dot1Q 30"]),
]
for port_name, (hq_ip, _) in zip(HQ_SERIAL_PORTS, WAN_LINKS):
    hq_interfaces.append((port_name, hq_ip, "255.255.255.252", []))
hq_pools = [
    ("HQ-ADMIN", "10.10.10.0", "10.10.10.1"),
    ("HQ-OPERATIONS", "10.10.20.0", "10.10.20.1"),
    ("HQ-SERVERS", "10.10.30.0", "10.10.30.1"),
]
hq = lab.add_device(
    model="2911", name="HQ-Router", x=850, y=70,
    ios_config=make_router_config("HQ-Router", hq_interfaces, hq_pools, enable_ips=True),
)

for slot in range(3):
    lab.install_module(hq, "HWIC-2T", slot=slot)

lab.add_device(
    model="2960-24TT", name="HQ-Switch", x=850, y=250,
    ios_config=make_switch_config(
        "HQ-Switch", [(10, "ADMIN"), (20, "OPERATIONS"), (30, "SERVERS")],
        [("FastEthernet0/2", 10), ("FastEthernet0/3", 10),
         ("FastEthernet0/4", 20), ("FastEthernet0/5", 20),
         ("FastEthernet0/6", 30), ("FastEthernet0/7", 30)],
        trunk=True,
    ),
)

# ==========================================
# 2. REMOTE SITES
# ==========================================

sites = [
    ("Monitoring-A", 100, 550),
    ("Monitoring-B", 400, 550),
    ("Rescue-A", 700, 550),
    ("Rescue-B", 1000, 550),
    ("Hospital-A", 1300, 550),
    ("Hospital-B", 1600, 550),
]

remote_routers = {}

for name, x, y in sites:
    vlan_id, lan_network, gateway = SITE_NETWORKS[name]
    remote_ip = WAN_LINKS[[site[0] for site in sites].index(name)][1]
    remote_interfaces = [
        ("GigabitEthernet0/0", gateway, "255.255.255.0", []),
        ("Serial0/0/0", remote_ip, "255.255.255.252", []),
    ]
    router = lab.add_device(
        model="2911", name=f"{name}-Router", x=x, y=y,
        ios_config=make_router_config(
            f"{name}-Router", remote_interfaces,
            [(name.upper(), lan_network, gateway)],
        ),
    )

    lab.install_module(router, "HWIC-2T", slot=0)

    lab.add_device(
        model="2960-24TT", name=f"{name}-Switch", x=x, y=y + 180,
        ios_config=make_switch_config(
            f"{name}-Switch", [(vlan_id, name.upper().replace("-", "_"))],
            [("FastEthernet0/1", vlan_id),
             ("FastEthernet0/2", vlan_id), ("FastEthernet0/3", vlan_id)],
        ),
    )

    remote_routers[name] = router


# ==========================================
# 3. SERIAL WAN CONNECTIONS
# ==========================================

# Three HWIC-2T modules provide two serial
# interfaces each. This is the expected order.
hq_serial_ports = HQ_SERIAL_PORTS

for (name, _, _), hq_port in zip(sites, hq_serial_ports):
    lab.link(
        hq,
        hq_port,
        remote_routers[name],
        "Serial0/0/0",
        kind="serial",
        dce=hq,
        dce_port=hq_port,
        clock=64000,
    )

# ==========================================
# 4. CORRECT SERIAL PORT METADATA
# ==========================================

# pkt-core currently selects serial XML ports
# using only the final number of the interface.
# Correct the metadata after creating the cables.

hq_element = lab._els[hq]

hq_serial_xml = [
    p for p in hq_element.iter("PORT") if p.findtext("TYPE") == "eSmartSerial"
]

if len(hq_serial_xml) != 6:
    raise RuntimeError(f"Expected 6 HQ serial ports, found {len(hq_serial_xml)}")

for port in hq_serial_xml:
    port.find("POWER").text = "true"
    port.find("CLOCKRATE").text = "64000"
    port.find("CLOCKRATEFLAG").text = "true"

# Each remote router uses its first serial port.
for router_id in remote_routers.values():
    element = lab._els[router_id]

    serial_ports = [
        p for p in element.iter("PORT") if p.findtext("TYPE") == "eSmartSerial"
    ]

    serial_ports[0].find("POWER").text = "true"
    serial_ports[0].find("CLOCKRATE").text = "0"
    serial_ports[0].find("CLOCKRATEFLAG").text = "true"

# ==========================================
# 5. ETHERNET LAN CONNECTIONS
# ==========================================

# HQ router to HQ switch
lab.link(hq, "GigabitEthernet0/0", "HQ-Switch", "GigabitEthernet0/1", kind="copper")

# Remote routers to their respective switches
for name, _, _ in sites:
    lab.link(
        remote_routers[name],
        "GigabitEthernet0/0",
        f"{name}-Switch",
        "FastEthernet0/1",
        kind="copper",
    )


# ==========================================
# 6. END DEVICES
# ==========================================

# HQ department workstations
hq_endpoints = [
    ("HQ-ADMIN-PC01", "PC-PT", 570, 390, 2),
    ("HQ-ADMIN-PC02", "PC-PT", 670, 390, 3),
    ("HQ-OPS-PC01", "PC-PT", 870, 390, 4),
    ("HQ-OPS-PC02", "PC-PT", 970, 390, 5),
    ("HQ-EMAIL-SERVER", "Server-PT", 1150, 390, 6),
    ("HQ-SERVICES-SERVER", "Server-PT", 1300, 390, 7),
]
for name, model, x, y, switch_port in hq_endpoints:
    if model == "Server-PT":
        address = "10.10.30.10" if name == "HQ-EMAIL-SERVER" else "10.10.30.11"
        device_id = lab.add_device(
            model=model, name=name, x=x, y=y,
            pc_ip=(address, "255.255.255.0", "10.10.30.1"),
        )
    else:
        device_id = lab.add_device(model=model, name=name, x=x, y=y)
        enable_dhcp_on_pc(device_id)

    lab.link(
        name,
        "FastEthernet0",
        "HQ-Switch",
        f"FastEthernet0/{switch_port}",
        kind="copper",
    )

# Remote site workstations
for name, x, y in sites:
    for number in range(1, 3):
        pc_name = f"{name}-PC0{number}"

        pc_id = lab.add_device(model="PC-PT", name=pc_name, x=x - 40 + (number * 80), y=y + 380)
        enable_dhcp_on_pc(pc_id)

        lab.link(
            pc_name,
            "FastEthernet0",
            f"{name}-Switch",
            f"FastEthernet0/{number + 1}",
            kind="copper",
        )

# ==========================================
# 7. VALIDATE AND SAVE
# ==========================================

links = lab.net.find("LINKS")
link_count = len(links.findall("LINK"))

if link_count != 31:
    raise RuntimeError(f"Expected 31 links, generated {link_count}")

output_path = (
    Path(__file__).resolve().parent.parent
    / "network"
    / "FloodNet_Connected_Base.pkt"
)
output_path.parent.mkdir(parents=True, exist_ok=True)

lab.save(str(output_path), fmt="pkt")

print("\nFloodNet complete physical topology generated!")
print("Routers: 7")
print("Switches: 7")
print("PCs: 16")
print("Servers: 2")
print("Serial WAN links: 6")
print("Ethernet LAN links: 25")
print(f"Total connections: {link_count}")
print(f"File: {output_path}")
