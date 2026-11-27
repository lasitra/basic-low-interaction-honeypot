import asyncio
from src.logger import HoneypotLogger


class FTPHoneypot:
    def __init__(self, host: str, port: int, banner: str, logger: HoneypotLogger):
        self.host = host
        self.port = port
        self.banner = banner.strip() + "\r\n"
        self.logger = logger
        self.server = None

    async def handle_client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        client_ip, client_port = writer.get_extra_info("peername")[:2]
        self.logger.log_event("ftp", client_ip, client_port, "connected")

        user = ""
        try:
            writer.write(self.banner.encode())
            await writer.drain()

            while True:
                line_bytes = await asyncio.wait_for(reader.readline(), timeout=15.0)
                if not line_bytes:
                    break

                cmd_line = line_bytes.decode("utf-8", errors="replace").strip()
                if not cmd_line:
                    continue

                parts = cmd_line.split(" ", 1)
                cmd = parts[0].upper()
                arg = parts[1] if len(parts) > 1 else ""

                if cmd == "USER":
                    user = arg
                    writer.write(b"331 Please specify the password.\r\n")
                    await writer.drain()
                elif cmd == "PASS":
                    self.logger.log_event(
                        "ftp", client_ip, client_port, "auth_attempt",
                        {"username": user, "password": arg}
                    )
                    await asyncio.sleep(0.5)
                    writer.write(b"530 Login incorrect.\r\n")
                    await writer.drain()
                elif cmd == "QUIT":
                    writer.write(b"221 Goodbye.\r\n")
                    await writer.drain()
                    break
                elif cmd == "SYST":
                    writer.write(b"215 UNIX Type: L8\r\n")
                    await writer.drain()
                else:
                    self.logger.log_event(
                        "ftp", client_ip, client_port, "command",
                        {"command": cmd, "argument": arg}
                    )
                    writer.write(b"500 Unknown command.\r\n")
                    await writer.drain()
        except (asyncio.TimeoutError, ConnectionResetError):
            pass
        finally:
            self.logger.log_event("ftp", client_ip, client_port, "disconnected")
            writer.close()
            await writer.wait_closed()

    async def start(self):
        self.server = await asyncio.start_server(self.handle_client, self.host, self.port)
        return self.server
