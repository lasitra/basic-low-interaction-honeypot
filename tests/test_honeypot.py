import asyncio
import json
import tempfile
import unittest
from pathlib import Path

from src.logger import HoneypotLogger
from src.services.ftp import FTPHoneypot
from src.services.http import HTTPHoneypot
from src.services.ssh import SSHHoneypot
from src.services.telnet import TelnetHoneypot


class TestHoneypotServices(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.logger = HoneypotLogger(log_dir=self.temp_dir.name)

    async def asyncTearDown(self):
        self.logger.close()
        self.temp_dir.cleanup()

    async def test_ssh_service(self):
        service = SSHHoneypot("127.0.0.1", 22222, "SSH-2.0-TestServer", self.logger)
        server = await service.start()

        reader, writer = await asyncio.open_connection("127.0.0.1", 22222)
        banner = await reader.readline()
        self.assertIn(b"SSH-2.0-TestServer", banner)

        writer.write(b"SSH-2.0-ClientProbe\r\n")
        await writer.drain()

        # Let server process and close
        await asyncio.sleep(0.1)
        writer.close()
        await writer.wait_closed()
        server.close()
        await server.wait_closed()

        # Check JSON log
        json_log = Path(self.temp_dir.name) / "honeypot.json"
        self.assertTrue(json_log.exists())
        lines = json_log.read_text(encoding="utf-8").strip().splitlines()
        self.assertGreater(len(lines), 0)
        events = [json.loads(line) for line in lines]
        self.assertTrue(any(e["event"] == "client_banner" for e in events))

    async def test_telnet_service(self):
        service = TelnetHoneypot("127.0.0.1", 22323, "Welcome\r\nlogin: ", self.logger)
        server = await service.start()

        reader, writer = await asyncio.open_connection("127.0.0.1", 22323)
        await reader.readuntil(b"login: ")
        writer.write(b"admin\r\n")
        await writer.drain()

        await reader.readuntil(b"Password: ")
        writer.write(b"hunter2\r\n")
        await writer.drain()

        response = await reader.readline()
        self.assertIn(b"Login incorrect", response)

        writer.close()
        await writer.wait_closed()
        server.close()
        await server.wait_closed()

        # Check JSON log
        lines = (Path(self.temp_dir.name) / "honeypot.json").read_text(encoding="utf-8").strip().splitlines()
        events = [json.loads(line) for line in lines]
        auth_event = next(e for e in events if e["event"] == "auth_attempt")
        self.assertEqual(auth_event["data"]["username"], "admin")
        self.assertEqual(auth_event["data"]["password"], "hunter2")

    async def test_http_service(self):
        service = HTTPHoneypot("127.0.0.1", 28080, "Apache/2.4", self.logger)
        server = await service.start()

        reader, writer = await asyncio.open_connection("127.0.0.1", 28080)
        writer.write(b"GET /admin/login HTTP/1.1\r\nHost: localhost\r\nUser-Agent: ScannerBot/1.0\r\n\r\n")
        await writer.drain()

        response = await reader.read(1024)
        self.assertIn(b"200 OK", response)
        self.assertIn(b"Apache/2.4", response)

        writer.close()
        await writer.wait_closed()
        server.close()
        await server.wait_closed()

        lines = (Path(self.temp_dir.name) / "honeypot.json").read_text(encoding="utf-8").strip().splitlines()
        events = [json.loads(line) for line in lines]
        http_event = next(e for e in events if e["event"] == "request")
        self.assertEqual(http_event["data"]["path"], "/admin/login")
        self.assertEqual(http_event["data"]["user_agent"], "ScannerBot/1.0")

    async def test_ftp_service(self):
        service = FTPHoneypot("127.0.0.1", 22121, "220 Welcome", self.logger)
        server = await service.start()

        reader, writer = await asyncio.open_connection("127.0.0.1", 22121)
        banner = await reader.readline()
        self.assertIn(b"220 Welcome", banner)

        writer.write(b"USER root\r\n")
        await writer.drain()
        await reader.readline()

        writer.write(b"PASS toor\r\n")
        await writer.drain()
        res = await reader.readline()
        self.assertIn(b"530 Login incorrect", res)

        writer.close()
        await writer.wait_closed()
        server.close()
        await server.wait_closed()

        lines = (Path(self.temp_dir.name) / "honeypot.json").read_text(encoding="utf-8").strip().splitlines()
        events = [json.loads(line) for line in lines]
        ftp_event = next(e for e in events if e["event"] == "auth_attempt")
        self.assertEqual(ftp_event["data"]["username"], "root")
        self.assertEqual(ftp_event["data"]["password"], "toor")


if __name__ == "__main__":
    unittest.main()
