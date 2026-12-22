from pathlib import Path

from pkt_core.builder.lab import Lab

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

# Three HWIC-2T modules provide two serial
# interfaces each. This is the expected order.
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
    lab.add_device(model=model, name=name, x=x, y=y)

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

        lab.add_device(model="PC-PT", name=pc_name, x=x - 40 + (number * 80), y=y + 380)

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
