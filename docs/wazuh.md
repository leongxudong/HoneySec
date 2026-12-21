# Optional Wazuh forwarding (Linux host)
 
**Status: example configuration, not a live-tested Wazuh integration.** This uses a locally installed Wazuh agent and the existing HoneySec JSON-lines event file. No agent is installed by the setup script, and the dashboard works independently.

On a dedicated Linux Docker host, identify the volume mount point:

```bash
docker volume inspect honeysec_events --format '{{.Mountpoint}}'
```

The actual path depends on Docker's data directory and runtime. Do not change permissions or publish Docker storage over the network. Ensure the Wazuh agent can read the current file using its normal authorised service account. Docker Desktop's internal Linux VM storage is not a normal host-accessible path; use a separately controlled log collection design there.

For Wazuh 4.x installations supporting the JSON localfile configuration, add a localfile stanza to the agent's existing ossec.conf (do not overwrite it):

```xml
<localfile>
  <location>/actual/volume/mountpoint/events.jsonl</location>
  <log_format>json</log_format>
</localfile>
```

Example local manager rule (choose unused local rule IDs and check compatibility in your instance):

```xml
<group name="honeysec,honeypot,">
  <rule id="110601" level="6">
    <decoded_as>json</decoded_as>
    <field name="schema">^honeysec.v1$</field>
    <description>HoneySec decoy activity</description>
  </rule>
  <rule id="110602" level="10">
    <if_sid>110601</if_sid>
    <field name="event_type">^login_attempt$</field>
    <description>HoneySec decoy login attempt</description>
  </rule>
</group>
```

Follow [Wazuh's log collection guide](https://documentation.wazuh.com/current/user-manual/capabilities/log-data-collection/index.html) and your installed version's local rule documentation. Verify the sample event decodes correctly with the manager's test tool, reload only after configuration validation, then run the HoneySec self-test. Require a matching actual alert for a fresh event ID; inspect rotation behavior and missed/duplicate delivery. Wazuh 5.x has different ingestion/detection components; do not assume the 4.x recipe works. Do not mark the integration validated without observed end-to-end evidence.
