# FloodNet
### Regional Flood Monitoring and Emergency Communication Network

FloodNet is a simulated regional network designed to connect flood monitoring stations, rescue centres, hospitals, and relief centres through a centralized emergency communication network.

The project is developed using **Cisco Packet Tracer** and **Python**.

## Project contents

- `network/FloodNet_Connected_Base.pkt` — generated physical topology.
- `scripts/build_floodnet.py` — topology-generation script.
- `addressing_register.csv` — IP addressing plan.
- `configs/` — router and switch IOS configuration templates.
- `README_CONFIGS.md` — configuration injection notes.
- `CONFIGURATION_AND_TESTING.md` — step-by-step setup and test plan.

## Network overview

The network has a central headquarters connected to six remote sites:

1. Monitoring-A
2. Monitoring-B
3. Rescue-A
4. Rescue-B
5. Hospital-A
6. Hospital-B

The topology-generation script enables the Monitoring-A ↔ Monitoring-B backup serial link. It creates the physical Packet Tracer topology; it does not inject IOS configurations into the devices.

## Configuration status

- [x] Physical topology generation source
- [x] IP addressing plan
- [x] Router configuration templates (DHCP and EIGRP)
- [x] Switch configuration templates (HQ VLANs and trunks)
- [x] Backup WAN link represented in the topology and addressing plan
- [ ] IOS templates pasted into devices in Packet Tracer
- [ ] HQ server Email, DNS, and HTTP services configured in Packet Tracer
- [ ] End-to-end and backup-link failover tests run and evidenced

## Getting started

Open `network/FloodNet_Connected_Base.pkt` in Cisco Packet Tracer. Then follow **[CONFIGURATION_AND_TESTING.md](CONFIGURATION_AND_TESTING.md)** in order.

**Important:** The presence of the configuration templates does not prove the Packet Tracer simulation is working. Complete the GUI/CLI setup and record the actual test results before reporting the network as verified.
