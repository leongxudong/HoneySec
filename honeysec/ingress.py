"""Fixed-destination TCP ingress; decoys stay on an internal-only network."""
import asyncio
import json
import socket
from pathlib import Path

PEERS = Path("/var/lib/honeysec-peers")
TARGETS = {2121: ("sensor", 2121), 2222: ("sensor", 2222),
           8080: ("sensor", 8080), 8088: ("dashboard", 8088)}
MAX_CONNECTIONS = 64
IDLE_TIMEOUT = 30
active = 0


def internal_address(target):
    # A UDP connect selects the routing interface without sending a datagram.
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.connect(target)
        return sock.getsockname()[0]


async def transfer(reader, writer):
    while True:
        data = await asyncio.wait_for(reader.read(16384), IDLE_TIMEOUT)
        if not data:
            return
        writer.write(data)
        await asyncio.wait_for(writer.drain(), IDLE_TIMEOUT)


async def forward(client_reader, client_writer, target):
    global active
    if active >= MAX_CONNECTIONS:
        client_writer.close()
        return
    active += 1
    upstream_writer = None
    upstream_sock = None
    peerfile = None
    tasks = []
    try:
        loop = asyncio.get_running_loop()
        info = await loop.getaddrinfo(*target, family=socket.AF_INET, type=socket.SOCK_STREAM)
        addr = info[0][4]
        internal_ip = internal_address(addr)
        upstream_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        upstream_sock.setblocking(False)
        upstream_sock.bind((internal_ip, 0))
        # Publish only connection endpoint metadata before the decoy sees the connection.
        if target[0] == "sensor":
            upstream_port = upstream_sock.getsockname()[1]
            ip, port = client_writer.get_extra_info("peername")[:2]
            peerfile = PEERS / f"{internal_ip}-{upstream_port}.json"
            temp = peerfile.with_suffix(".tmp")
            temp.write_text(json.dumps({"source_ip": ip, "source_port": port}), encoding="utf-8")
            temp.replace(peerfile)
        await asyncio.wait_for(loop.sock_connect(upstream_sock, addr), 5)
        upstream_reader, upstream_writer = await asyncio.open_connection(sock=upstream_sock)
        upstream_sock = None
        tasks = [asyncio.create_task(transfer(client_reader, upstream_writer)),
                 asyncio.create_task(transfer(upstream_reader, client_writer))]
        await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
    except (OSError, TimeoutError):
        pass
    finally:
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        if upstream_sock is not None:
            upstream_sock.close()
        if upstream_writer is not None:
            upstream_writer.close()
        client_writer.close()
        if peerfile is not None:
            peerfile.unlink(missing_ok=True)
        active -= 1


async def main():
    # Remove stale endpoint mappings left by an interrupted ingress process.
    for item in PEERS.iterdir():
        if item.suffix in (".json", ".tmp"):
            item.unlink(missing_ok=True)
    servers = []
    for port, target in TARGETS.items():
        servers.append(await asyncio.start_server(
            lambda r, w, target=target: forward(r, w, target),
            host="0.0.0.0", port=port, backlog=64, limit=65536))
    await asyncio.gather(*(server.serve_forever() for server in servers))


if __name__ == "__main__":
    asyncio.run(main())
