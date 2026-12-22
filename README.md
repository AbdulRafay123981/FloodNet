# FloodNet
Regional Flood Monitoring and Emergency Communication Network# FloodNet
### Regional Flood Monitoring and Emergency Communication Network

FloodNet is a simulated regional network designed to connect flood monitoring stations, rescue centres, hospitals, and relief centres through a centralized emergency communication network.

The project is being developed using **Cisco Packet Tracer** and **Python**.

## Current Project Status

- [x] Physical network topology
- [ ] IP addressing and subnet configuration
- [ ] VLAN configuration
- [ ] Dynamic routing (EIGRP)
- [ ] DHCP configuration
- [ ] Centralized email communication
- [ ] Network testing and verification

## Project Structure

```text
FloodNet/
├── network/
│   └── FloodNet_Connected_Base.pkt
├── scripts/
│   └── build_floodnet_network.py
├── README.md
└── .gitignore
```

## Technologies

- Cisco Packet Tracer
- Python
- pkt-core
- EIGRP
- VLANs
- DHCP

## Network Overview

The network consists of a central headquarters connected to six remote sites:

1. Flood Monitoring Station A
2. Flood Monitoring Station B
3. Rescue Centre A
4. Rescue Centre B
5. Hospital / Relief Centre A
6. Hospital / Relief Centre B

The headquarters acts as the central communication hub for the remote locations.

## Getting Started

Open `network/FloodNet_Connected_Base.pkt` in Cisco Packet Tracer to view the current physical topology.

The topology-generation script is located in `scripts/build_floodnet_network.py`.

## Development

This project is being developed collaboratively as part of a Computer Networks course project.
