"""Generate .mcp.json files for Claude Code from vMCP configuration."""

from __future__ import annotations

import json
import re
from pathlib import Path

from vmcp.config.models import McpServerConfig, TransportType
from vmcp.config.store import get_all_credentials, load_config


def _resolve_template(template: str, credentials: dict[str, str]) -> str:
    """Replace {{credentials.field}} placeholders with actual values."""

    def replacer(match: re.Match) -> str:
        key = match.group(1)
        if key.startswith("credentials."):
            field = key[len("credentials."):]
            return credentials.get(field, match.group(0))
        return match.group(0)

    return re.sub(r"\{\{(\w+\.\w+)\}\}", replacer, template)


def _build_server_entry(
    server: McpServerConfig, credentials: dict[str, str]
) -> dict:
    """Build a single MCP server entry for .mcp.json."""
    if server.type == TransportType.stdio:
        entry: dict = {
            "type": "stdio",
            "command": server.command,
            "args": server.args,
        }
        if server.env_template:
            entry["env"] = {
                k: _resolve_template(v, credentials)
                for k, v in server.env_template.items()
            }
        return entry

    elif server.type == TransportType.http:
        entry = {
            "type": "http",
            "url": server.url,
        }
        if server.headers_template:
            entry["headers"] = {
                k: _resolve_template(v, credentials)
                for k, v in server.headers_template.items()
            }
        return entry

    elif server.type == TransportType.sse:
        return {
            "type": "sse",
            "url": server.url,
        }

    raise ValueError(f"Unknown transport type: {server.type}")


def generate_mcp_json(directory: str) -> dict:
    """Generate the .mcp.json content for a project directory."""
    config = load_config()
    resolved = str(Path(directory).resolve())
    binding = config.projects.get(resolved)
    if not binding:
        raise ValueError(f"No vMCP configuration for '{resolved}'")

    mcp_servers = {}
    for server_name in binding.servers:
        server = config.servers.get(server_name)
        if not server:
            continue
        credentials = get_all_credentials(binding.environment, server_name)
        mcp_servers[server_name] = _build_server_entry(server, credentials)

    return {"mcpServers": mcp_servers}


def write_mcp_json(directory: str) -> Path:
    """Generate and write .mcp.json to a project directory."""
    content = generate_mcp_json(directory)
    path = Path(directory).resolve() / ".mcp.json"
    path.write_text(json.dumps(content, indent=2))
    return path
