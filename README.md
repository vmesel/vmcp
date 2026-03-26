# vMCP - Virtual MCP Environments

Have you ever wondered how to use the same MCPs across multiple repositories with different SDK API Keys and other authentication methods?

vMCP solves all of this hassle. Instead of configuring MCP servers directly inside each tool (Claude Code, Cursor, etc.), you configure them once in vMCP with per-environment credentials, and vMCP generates the right `.mcp.json` for each project.

## Installation

### Global install (recommended)

Install vMCP globally so the `vmcp` command is available from any directory:

```bash
# Using uv (recommended)
uv tool install .

# Or using pipx
pipx install .
```

To upgrade later:

```bash
uv tool upgrade vmcp
# or
pipx upgrade vmcp
```

### Development install

```bash
uv pip install -e .
```

## Quick Start

```bash
# 1. Add an MCP server template
vmcp server add github

# 2. Create an environment (e.g. personal, work)
vmcp env add personal --desc "Personal projects"

# 3. Set encrypted credentials for that environment
vmcp env set-credential personal github token

# 4. Bind your project directory to the environment and servers
cd /path/to/your/project
vmcp init

# 5. Generate the .mcp.json file
vmcp apply
```

Or use the interactive TUI for full configuration management:

```bash
vmcp config
```

## Commands

| Command | Description |
|---|---|
| `vmcp server add <name>` | Add an MCP server template |
| `vmcp server list` | List configured servers |
| `vmcp server remove <name>` | Remove a server template |
| `vmcp env add <name>` | Create an environment |
| `vmcp env list` | List environments |
| `vmcp env remove <name>` | Remove an environment and its credentials |
| `vmcp env set-credential <env> <server> <field>` | Set an encrypted credential |
| `vmcp init` | Bind current directory to an environment + servers |
| `vmcp apply` | Generate `.mcp.json` for the current project |
| `vmcp apply --all` | Generate `.mcp.json` for all registered projects |
| `vmcp config` | Launch the interactive TUI |
| `vmcp status` | Show vMCP config for the current directory |

## How It Works

vMCP manages three concepts:

- **Servers** - MCP server templates (transport type, command/URL, required auth fields)
- **Environments** - Named credential sets (e.g. "personal", "work-acme") with encrypted secrets stored via OS keychain
- **Projects** - Directory bindings that associate a project with an environment and a selection of servers

When you run `vmcp apply`, it resolves the server templates with the environment's credentials and writes a standard `.mcp.json` file that Claude Code (and other MCP-compatible tools) can read.

## Security

Credentials are encrypted using Fernet symmetric encryption. The master key is stored in your OS keychain (macOS Keychain, Windows Credential Locker, or Linux Secret Service) via the `keyring` library. Secrets never appear in plaintext on disk.

## Configuration Location

- **macOS**: `~/Library/Application Support/vmcp/`
- **Linux**: `~/.config/vmcp/`
- **Windows**: `%APPDATA%/vmcp/`
