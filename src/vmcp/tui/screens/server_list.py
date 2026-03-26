"""Server management pane for the TUI."""

from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, DataTable, Input, Label, Select, Static

from vmcp.config.models import AuthConfig, McpServerConfig, TransportType
from vmcp.config.store import add_server, load_config, remove_server


class AddServerModal(ModalScreen[bool]):
    """Modal to add a new MCP server."""

    CSS = """
    AddServerModal {
        align: center middle;
    }
    #dialog {
        width: 70;
        height: auto;
        max-height: 80%;
        border: thick $accent;
        background: $surface;
        padding: 1 2;
    }
    #dialog Label {
        margin-top: 1;
    }
    #dialog Input {
        margin-bottom: 1;
    }
    .buttons {
        height: 3;
        margin-top: 1;
        align: right middle;
    }
    .buttons Button {
        margin-left: 1;
    }
    """

    def compose(self) -> ComposeResult:
        with Vertical(id="dialog"):
            yield Label("Add MCP Server")
            yield Label("Name:")
            yield Input(id="name", placeholder="e.g. github")
            yield Label("Transport:")
            yield Select(
                [(t.value, t.value) for t in TransportType],
                id="transport",
                value="stdio",
            )
            yield Label("Command (stdio only):")
            yield Input(id="command", placeholder="e.g. npx")
            yield Label("Args (space-separated, stdio only):")
            yield Input(id="args", placeholder="e.g. -y some-package")
            yield Label("URL (http/sse only):")
            yield Input(id="url", placeholder="https://...")
            yield Label("Auth fields (comma-separated):")
            yield Input(id="auth_fields", placeholder="e.g. token,secret")
            with Horizontal(classes="buttons"):
                yield Button("Cancel", variant="default", id="cancel")
                yield Button("Save", variant="primary", id="save")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "cancel":
            self.dismiss(False)
        elif event.button.id == "save":
            name = self.query_one("#name", Input).value.strip()
            transport = self.query_one("#transport", Select).value
            command = self.query_one("#command", Input).value.strip() or None
            args_str = self.query_one("#args", Input).value.strip()
            url = self.query_one("#url", Input).value.strip() or None
            auth_str = self.query_one("#auth_fields", Input).value.strip()

            if not name:
                self.notify("Name is required", severity="error")
                return

            args = args_str.split() if args_str else []
            auth = AuthConfig(fields=[f.strip() for f in auth_str.split(",")]) if auth_str else None

            server = McpServerConfig(
                type=TransportType(transport),
                command=command,
                args=args,
                url=url,
                auth=auth,
            )
            add_server(name, server)
            self.dismiss(True)


class ServerPane(Static):
    """Pane showing all configured MCP servers."""

    def compose(self) -> ComposeResult:
        yield DataTable(id="server-table")
        with Horizontal(classes="buttons"):
            yield Button("Add Server", variant="primary", id="add-server")
            yield Button("Remove Selected", variant="error", id="remove-server")

    def on_mount(self) -> None:
        self._refresh_table()

    def _refresh_table(self) -> None:
        table = self.query_one("#server-table", DataTable)
        table.clear(columns=True)
        table.add_columns("Name", "Type", "Command / URL", "Auth Fields")
        table.cursor_type = "row"

        config = load_config()
        for name, server in config.servers.items():
            location = server.command or server.url or ""
            auth_fields = ", ".join(server.auth.fields) if server.auth else "-"
            table.add_row(name, server.type.value, location, auth_fields, key=name)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "add-server":
            self.app.push_screen(AddServerModal(), callback=self._on_modal_dismiss)
        elif event.button.id == "remove-server":
            table = self.query_one("#server-table", DataTable)
            if table.cursor_row is not None and table.row_count > 0:
                row_key = table.get_row_at(table.cursor_row)
                name = str(row_key[0])
                remove_server(name)
                self._refresh_table()

    def _on_modal_dismiss(self, result: bool) -> None:
        if result:
            self._refresh_table()
