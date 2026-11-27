import asyncio
from src.logger import HoneypotLogger


class SSHHoneypot:
    def __init__(self, host: str, port: int, banner: str, logger: HoneypotLogger):
        self.host = host
        self.port = port
        self.banner = banner.strip() + "\r\n"
        self.logger = logger
        self.server = None

    async def handle_client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        client_ip, client_port = writer.get_extra_info("peername")[:2]
        self.logger.log_event("ssh", client_ip, client_port, "connected")

        try:
            # Send SSH banner
            writer.write(self.banner.encode())
            await writer.drain()

            # Read client identification string
            data = await asyncio.wait_for(reader.read(1024), timeout=8.0)
            if data:
                raw_text = data.decode("utf-8", errors="replace").strip()
                self.logger.log_event(
                    "ssh", client_ip, client_port, "client_banner",
                    {"raw": raw_text[:256]}
                )
        except (asyncio.TimeoutError, ConnectionResetError):
            pass
        finally:
            self.logger.log_event("ssh", client_ip, client_port, "disconnected")
            writer.close()
            await writer.wait_closed()

    async def start(self):
        self.server = await asyncio.start_server(self.handle_client, self.host, self.port)
        return self.server
