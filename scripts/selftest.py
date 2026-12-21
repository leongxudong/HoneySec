"""Real, local-only protocol probes; no external targets or real passwords."""
from __future__ import annotations

import ftplib
import http.client
import json
import socket
import time
import urllib.parse
import urllib.request
from uuid import uuid4
import paramiko

OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

def recent():
    with OPENER.open("http://dashboard:8088/api/events", timeout=5) as response:
        return json.load(response)["events"]

def ftp_probe(user, password):
    ftp = ftplib.FTP()
    try:
        ftp.connect("ingress", 2121, timeout=8)
        port = ftp.sock.getsockname()[1]
        try:
            ftp.login(user, password)
        except ftplib.error_perm:
            return port
        raise RuntimeError("FTP unexpectedly accepted synthetic credentials")
    finally:
        ftp.close()

def ssh_probe(user, password):
    with socket.create_connection(("ingress", 2222), timeout=8) as sock:
        port = sock.getsockname()[1]
        transport = paramiko.Transport(sock)
        try:
            transport.start_client(timeout=8)
            try:
                transport.auth_password(user, password, fallback=False)
            except paramiko.AuthenticationException:
                return port
            raise RuntimeError("SSH unexpectedly accepted synthetic credentials")
        finally:
            transport.close()

def http_probe(user, password):
    conn = http.client.HTTPConnection("ingress", 8080, timeout=8)
    try:
        conn.connect()
        port = conn.sock.getsockname()[1]
        body = urllib.parse.urlencode({"username": user, "password": password})
        conn.request("POST", "/index.html", body, {"Content-Type":"application/x-www-form-urlencoded"})
        response = conn.getresponse()
        response.read()
        if response.status != 200:
            raise RuntimeError(f"Unexpected HTTP response: {response.status}")
        return port
    finally:
        conn.close()

def main():
    before = {e["event_id"] for e in recent()}
    token = "honeysec-test-" + uuid4().hex
    password = "synthetic-password-" + uuid4().hex
    expected = {"ftp": (2000, ftp_probe(token, password)),
                "ssh": (4002, ssh_probe(token, password)),
                "http": (3001, http_probe(token, password))}
    deadline = time.monotonic() + 25
    while time.monotonic() < deadline:
        events = recent()
        serialized = json.dumps(events)
        if token in serialized or password in serialized:
            raise RuntimeError("Synthetic credential leaked into dashboard events")
        matched = {}
        for service, (code, source_port) in expected.items():
            matching = [e for e in events if e["event_id"] not in before
                        and e["service"] == service and e["event_type"] == "login_attempt"
                        and e["source_transport"] == "ingress"
                        and e["source_port"] == source_port and e["opencanary_logtype"] == code
                        and e["severity"] == "high"]
            if matching:
                matched[service] = matching[0]
        if len(matched) == len(expected):
            print(json.dumps({"result": "PASS", "detected_services": sorted(matched),
                              "events": matched, "access_granted_ftp_ssh": False,
                              "synthetic_credentials_in_events": False}, indent=2))
            return
        time.sleep(1)
    raise RuntimeError("Missing correlated alerts: " + ", ".join(sorted(set(expected) - set(matched))))

if __name__ == "__main__":
    main()
