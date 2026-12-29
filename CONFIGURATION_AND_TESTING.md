# FloodNet Configuration and Testing Guide

This guide is based on the topology, addressing register, router/switch configuration files, and project notes in the `Modified_AA` branch.

## Important status note

The `.pkt` file contains the generated physical topology. The `.cfg` files are IOS configuration templates; the `pkt_core` builder used by `scripts/build_floodnet.py` creates the topology and does **not** inject IOS startup configurations into Packet Tracer devices. Therefore, open the Packet Tracer file and paste the matching configuration into each router and switch before running the tests below.

The server's Email, DNS, and HTTP services are configured through the Packet Tracer Server GUI, not by the router/switch IOS files. The tests are not considered passed until they have been run in Packet Tracer.

## 1. Files

- `network/FloodNet_Connected_Base.pkt` — physical topology.
- `scripts/build_floodnet.py` — topology-generation source.
- `addressing_register.csv` — LAN and WAN addressing plan.
- `configs/*-Router.cfg` — router CLI configuration templates.
- `configs/*-Switch.cfg` — switch CLI configuration templates.

## 2. Apply the device configurations

1. Open `network/FloodNet_Connected_Base.pkt` in Cisco Packet Tracer.
2. For each router, open **CLI**, press Enter, and paste the matching router file from `configs/`. Apply:
   - `HQ-Router.cfg`
   - `Monitoring-A-Router.cfg`
   - `Monitoring-B-Router.cfg`
   - `Rescue-A-Router.cfg`
   - `Rescue-B-Router.cfg`
   - `Hospital-A-Router.cfg`
   - `Hospital-B-Router.cfg`
3. For each switch, open **CLI** and paste its matching switch file:
   - `HQ-Switch.cfg`
   - `Monitoring-A-Switch.cfg`
   - `Monitoring-B-Switch.cfg`
   - `Rescue-A-Switch.cfg`
   - `Rescue-B-Switch.cfg`
   - `Hospital-A-Switch.cfg`
   - `Hospital-B-Switch.cfg`
4. Wait for interfaces and routing adjacencies to settle.
5. Save the Packet Tracer project.

If a device rejects a command, stop and note the device name and exact error. Do not assume the remaining configuration was accepted.

## 3. Configure the HQ server

Select `HQ-EMAIL-SERVER` → **Desktop** → **IP Configuration** and set:

- IP address: `192.168.12.10`
- Subnet mask: `255.255.255.0`
- Default gateway: `192.168.12.1`
- DNS server: `192.168.12.10`

Then open **Services**:

### DNS
- Turn DNS **On**.
- Add `mail.floodnet.local` → `192.168.12.10`.
- Add `portal.floodnet.local` → `192.168.12.10`.

### HTTP
- Turn HTTP **On**.
- Edit the default page to a simple FloodNet status / flood-warning information page, then save it.

### Email
- Turn Email **On**.
- Set the domain to `floodnet.local`.
- Create these user accounts: `hq-ops`, `monitoring-a`, `monitoring-b`, `rescue-a`, `rescue-b`, `hospital-a`, `hospital-b`.
- Set a separate password for each mailbox and record them securely for the project team. Do not put mailbox passwords in this repository.

## 4. Configure endpoint PCs

On every PC: **Desktop** → **IP Configuration** → select **DHCP**.

Expected LAN networks and default gateways:

| Site / endpoint group | PCs | Network | Default gateway | Expected DHCP client range |
|---|---:|---|---|---|
| HQ Administration (VLAN 10) | 3 | 192.168.10.0/24 | 192.168.10.1 | 192.168.10.11–192.168.10.254 |
| HQ Emergency Operations (VLAN 11) | 4 | 192.168.11.0/24 | 192.168.11.1 | 192.168.11.11–192.168.11.254 |
| Monitoring-A | 4 | 192.168.20.0/24 | 192.168.20.1 | 192.168.20.11–192.168.20.254 |
| Monitoring-B | 4 | 192.168.30.0/24 | 192.168.30.1 | 192.168.30.11–192.168.30.254 |
| Rescue-A | 4 | 192.168.40.0/24 | 192.168.40.1 | 192.168.40.11–192.168.40.254 |
| Rescue-B | 4 | 192.168.50.0/24 | 192.168.50.1 | 192.168.50.11–192.168.50.254 |
| Hospital-A | 4 | 192.168.60.0/24 | 192.168.60.1 | 192.168.60.11–192.168.60.254 |
| Hospital-B | 4 | 192.168.70.0/24 | 192.168.70.1 | 192.168.70.11–192.168.70.254 |

