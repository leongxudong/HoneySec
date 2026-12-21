# Deployment and operations

## Start with an isolated local lab

Use a dedicated Linux VM with a supported Docker Engine 28+ and Compose v2. Check Docker daemon access first. Never give an untrusted user Docker daemon access. The default host ports (2121, 2222, 8080 and 8088) must be unused. If startup fails, `docker compose ps --all` identifies the failing service; a failed setup is not evidence of a working honeypot.

## Optional isolated LAN exposure

Only on a network you own or have explicit authorisation to monitor:

1. Create a dedicated decoy VM and restrictive firewall/VLAN. Permit only the intended source segments to reach the decoy ports. Block outbound connections except explicitly authorised management. Do not permit access to production systems, credentials or shared data. Check firewall behavior with actual connectivity tests; Docker's port publication can bypass simplistic host firewall rules.
2. Copy the example below into the project's .env file and replace the placeholder with the exact private IPv4 address assigned to the decoy VM. Never use an all-interface binding or public IP. Keep the dashboard bound to loopback. Do not use router port-forwarding or Internet-facing exposure.
3. Run the same setup command and verify actual reachability from an authorised test workstation and that unauthorised segments cannot connect.
4. Record consent, target addresses, timestamps and retention policy before monitoring anyone else's network.

```dotenv
HONEYSEC_SENSOR_BIND=127.0.0.1
HONEYSEC_FTP_PORT=2121
HONEYSEC_SSH_PORT=2222
HONEYSEC_HTTP_PORT=8080
```

The file above is the safe default; adjust only the sensor IP and any necessary unused host ports. The self-test stays on the isolated Compose network. CI does not validate arbitrary LAN configurations or custom host firewalls. A Docker Desktop virtual network may introduce additional isolation/NAT behavior. Avoid port conflicts with real services.

## Data handling

The fixed-destination ingress forwards only to the configured decoys/dashboard. It shares short-lived source-endpoint metadata (not payloads) with the sensor; a failed mapping falls back to the directly observed peer. The gateway itself is not internal-only, so retain the dedicated VM and firewall. Events identify observed connection endpoints, not necessarily the original caller (NAT, proxies and shared addresses can obscure attribution). IP addresses can be personal data in context. Restrict access to the dashboard and volume; configure local retention and legal/organisational approvals. Do not collect real credentials as test input. The event handler only retains allowlisted fields; this is not a guarantee that no transient data exists in memory or diagnostic streams. The sensor's Docker log driver is disabled intentionally. The rotating event file is bounded by bytes, not days. Backups, SIEM copies, and exported evidence require separate retention rules.

## Operational response

Treat a decoy interaction as an investigation lead:
- Confirm the source is not approved monitoring, backup, vulnerability scanning or your own test.
- Correlate with firewall, identity and endpoint telemetry.
- Escalate confirmed suspicious activity through your response process. Do not automatically block or retaliate based solely on one event.

If health fails, review container status and published ports. Do not enable raw sensor logging in production; troubleshoot with disposable synthetic data in an isolated lab. Inspect upstream release notes and update pinned versions only after CI passes. Docker base images and some transitive dependencies are not fully digest-locked.
