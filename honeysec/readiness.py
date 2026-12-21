"""Inspect Linux listening sockets without generating decoy traffic."""
from pathlib import Path
import sys

def ready():
    listening = set()
    for name in ("tcp", "tcp6"):
        for line in Path("/proc/net/" + name).read_text().splitlines()[1:]:
            fields = line.split()
            if fields[3] == "0A":
                listening.add(int(fields[1].split(":")[1], 16))
    return {2121, 2222, 8080}.issubset(listening) and Path("/var/lib/honeysec/events.jsonl").is_file()

if __name__ == "__main__":
    sys.exit(0 if ready() else 1)
