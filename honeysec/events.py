"""Allowlisted OpenCanary event normalization. Never persist raw logdata."""
from __future__ import annotations

import ipaddress
import json
import logging
from logging.handlers import RotatingFileHandler
from datetime import datetime, timezone
from uuid import uuid4
from pathlib import Path

TYPES = {
    2000: ("ftp", "login_attempt"),
    3000: ("http", "request"),
    3001: ("http", "login_attempt"),
    3003: ("http", "redirect_request"),
    4000: ("ssh", "connection"),
    4001: ("ssh", "handshake"),
    4002: ("ssh", "login_attempt"),
}
MAX_BYTES = 2 * 1024 * 1024
BACKUPS = 4


def address(value):
    if not isinstance(value, str):
        return None
    try:
        return str(ipaddress.ip_address(value))
    except ValueError:
        return None


def port(value):
    return value if type(value) is int and 0 < value <= 65535 else None


def resolve_peer(source_ip, source_port, peers=Path("/var/lib/honeysec-peers")):
    if source_ip is not None and source_port is not None:
        try:
            if ipaddress.ip_address(source_ip).version == 4:
                data = json.loads((peers / f"{source_ip}-{source_port}.json").read_text())
                ip, client_port = address(data.get("source_ip")), port(data.get("source_port"))
                if ip and client_port:
                    return ip, client_port, "ingress"
        except (OSError, ValueError, TypeError, AttributeError):
            pass
    return source_ip, source_port, "direct"


def normalize(raw):
    if not isinstance(raw, dict):
        return None
    code = raw.get("logtype")
    if type(code) is not int or code not in TYPES:
        return None
    service, kind = TYPES[code]
    source_ip, source_port, transport = resolve_peer(address(raw.get("src_host")), port(raw.get("src_port")))
    return {
        "schema": "honeysec.v1",
        "event_id": str(uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
        "sensor": "honeysec",
        "service": service,
        "event_type": kind,
        "severity": "high" if kind == "login_attempt" else "medium",
        "source_ip": source_ip,
        "source_port": source_port,
        "source_transport": transport,
        "destination_ip": address(raw.get("dst_host")),
        "destination_port": port(raw.get("dst_port")),
        "opencanary_logtype": code,
    }


class SafeEventHandler(RotatingFileHandler):
    """OpenCanary logging handler: discard credentials, request paths, and raw payloads."""

    def __init__(self, filename):
        super().__init__(filename, mode="a", maxBytes=MAX_BYTES,
                         backupCount=BACKUPS, encoding="utf-8")
        self.setFormatter(logging.Formatter("%(message)s"))

    def emit(self, record):
        try:
            event = normalize(json.loads(record.getMessage()))
            if event is None:
                return
            sanitized = logging.LogRecord("honeysec", logging.WARNING, "", 0,
                                          json.dumps(event, separators=(",", ":")),
                                          (), None)
            super().emit(sanitized)
        except (ValueError, TypeError, UnicodeError):
            # Drop malformed/unrecognised data. Never print the original record.
            return
