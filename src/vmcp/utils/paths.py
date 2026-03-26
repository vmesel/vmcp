"""Platform-aware configuration paths for vMCP."""

import platform
from pathlib import Path


def get_config_dir() -> Path:
    """Return the vMCP configuration directory."""
    system = platform.system()
    if system == "Darwin":
        base = Path.home() / "Library" / "Application Support"
    elif system == "Windows":
        base = Path(Path.home(), "AppData", "Roaming")
    else:
        xdg = Path(Path.home(), ".config")
        base = Path(xdg)

    config_dir = base / "vmcp"
    config_dir.mkdir(parents=True, exist_ok=True)
    return config_dir


def get_config_file() -> Path:
    """Return the path to the main vMCP config file."""
    return get_config_dir() / "config.json"


def get_secrets_file() -> Path:
    """Return the path to the encrypted secrets file."""
    return get_config_dir() / "secrets.json"
