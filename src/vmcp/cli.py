"""vMCP CLI - Virtual MCP Environments."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

from vmcp.config.models import AuthConfig, McpServerConfig, TransportType
from vmcp.config.store import (
    add_environment,
    add_server,
    bind_project,
    get_project_binding,
    list_environments,
    list_projects,
    list_servers,
    load_config,
    remove_environment,
    remove_server,
    set_credential,
)
from vmcp.generator.mcp_json import write_mcp_json

app = typer.Typer(name="vmcp", help="Virtual MCP Environments")
server_app = typer.Typer(help="Manage MCP server templates")
env_app = typer.Typer(help="Manage environments")
app.add_typer(server_app, name="server")
app.add_typer(env_app, name="env")

console = Console()


# --- vmcp status ---


@app.command()
def status(directory: str = typer.Argument(".", help="Project directory")) -> None:
    """Show the vMCP configuration for a project directory."""
    binding = get_project_binding(directory)
    if not binding:
        console.print(f"[yellow]No vMCP configuration for '{Path(directory).resolve()}'[/yellow]")
        raise typer.Exit(1)

    console.print(f"[bold]Directory:[/bold] {Path(directory).resolve()}")
    console.print(f"[bold]Environment:[/bold] {binding.environment}")
    console.print(f"[bold]Servers:[/bold] {', '.join(binding.servers)}")


# --- vmcp init ---


@app.command()
def init(directory: str = typer.Argument(".", help="Project directory")) -> None:
    """Associate a project directory with an environment and MCP servers."""
    config = load_config()

    envs = list_environments(config)
    if not envs:
        console.print("[red]No environments configured. Run 'vmcp env add' first.[/red]")
        raise typer.Exit(1)

    servers = list_servers(config)
    if not servers:
        console.print("[red]No servers configured. Run 'vmcp server add' first.[/red]")
        raise typer.Exit(1)

    # Select environment
    console.print("\n[bold]Available environments:[/bold]")
    env_names = list(envs.keys())
    for i, name in enumerate(env_names, 1):
        desc = envs[name].description or "(no description)"
        console.print(f"  {i}. {name} - {desc}")

    env_idx = typer.prompt("Select environment (number)", type=int) - 1
    if env_idx < 0 or env_idx >= len(env_names):
        console.print("[red]Invalid selection.[/red]")
        raise typer.Exit(1)
    selected_env = env_names[env_idx]

    # Select servers
    console.print("\n[bold]Available servers:[/bold]")
    server_names = list(servers.keys())
    for i, name in enumerate(server_names, 1):
        console.print(f"  {i}. {name} ({servers[name].type.value})")

    selection = typer.prompt(
        "Select servers (comma-separated numbers, or 'all')", type=str
    )
    if selection.strip().lower() == "all":
        selected_servers = server_names
    else:
        indices = [int(x.strip()) - 1 for x in selection.split(",")]
        selected_servers = [server_names[i] for i in indices if 0 <= i < len(server_names)]

    bind_project(directory, selected_env, selected_servers)
    console.print(
        f"\n[green]Project bound to environment '{selected_env}' "
        f"with servers: {', '.join(selected_servers)}[/green]"
    )


# --- vmcp apply ---


@app.command()
def apply(
    directory: Optional[str] = typer.Argument(None, help="Project directory"),
    all_projects: bool = typer.Option(False, "--all", help="Apply to all projects"),
) -> None:
    """Generate .mcp.json for a project (or all projects)."""
    if all_projects:
        projects = list_projects()
        if not projects:
            console.print("[yellow]No projects configured.[/yellow]")
            raise typer.Exit(1)
        for path in projects:
            try:
                out = write_mcp_json(path)
                console.print(f"[green]Generated {out}[/green]")
            except Exception as e:
                console.print(f"[red]Error for {path}: {e}[/red]")
    else:
        target = directory or "."
        try:
            out = write_mcp_json(target)
            console.print(f"[green]Generated {out}[/green]")
        except Exception as e:
            console.print(f"[red]Error: {e}[/red]")
            raise typer.Exit(1)


# --- vmcp config (TUI) ---


@app.command()
def config() -> None:
    """Launch the TUI for full configuration management."""
    from vmcp.tui.app import VmcpApp

    tui_app = VmcpApp()
    tui_app.run()


# --- Server subcommands ---


@server_app.command("list")
def server_list() -> None:
    """List all configured MCP servers."""
    servers = list_servers()
    if not servers:
        console.print("[yellow]No servers configured.[/yellow]")
        return

    table = Table(title="MCP Servers")
    table.add_column("Name", style="bold")
    table.add_column("Type")
    table.add_column("Command / URL")
    table.add_column("Auth Fields")

    for name, server in servers.items():
        location = server.command or server.url or ""
        auth_fields = ", ".join(server.auth.fields) if server.auth else "-"
        table.add_row(name, server.type.value, location, auth_fields)

    console.print(table)


@server_app.command("add")
def server_add(name: str = typer.Argument(..., help="Server name")) -> None:
    """Add a new MCP server template."""
    transport = typer.prompt(
        "Transport type (stdio/http/sse)", type=str, default="stdio"
    )
    transport_type = TransportType(transport)

    command = None
    args: list[str] = []
    url = None
    headers_template: dict[str, str] = {}
    env_template: dict[str, str] = {}

    if transport_type == TransportType.stdio:
        command = typer.prompt("Command")
        args_str = typer.prompt("Arguments (space-separated)", default="")
        args = args_str.split() if args_str else []

        console.print("\n[dim]Environment variables (use {{credentials.field}} for credential refs)[/dim]")
        while True:
            key = typer.prompt("Env var name (empty to stop)", default="")
            if not key:
                break
            val = typer.prompt(f"Value for {key}")
            env_template[key] = val
    else:
        url = typer.prompt("URL")
        if transport_type == TransportType.http:
            console.print("\n[dim]Headers (use {{credentials.field}} for credential refs)[/dim]")
            while True:
                key = typer.prompt("Header name (empty to stop)", default="")
                if not key:
                    break
                val = typer.prompt(f"Value for {key}")
                headers_template[key] = val

    # Auth fields
    auth_str = typer.prompt("Auth fields (comma-separated, or empty)", default="")
    auth = None
    if auth_str:
        auth = AuthConfig(fields=[f.strip() for f in auth_str.split(",")])

    server = McpServerConfig(
        type=transport_type,
        command=command,
        args=args,
        url=url,
        headers_template=headers_template,
        env_template=env_template,
        auth=auth,
    )
    add_server(name, server)
    console.print(f"[green]Server '{name}' added.[/green]")


@server_app.command("remove")
def server_remove(name: str = typer.Argument(..., help="Server name")) -> None:
    """Remove an MCP server template."""
    remove_server(name)
    console.print(f"[green]Server '{name}' removed.[/green]")


# --- Environment subcommands ---


@env_app.command("list")
def env_list() -> None:
    """List all environments."""
    envs = list_environments()
    if not envs:
        console.print("[yellow]No environments configured.[/yellow]")
        return

    table = Table(title="Environments")
    table.add_column("Name", style="bold")
    table.add_column("Description")
    table.add_column("Configured Servers")

    for name, env in envs.items():
        servers = ", ".join(env.credentials.keys()) if env.credentials else "-"
        table.add_row(name, env.description or "-", servers)

    console.print(table)


@env_app.command("add")
def env_add(
    name: str = typer.Argument(..., help="Environment name"),
    description: str = typer.Option("", "--desc", "-d", help="Description"),
) -> None:
    """Create a new environment."""
    add_environment(name, description)
    console.print(f"[green]Environment '{name}' created.[/green]")


@env_app.command("remove")
def env_remove(name: str = typer.Argument(..., help="Environment name")) -> None:
    """Remove an environment and its credentials."""
    remove_environment(name)
    console.print(f"[green]Environment '{name}' removed.[/green]")


@env_app.command("set-credential")
def env_set_credential(
    env_name: str = typer.Argument(..., help="Environment name"),
    server_name: str = typer.Argument(..., help="Server name"),
    field: str = typer.Argument(..., help="Credential field name"),
) -> None:
    """Set a credential value for a server in an environment."""
    value = typer.prompt(f"Value for {server_name}.{field}", hide_input=True)
    set_credential(env_name, server_name, field, value)
    console.print(f"[green]Credential '{field}' set for {server_name} in {env_name}.[/green]")
