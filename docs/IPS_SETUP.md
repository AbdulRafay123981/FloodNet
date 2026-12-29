# FloodNet IPS setup in Cisco Packet Tracer

## Packet Tracer limitation and implementation choice

Packet Tracer's standard IPS lab implements IPS as **Cisco IOS IPS on a supported router**. It does not provide a general standalone `IPS-PT` appliance that can be added as an ordinary network node in this topology. This FloodNet build therefore uses the HQ 2911 as the IPS inspection point for traffic arriving from the six remote sites. This is the Packet Tracer-supported IOS IPS approach described in Cisco Networking Academy's Packet Tracer IPS lab.

## Complete the Packet Tracer-specific steps

1. Open `network/FloodNet_Configured.pkt` in Cisco Packet Tracer.
2. Open `HQ-Router` and use its CLI. Run `show version` to check the technology-package license.
3. If the security package is not enabled and the Packet Tracer IOS image supports it, enable the Security Technology package with the model-appropriate command shown by that image (for a 1900-series example: `license boot module c1900 technology-package securityk9`). Accept the license agreement, save the configuration, and reload if required.
4. In privileged EXEC mode, create the IPS working directory: `mkdir ipsdir`.
5. Confirm the configuration includes `ip ips config location flash:ipsdir`, `ip ips name FLOODNET-IPS`, and the IOS IPS signature-category settings. The builder applies the rule inbound to the six HQ serial WAN interfaces.
6. Enable the SYSLOG service on `HQ-SERVICES-SERVER` in Packet Tracer (Services tab). Confirm its IP is `10.10.30.11/24` and gateway is `10.10.30.1`.
7. Verify with `show ip ips all`, `show ip ips interfaces`, and inspect the server's SYSLOG service for events.

Packet Tracer IOS feature support varies by version and router image. If the security license or IPS commands are not accepted, do not assume IPS is active. Record the unsupported command and check the installed Packet Tracer version/device image.

## Useful checks

```text
show version
show ip ips all
show ip ips interfaces
show logging
show running-config | section ip ips
```

The generated configuration is a starting point. Confirm that the IPS engine initializes and logs events in your actual Packet Tracer version before treating the feature as operational.
