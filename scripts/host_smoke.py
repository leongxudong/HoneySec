"""Check published localhost services and that dashboard reports the new event."""
import ftplib
import http.client
import json
import socket
import time
import urllib.request
from uuid import uuid4

def events():
    with urllib.request.urlopen("http://127.0.0.1:8088/api/events", timeout=5) as response:
        return json.load(response)["events"]

def main():
    old = {e["event_id"] for e in events()}
    marker = "synthetic-" + uuid4().hex
    ftp = ftplib.FTP()
    try:
        ftp.connect("127.0.0.1", 2121, timeout=5)
        try:
            ftp.login(marker, marker)
        except ftplib.error_perm:
            pass
        else:
            raise RuntimeError("Unexpected FTP access")
    finally:
        ftp.close()
    with socket.create_connection(("127.0.0.1", 2222), timeout=5) as sock:
        assert b"SSH-" in sock.recv(1024)
    conn = http.client.HTTPConnection("127.0.0.1", 8080, timeout=5)
    try:
        conn.request("GET", "/index.html")
        assert conn.getresponse().status == 200
    finally:
        conn.close()
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        fresh = [e for e in events() if e["event_id"] not in old]
        kinds = {(e["service"], e["event_type"]) for e in fresh}
        if {("ftp","login_attempt"),("http","request")} <= kinds:
            assert all(e["source_transport"] == "ingress" for e in fresh if (e["service"],e["event_type"]) in {("ftp","login_attempt"),("http","request")})
            assert marker not in json.dumps(fresh)
            print(json.dumps({"result": "PASS", "published_localhost_ports": [2121,2222,8080,8088],
                              "observed": fresh}, indent=2))
            return
        time.sleep(1)
    raise RuntimeError("Published local probes did not generate fresh FTP and HTTP events")

if __name__ == "__main__":
    main()
