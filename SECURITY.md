# Security policy

HoneySec is intended solely for defensive, authorised monitoring. It is a lab-oriented deployment, not a claim of production hardening or certification. Use a dedicated VM; do not expose to untrusted Internet traffic by default. Never mount a Docker socket or use privileged/host networking to make it work. No secrets, raw attacker payloads, credentials, private logs or live targets should be uploaded to issues or CI artifacts.

Report security defects with reproducible, synthetic evidence through GitHub's private vulnerability reporting if available, or open an issue with non-sensitive details only and request a private reporting channel. Include the affected commit, environment, expected/observed behavior and remediation suggestions.

The wrapper depends on upstream OpenCanary and third-party Python packages; consult upstream for their vulnerabilities. A passing test suite is not a security guarantee. Review dependency updates and actual deployment isolation before use.
