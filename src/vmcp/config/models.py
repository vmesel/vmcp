"""Pydantic models for vMCP configuration."""

from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class TransportType(str, Enum):
    stdio = "stdio"
    http = "http"
    sse = "sse"


class AuthConfig(BaseModel):
    """Defines which credential fields an MCP server needs."""

    fields: list[str] = Field(default_factory=list)


class McpServerConfig(BaseModel):
    """Template for an MCP server connection."""

    type: TransportType
    command: Optional[str] = None
    args: list[str] = Field(default_factory=list)
    url: Optional[str] = None
    headers_template: dict[str, str] = Field(default_factory=dict)
    env_template: dict[str, str] = Field(default_factory=dict)
    auth: Optional[AuthConfig] = None


class Environment(BaseModel):
    """A named set of credentials for MCP servers."""

    description: str = ""
    credentials: dict[str, dict[str, str]] = Field(default_factory=dict)
    # credentials structure: { server_name: { field_name: credential_ref_id } }


class ProjectBinding(BaseModel):
    """Associates a project directory with an environment and selected servers."""

    environment: str
    servers: list[str] = Field(default_factory=list)


class VmcpConfig(BaseModel):
    """Top-level vMCP configuration."""

    version: int = 1
    servers: dict[str, McpServerConfig] = Field(default_factory=dict)
    environments: dict[str, Environment] = Field(default_factory=dict)
    projects: dict[str, ProjectBinding] = Field(default_factory=dict)
