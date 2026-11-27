import argparse
import asyncio
import json
import signal
import sys
from pathlib import Path

from src.logger import HoneypotLogger
from src.services.ftp import FTPHoneypot
from src.services.http import HTTPHoneypot
from src.services.ssh import SSHHoneypot
from src.services.telnet import TelnetHoneypot


def load_config(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


async def main():
    parser = argparse.ArgumentParser(description="Basic Low-Interaction Server Honeypot")
    parser.add_argument("-c", "--config", default="config.json", help="Path to config file")
    args = parser.parse_args()

    config = load_config(args.config)
    host = config.get("host", "0.0.0.0")
    log_dir = config.get("log_dir", "logs")
    services_cfg = config.get("services", {})

    logger = HoneypotLogger(log_dir=log_dir)
    print("=" * 60)
    print("  Low-Interaction Server Honeypot")
    print(f"  Host: {host}")
    print(f"  Logs: {Path(log_dir).resolve()}")
    print("=" * 60)

    servers = []

    # SSH
    ssh_cfg = services_cfg.get("ssh", {})
    if ssh_cfg.get("enabled", False):
        ssh_hp = SSHHoneypot(host, ssh_cfg["port"], ssh_cfg["banner"], logger)
        srv = await ssh_hp.start()
        servers.append(srv)
        print(f"  [+] SSH service active on port {ssh_cfg['port']}")

    # Telnet
    telnet_cfg = services_cfg.get("telnet", {})
    if telnet_cfg.get("enabled", False):
        telnet_hp = TelnetHoneypot(host, telnet_cfg["port"], telnet_cfg["banner"], logger)
        srv = await telnet_hp.start()
        servers.append(srv)
        print(f"  [+] Telnet service active on port {telnet_cfg['port']}")

    # HTTP
    http_cfg = services_cfg.get("http", {})
    if http_cfg.get("enabled", False):
        http_hp = HTTPHoneypot(host, http_cfg["port"], http_cfg["server_header"], logger)
        srv = await http_hp.start()
        servers.append(srv)
        print(f"  [+] HTTP service active on port {http_cfg['port']}")

    # FTP
    ftp_cfg = services_cfg.get("ftp", {})
    if ftp_cfg.get("enabled", False):
        ftp_hp = FTPHoneypot(host, ftp_cfg["port"], ftp_cfg["banner"], logger)
        srv = await ftp_hp.start()
        servers.append(srv)
        print(f"  [+] FTP service active on port {ftp_cfg['port']}")

    print("=" * 60)
    print("Honeypot is listening. Press Ctrl+C to stop.")

    stop_event = asyncio.Event()

    def handle_signal():
        stop_event.set()

    loop = asyncio.get_running_loop()
    if sys.platform != "win32":
        for sig in (signal.SIGINT, signal.SIGTERM):
            loop.add_signal_handler(sig, handle_signal)

    try:
        if sys.platform == "win32":
            while not stop_event.is_set():
                await asyncio.sleep(1)
        else:
            await stop_event.wait()
    except (asyncio.CancelledError, KeyboardInterrupt):
        pass
    finally:
        print("\nShutting down honeypot services...")
        for srv in servers:
            srv.close()
            await srv.wait_closed()
        print("All services stopped.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
