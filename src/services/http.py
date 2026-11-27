import asyncio
from src.logger import HoneypotLogger

DEFAULT_HTML_BODY = """<!DOCTYPE html>
<html>
<head><title>Apache2 Ubuntu Default Page: It works</title></head>
<body>
<h1>It works!</h1>
<p>This is the default welcome page used to test the correct operation of the Apache2 server.</p>
</body>
</html>
"""


class HTTPHoneypot:
    def __init__(self, host: str, port: int, server_header: str, logger: HoneypotLogger):
        self.host = host
        self.port = port
        self.server_header = server_header
        self.logger = logger
        self.server = None

    async def handle_client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        client_ip, client_port = writer.get_extra_info("peername")[:2]
        self.logger.log_event("http", client_ip, client_port, "connected")

        try:
            # Read request line
            request_line = await asyncio.wait_for(reader.readline(), timeout=8.0)
            if not request_line:
                return

            line = request_line.decode("utf-8", errors="replace").strip()
            parts = line.split()
            method = parts[0] if len(parts) > 0 else "UNKNOWN"
            path = parts[1] if len(parts) > 1 else "/"
            proto = parts[2] if len(parts) > 2 else "HTTP/1.1"

            # Read headers
            headers = {}
            content_length = 0
            while True:
                header_line = await asyncio.wait_for(reader.readline(), timeout=5.0)
                if not header_line or header_line in (b"\r\n", b"\n"):
                    break
                header_text = header_line.decode("utf-8", errors="replace").strip()
                if ":" in header_text:
                    k, v = header_text.split(":", 1)
                    k_clean = k.strip()
                    v_clean = v.strip()
                    headers[k_clean.lower()] = v_clean
                    if k_clean.lower() == "content-length":
                        try:
                            content_length = min(int(v_clean), 8192)
                        except ValueError:
                            content_length = 0

            # Read optional body
            body = ""
            if content_length > 0:
                body_bytes = await asyncio.wait_for(reader.read(content_length), timeout=5.0)
                body = body_bytes.decode("utf-8", errors="replace")

            self.logger.log_event(
                "http", client_ip, client_port, "request",
                {
                    "method": method,
                    "path": path,
                    "protocol": proto,
                    "user_agent": headers.get("user-agent", ""),
                    "headers": headers,
                    "body": body[:512] if body else None
                }
            )

            # Send decoy response
            response_bytes = DEFAULT_HTML_BODY.encode("utf-8")
            response = (
                f"{proto} 200 OK\r\n"
                f"Server: {self.server_header}\r\n"
                f"Content-Type: text/html; charset=UTF-8\r\n"
                f"Content-Length: {len(response_bytes)}\r\n"
                f"Connection: close\r\n\r\n"
            ).encode("utf-8") + response_bytes

            writer.write(response)
            await writer.drain()
        except (asyncio.TimeoutError, ConnectionResetError):
            pass
        finally:
            self.logger.log_event("http", client_ip, client_port, "disconnected")
            writer.close()
            await writer.wait_closed()

    async def start(self):
        self.server = await asyncio.start_server(self.handle_client, self.host, self.port)
        return self.server
