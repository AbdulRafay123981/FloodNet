# FloodNet IOS IPS setup in Packet Tracer

## Why IPS is configured on the HQ router

Cisco Packet Tracer's IOS IPS lab workflow enables IPS on an IOS router and applies an IPS rule to router interfaces. For this FloodNet topology, the HQ 2911 is the inspection point for traffic arriving from the six remote sites. No unsupported standalone appliance is inserted into the topology.

## Complete the Packet Tracer-specific steps

1. Open `network/FloodNet_Configured.pkt` in Cisco Packet Tracer.
2. Open `HQ-Router` and use its CLI. Check the available security technology package with `show version`.
3. If the Packet Tracer router image offers the security package, enable the appropriate `securityk9` technology package for the 2911 model using the syntax shown by that Packet Tracer IOS image. Accept the license prompt if shown, save, and reload if required.
4. In privileged EXEC mode, create the IPS working directory with `mkdir ipsdir`.
5. Confirm `ip ips config location flash:ipsdir` is present in the running configuration. The Python builder writes the IPS rule and attaches it inbound to the six serial WAN interfaces.
6. Enable the SYSLOG service on `HQ-SERVICES-SERVER` in Packet Tracer (Services tab). Confirm its IP is `10.10.30.11/24` and gateway is `10.10.30.1`.
7. Verify with `show ip ips all` and inspect the server's SYSLOG service for events.

Packet Tracer IOS feature support varies by version and router image. If the security license or IPS commands are not accepted by the selected 2911 image, do not assume IPS is active. Record the unsupported command and check the installed Packet Tracer version/device image.

## Useful checks

```text
show version
show ip ips all
show ip ips interfaces
show logging
show running-config | section ip ips
```

The generated configuration is a starting point. Confirm the IPS engine initializes and logs events in the actual Packet Tracer version before treating the feature as operational.
