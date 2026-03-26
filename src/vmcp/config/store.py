"""Config store: read/write the central vMCP configuration."""

from __future__ import annotations

import json
from pathlib import Path

from vmcp.config.crypto import delete_credential, retrieve_credential, store_credential
from vmcp.config.models import (
    AuthConfig,
    Environment,
    McpServerConfig,
    ProjectBinding,
    VmcpConfig,
)
from vmcp.utils.paths import get_config_file


def load_config() -> VmcpConfig:
    """Load the vMCP config from disk, or return a default."""
    path = get_config_file()
    if not path.exists():
        return VmcpConfig()
    data = json.loads(path.read_text())
    return VmcpConfig.model_validate(data)


def save_config(config: VmcpConfig) -> None:
    """Persist the vMCP config to disk."""
    path = get_config_file()
    path.write_text(config.model_dump_json(indent=2))


# --- Server CRUD ---


def add_server(name: str, server: McpServerConfig) -> None:
    config = load_config()
    config.servers[name] = server
    save_config(config)


def remove_server(name: str) -> None:
    config = load_config()
    config.servers.pop(name, None)
    # Clean up references in environments and projects
    for env in config.environments.values():
        env.credentials.pop(name, None)
    for project in config.projects.values():
        if name in project.servers:
            project.servers.remove(name)
    save_config(config)


def list_servers(config: VmcpConfig | None = None) -> dict[str, McpServerConfig]:
    if config is None:
        config = load_config()
    return config.servers


# --- Environment CRUD ---


def add_environment(name: str, description: str = "") -> None:
    config = load_config()
    config.environments[name] = Environment(description=description)
    save_config(config)


def remove_environment(name: str) -> None:
    config = load_config()
    env = config.environments.pop(name, None)
    if env:
        # Delete all stored credentials for this environment
        for server_creds in env.credentials.values():
            for ref_id in server_creds.values():
                delete_credential(ref_id)
    # Clean up project references
    for path, project in list(config.projects.items()):
        if project.environment == name:
            del config.projects[path]
    save_config(config)


def list_environments(config: VmcpConfig | None = None) -> dict[str, Environment]:
    if config is None:
        config = load_config()
    return config.environments


# --- Credential management ---


def set_credential(env_name: str, server_name: str, field: str, value: str) -> None:
    """Store an encrypted credential for a server field in an environment."""
    config = load_config()
    env = config.environments.get(env_name)
    if not env:
        raise ValueError(f"Environment '{env_name}' not found")
    if server_name not in env.credentials:
        env.credentials[server_name] = {}
    # Delete old credential if it exists
    old_ref = env.credentials[server_name].get(field)
    if old_ref:
        delete_credential(old_ref)
    ref_id = store_credential(value)
    env.credentials[server_name][field] = ref_id
    save_config(config)


def get_credential(env_name: str, server_name: str, field: str) -> str:
    """Retrieve a decrypted credential value."""
    config = load_config()
    env = config.environments.get(env_name)
    if not env:
        raise ValueError(f"Environment '{env_name}' not found")
    ref_id = env.credentials.get(server_name, {}).get(field)
    if not ref_id:
        raise ValueError(f"No credential for {server_name}.{field} in '{env_name}'")
    return retrieve_credential(ref_id)


def get_all_credentials(env_name: str, server_name: str) -> dict[str, str]:
    """Retrieve all decrypted credentials for a server in an environment."""
    config = load_config()
    env = config.environments.get(env_name)
    if not env:
        raise ValueError(f"Environment '{env_name}' not found")
    creds = env.credentials.get(server_name, {})
    return {field: retrieve_credential(ref_id) for field, ref_id in creds.items()}


# --- Project binding ---


def bind_project(directory: str, environment: str, servers: list[str]) -> None:
    config = load_config()
    resolved = str(Path(directory).resolve())
    config.projects[resolved] = ProjectBinding(
        environment=environment, servers=servers
    )
    save_config(config)


def get_project_binding(directory: str) -> ProjectBinding | None:
    config = load_config()
    resolved = str(Path(directory).resolve())
    return config.projects.get(resolved)


def list_projects(config: VmcpConfig | None = None) -> dict[str, ProjectBinding]:
    if config is None:
        config = load_config()
    return config.projects
