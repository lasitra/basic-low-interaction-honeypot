# Low-Interaction Server Honeypot

A lightweight, asynchronous multi-service honeypot designed to detect and log unauthorized scans and brute-force attempts on common server ports.

## Features

- **Services**: Emulates basic interactions for SSH, Telnet, HTTP, and FTP.
- **Dual Logging**: Writes formatted console/text logs and structured JSON Lines (`logs/honeypot.json`) for ingestion into SIEM tools.
- **Zero Dependencies**: Uses Python standard library (`asyncio`).
- **Container Ready**: Includes Dockerfile and Docker Compose configurations.

## Architecture

| Service | Default Port | Captured Data |
|---|---|---|
| SSH | 2222 | Banner exchanges, client software signatures |
| Telnet | 2323 | Interactive login and password credentials |
| HTTP | 8080 | Request method, URL path, headers, user-agents, POST body |
| FTP | 2121 | Authentication credentials (`USER`/`PASS`) and raw commands |

## Quick Start

### Option 1: Standalone (Python 3.10+)

```bash
# Clone the repository
git clone <your-repo-url>
cd basic_low_interaction_honeypot

# Run the honeypot
python -m src.main
```

### Option 2: Docker Compose

```bash
docker compose up -d
```

To stop:
```bash
docker compose down
```

## Configuration

Service ports, banners, and states can be modified in `config.json`:

```json
{
  "host": "0.0.0.0",
  "log_dir": "logs",
  "services": {
    "ssh": { "enabled": true, "port": 2222, "banner": "SSH-2.0-OpenSSH_8.9p1 Ubuntu-3ubuntu0.6" },
    "telnet": { "enabled": true, "port": 2323, "banner": "\r\nUbuntu 22.04 LTS\r\nlogin: " },
    "http": { "enabled": true, "port": 8080, "server_header": "Apache/2.4.52 (Ubuntu)" },
    "ftp": { "enabled": true, "port": 2121, "banner": "220 ProFTPD 1.3.5 Server (Ubuntu) [::ffff:127.0.0.1]" }
  }
}
```

## Logs

- `logs/honeypot.log`: Formatted text log.
- `logs/honeypot.json`: Structured event objects containing timestamp, source IP, port, service name, and payload details.

## Running Tests

```bash
python -m unittest discover tests
```