There are 31 DHCP clients in the design (7 HQ PCs and 24 remote PCs). The HQ server is not a DHCP client: keep its static address `192.168.12.10/24`, gateway `192.168.12.1`, and DNS `192.168.12.10`. VLAN 12 is reserved for the central server in this design; no DHCP pool is defined for it.

If a PC displays an address beginning with `169.254`, it did not receive a DHCP lease. Check the local router interface, switch port/VLAN, DHCP pool, and trunk where applicable.

## 5. Router and switch checks

Run these from the router CLI in privileged EXEC mode:

```text
show ip interface brief
show ip route
show ip eigrp neighbors
show ip protocols
```

Expected checks:

- Used LAN and serial interfaces should show `up` / `up`.
- HQ should form EIGRP adjacencies with the six directly connected remote routers.
- Monitoring-A and Monitoring-B should each have an EIGRP neighbor on the HQ link and on the inter-site backup link.
- The routing table should contain the remote LAN networks (192.168.20.0/24 through 192.168.70.0/24) and the HQ networks.
- A route learned by EIGRP is marked with `D` in the routing table.

Run these from each switch:

```text
show vlan brief
show interfaces trunk
```

Expected checks:

- HQ switch has VLANs 10, 11, and 12.
- HQ PC ports Fa0/2–Fa0/4 are in VLAN 10; Fa0/5–Fa0/8 are in VLAN 11; Fa0/9 is in VLAN 12.
- HQ Gi0/1 is a trunk allowing VLANs 10, 11, and 12.
- Remote switch ports Fa0/2–Fa0/5 are access ports for the four site PCs; Fa0/1 connects to the site router.

### HQ serial interface mapping

The Packet Tracer HQ router shown in the user's CLI screenshot exposes these six serial interfaces. The updated `configs/HQ-Router.cfg` uses this mapping:

| HQ interface | HQ address | Remote peer address | Site |
|---|---|---|---|
| Serial0/0/0 | 10.0.0.1/30 | 10.0.0.2 | Monitoring-A |
| Serial0/0/1 | 10.0.0.5/30 | 10.0.0.6 | Monitoring-B |
| Serial1/0/0 | 10.0.0.9/30 | 10.0.0.10 | Rescue-A |
| Serial1/0/1 | 10.0.0.13/30 | 10.0.0.14 | Rescue-B |
| Serial2/0/0 | 10.0.0.17/30 | 10.0.0.18 | Hospital-A |
| Serial2/0/1 | 10.0.0.21/30 | 10.0.0.22 | Hospital-B |

Use the exact interface names displayed by `show ip interface brief` on the device. The HQ serial addresses must be unique; do not assign `10.0.0.1` to more than one interface.

## 6. End-to-end tests

Run these tests from a PC command prompt. Replace example client addresses with the actual addresses shown by `ipconfig`.

| Test | Action | Expected result |
|---|---|---|
| DHCP | Run `ipconfig /all` | Client receives an address in its site's subnet, correct gateway, and DNS `192.168.12.10`. |
| Local gateway | Ping that PC's own default gateway | Replies received. Repeat at each site. |
| HQ server | `ping 192.168.12.10` from a remote PC | Replies received. |
| Remote-to-remote routing | Ping a PC address at another site | Replies received after EIGRP converges. |
| DNS + web | Open the PC Web Browser and visit `http://portal.floodnet.local` | FloodNet HTTP page loads. |
| Email | Configure a Packet Tracer email client with a created mailbox and send a test message to another created mailbox | Message is received by the destination mailbox. |

## 7. Backup-link failover test

Do this only after normal routing and cross-site pings work.

1. On HQ-Router, record the route to Monitoring-A's LAN (`192.168.20.0/24`) using `show ip route 192.168.20.0`.
2. On HQ-Router, enter configuration mode and temporarily disable the direct Monitoring-A serial interface:

```text
configure terminal
interface Serial0/0/0
shutdown
end
```

3. Wait for EIGRP to reconverge. On HQ-Router, run:

```text
show ip eigrp neighbors
show ip route 192.168.20.0
```

4. From a PC at another site, ping a Monitoring-A PC. The route should now be reachable through Monitoring-B over the inter-site backup link, assuming both backup serial interfaces and EIGRP adjacency are operational.
5. Restore the direct link:

```text
configure terminal
interface Serial0/0/0
no shutdown
end
```

6. Wait for routing to reconverge and verify the direct route returns.

If the failover test fails, capture the HQ and both Monitoring routers' `show ip interface brief`, `show ip eigrp neighbors`, and `show ip route` output. Restore the interface after the test.

## 8. Record results

Use a simple table in your project report with columns: Test ID, Device/PC, Command or action, Expected result, Actual result, Pass/Fail, and screenshot evidence.

Do not mark a test as passed based only on the configuration file existing. Record the actual Packet Tracer result and attach screenshots.
