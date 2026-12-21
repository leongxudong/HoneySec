# HoneySec

**A small, self-hosted honeypot for security teams that need operational alerts, not another complex security platform.**

[![HoneySec validation](https://github.com/leongxudong/HoneySec/actions/workflows/ci.yml/badge.svg)](https://github.com/leongxudong/HoneySec/actions/workflows/ci.yml)

HoneySec packages [Thinkst OpenCanary](https://github.com/thinkst/opencanary) v0.9.10 with a local dashboard, privacy-minimized events, container isolation and a repeatable protocol-level self-test. The core software requires no subscription, API key, cloud account, or paid service. A host, Docker runtime and maintenance are still needed.

## Quick start

**Requirements:** Docker Engine 28+ with Docker Compose v2 and Linux containers; an available Linux host or dedicated VM is recommended. Docker Desktop is optional (its own licensing terms apply). Internet access is needed during image building to retrieve the upstream dependencies; no external account is required.

After cloning or downloading this repository, run **one setup command** from the project directory:

```bash
bash setup.sh
```

For Windows PowerShell with Docker Desktop running Linux containers:

```powershell
.\setup.ps1
```

Both scripts build the services, wait for readiness, then perform real synthetic FTP, SSH and HTTP authentication attempts through the fixed-destination ingress to the isolated decoys. A successful setup prints the correlated alerts and the dashboard URL. No target selection, manual configuration, passwords, firewall changes or API credentials are required. The PowerShell wrapper and Docker Desktop are provided for convenience but must be tested on the intended platform; CI validates Linux.

Open **http://127.0.0.1:8088** on the Docker host. The dashboard displays recent events, service, source address and priority. Test traffic is synthetic and intentionally remains visible so a user can verify the installation. The default setup is **local-only** and therefore does not monitor other machines until deliberately configured for an authorised network.

| Decoy | Default local endpoint | Detection |
|---|---|---|
| FTP | 127.0.0.1:2121 | Login attempts |
| SSH | 127.0.0.1:2222 | Connections, handshake and login attempts |
| HTTP | 127.0.0.1:8080 | Requests and form login attempts |
| Dashboard | http://127.0.0.1:8088 | Recent sanitized alerts (not a decoy) |

```bash
# Repeat the synthetic detection test without rebuilding the sensor
docker compose run --rm --build --no-deps -T selftest

# Check service health
docker compose ps

# Stop; retain alerts in the named volume
docker compose down

# Start again
bash setup.sh
```

To permanently erase the stored event volume, run `docker compose down -v` **only after intentionally retaining or exporting any required evidence**.

## What HoneySec does

- Sends OpenCanary events into a bounded, JSON-lines event store; the dashboard reads it without writing.
- Retains only a timestamp, event ID, service, event type, ports, source/destination IP, priority upstream event type and source transport (direct or ingress). Submitted credentials, HTTP paths, arbitrary request metadata and raw protocol payloads are not persisted by the HoneySec logger or displayed.
- Keeps the sensor, dashboard and self-test on an internal-only Docker network. A small fixed-destination TCP ingress publishes the four host ports, with connection endpoint mapping so decoy events retain the peer observed by the ingress. All containers use non-root users, dropped Linux capabilities, read-only container roots, no Docker socket mounts and resource limits. Raw sensor container logs are disabled; health checks verify listening sockets without generating connection alerts.
- Keeps up to five event files (2 MiB each, approximate maximum 10 MiB), with dashboard display limited to the most recent 200 retained events. The volume persists across normal restarts.
- Marks login attempts high priority and connection/request events medium priority as a simple triage aid, **not** as established compromise severity. A login attempt is not proof of attacker identity or successful access.

## Deploy on an authorised isolated LAN

Read [deployment safety](docs/deployment.md) before changing the default. Never expose the dashboard to the Internet, use real production credentials in a honeypot, or deploy inside an unrestricted production network. The default is deliberately safe for local evaluation. A dedicated decoy VLAN/VM and restrictive host firewall are needed for any network deployment.

## SIEM integration

The [Wazuh integration guide](docs/wazuh.md) documents how to ingest the sanitized JSON lines with a local agent and sample rules. The base product does not require Wazuh. The Wazuh recipe is **not yet live-validated** and must be tested against your installed Wazuh version (particularly Wazuh 5.x versus 4.x).

## Validation

CI runs unit tests and a real Linux Docker deployment using the same setup script as users. Its live job asserts protocol-correlated alerts from all three decoys, denied FTP/SSH login, absence of synthetic credentials from dashboard output, loopback-published service reachability, container hardening and event persistence after restart. Sanitized evidence is retained with the Actions run, not claimed merely because tests are defined.

See the [latest CI results](https://github.com/leongxudong/HoneySec/actions/workflows/ci.yml) before describing a release as validated.

## Scope and limitations

HoneySec is a deployment wrapper around OpenCanary, not a new honeypot engine or full SIEM. It is a low-interaction decoy, not a malware sandbox, vulnerability scanner, intrusion prevention system or guarantee of safe deployment. Docker's internal network reduces direct external routing for the sensor; the ingress has a separate bridge to accept published host traffic. A compromised component may still affect reachable services, so host/network isolation remains essential. NAT/proxies may change observed source addresses. Dockerised OpenCanary's portscan module is not supported. No remote push notification service or automatic blocking is provided in v0.1.

See [SECURITY.md](SECURITY.md) for safe usage, disclosure and privacy. Licensed under [MIT](LICENSE); the upstream OpenCanary engine and its dependencies retain their own licenses. HoneySec is unaffiliated with Thinkst and Singapore CSA.
