from pathlib import Path
import json
from pkt_core.builder.lab import Lab

ENABLE_BACKUP_LINK = True  # Backup link Monitoring-A <-> Monitoring-B enabled

EMAIL_SERVER_IP = "192.168.12.10"
DNS_DOMAIN = "floodnet.local"

lab = Lab()

# ==========================================
# 1. HEADQUARTERS
# ==========================================

hq = lab.add_device(model="2911", name="HQ-Router", x=850, y=70)
for slot in range(3):
    lab.install_module(hq, "HWIC-2T", slot=slot)

lab.add_device(model="2960-24TT", name="HQ-Switch", x=850, y=250)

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
    router = lab.add_device(model="2911", name=f"{name}-Router", x=x, y=y)
    lab.install_module(router, "HWIC-2T", slot=0)
    lab.add_device(model="2960-24TT", name=f"{name}-Switch", x=x, y=y + 180)
    remote_routers[name] = router

# ==========================================
# 3. SERIAL WAN CONNECTIONS
# ==========================================

hq_serial_ports = [
    "Serial0/0/0",
    "Serial0/0/1",
    "Serial0/1/0",
    "Serial0/1/1",
    "Serial0/2/0",
    "Serial0/2/1",
]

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

if ENABLE_BACKUP_LINK:
    lab.link(
        remote_routers["Monitoring-A"],
        "Serial0/0/1",
        remote_routers["Monitoring-B"],
        "Serial0/0/1",
        kind="serial",
        dce=remote_routers["Monitoring-A"],
        dce_port="Serial0/0/1",
        clock=64000,
    )

# ==========================================
# 4. CORRECT SERIAL PORT METADATA
# ==========================================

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

for name, router_id in remote_routers.items():
    element = lab._els[router_id]
    serial_ports = [
        p for p in element.iter("PORT") if p.findtext("TYPE") == "eSmartSerial"
    ]
    serial_ports[0].find("POWER").text = "true"
    serial_ports[0].find("CLOCKRATE").text = "0"
    serial_ports[0].find("CLOCKRATEFLAG").text = "true"

    if ENABLE_BACKUP_LINK and name in ("Monitoring-A", "Monitoring-B") and len(serial_ports) > 1:
        serial_ports[1].find("POWER").text = "true"
        serial_ports[1].find("CLOCKRATE").text = "64000" if name == "Monitoring-A" else "0"
        serial_ports[1].find("CLOCKRATEFLAG").text = "true"

# ==========================================
# 5. ETHERNET LAN CONNECTIONS
# ==========================================

lab.link(hq, "GigabitEthernet0/0", "HQ-Switch", "GigabitEthernet0/1", kind="copper")

for name, _, _ in sites:
    lab.link(
        remote_routers[name],
        "GigabitEthernet0/0",
        f"{name}-Switch",
        "FastEthernet0/1",
        kind="copper",
    )

# ==========================================
# 6. END DEVICES (32 TOTAL PER PROPOSAL)
# ==========================================

hq_endpoints = [
    ("HQ-ADMIN-PC01", "PC-PT", 520, 390, 2, 10),
    ("HQ-ADMIN-PC02", "PC-PT", 610, 390, 3, 10),
    ("HQ-ADMIN-PC03", "PC-PT", 700, 390, 4, 10),
    ("HQ-OPS-PC01", "PC-PT", 790, 390, 5, 11),
    ("HQ-OPS-PC02", "PC-PT", 880, 390, 6, 11),
    ("HQ-OPS-PC03", "PC-PT", 970, 390, 7, 11),
    ("HQ-OPS-PC04", "PC-PT", 1060, 390, 8, 11),
    ("HQ-EMAIL-SERVER", "Server-PT", 1200, 390, 9, 12),
]

for name, model, x, y, switch_port, vlan_id in hq_endpoints:
    lab.add_device(model=model, name=name, x=x, y=y)
    lab.link(
        name,
        "FastEthernet0",
        "HQ-Switch",
        f"FastEthernet0/{switch_port}",
        kind="copper",
    )

for name, x, y in sites:
    for number in range(1, 5):
        pc_name = f"{name}-PC0{number}"
        pc_x = x - 120 + ((number - 1) * 80)
        lab.add_device(model="PC-PT", name=pc_name, x=pc_x, y=y + 380)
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
expected_links = 46 if ENABLE_BACKUP_LINK else 45
if link_count != expected_links:
    raise RuntimeError(f"Expected {expected_links} links, generated {link_count}")

output_dir = Path(__file__).resolve().parent.parent / "network"
output_dir.mkdir(parents=True, exist_ok=True)
output_path = output_dir / "FloodNet_Connected_Base.pkt"
lab.save(str(output_path), fmt="pkt")

# Export companion manifest for config injection / Packet Tracer automation
manifest = {
    "email_server_ip": EMAIL_SERVER_IP,
    "dns_domain": DNS_DOMAIN,
    "dns_records": [
        {"name": f"mail.{DNS_DOMAIN}", "ip": EMAIL_SERVER_IP},
        {"name": f"portal.{DNS_DOMAIN}", "ip": EMAIL_SERVER_IP},
    ],
    "backup_link_enabled": ENABLE_BACKUP_LINK,
    "backup_link": {"subnet": "10.0.0.24/30", "monitoring_a": "10.0.0.25", "monitoring_b": "10.0.0.26"},
    "config_dir": "configs/",
}
(output_dir / "floodnet_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
print(f"Saved {output_path} ({link_count} links) and floodnet_manifest.json")
