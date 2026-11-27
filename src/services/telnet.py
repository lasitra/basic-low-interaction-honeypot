import asyncio
from src.logger import HoneypotLogger


class TelnetHoneypot:
    def __init__(self, host: str, port: int, banner: str, logger: HoneypotLogger):
        self.host = host
        self.port = port
        self.banner = banner
        self.logger = logger
        self.server = None

    async def handle_client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        client_ip, client_port = writer.get_extra_info("peername")[:2]
        self.logger.log_event("telnet", client_ip, client_port, "connected")

        try:
            writer.write(self.banner.encode())
            await writer.drain()

            # Read username
            username_bytes = await asyncio.wait_for(reader.readline(), timeout=10.0)
            username = username_bytes.decode("utf-8", errors="replace").strip()

            writer.write(b"Password: ")
            await writer.drain()

            # Read password
            password_bytes = await asyncio.wait_for(reader.readline(), timeout=10.0)
            password = password_bytes.decode("utf-8", errors="replace").strip()

            self.logger.log_event(
                "telnet", client_ip, client_port, "auth_attempt",
                {"username": username, "password": password}
            )

            await asyncio.sleep(0.5)
            writer.write(b"Login incorrect\r\n")
            await writer.drain()
        except (asyncio.TimeoutError, ConnectionResetError):
            pass
        finally:
            self.logger.log_event("telnet", client_ip, client_port, "disconnected")
            writer.close()
            await writer.wait_closed()

    async def start(self):
        self.server = await asyncio.start_server(self.handle_client, self.host, self.port)
        return self.server
