"""Environment management pane for the TUI."""

from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, DataTable, Input, Label, Select, Static

from vmcp.config.store import (
    add_environment,
    load_config,
    remove_environment,
    set_credential,
)


class AddEnvironmentModal(ModalScreen[bool]):
    """Modal to add a new environment."""

    CSS = """
    AddEnvironmentModal {
        align: center middle;
    }
    #dialog {
        width: 60;
        height: auto;
        border: thick $accent;
        background: $surface;
        padding: 1 2;
    }
    #dialog Label { margin-top: 1; }
    #dialog Input { margin-bottom: 1; }
    .buttons { height: 3; margin-top: 1; align: right middle; }
    .buttons Button { margin-left: 1; }
    """

    def compose(self) -> ComposeResult:
        with Vertical(id="dialog"):
            yield Label("Add Environment")
            yield Label("Name:")
            yield Input(id="name", placeholder="e.g. personal")
            yield Label("Description:")
            yield Input(id="description", placeholder="e.g. Personal projects")
            with Horizontal(classes="buttons"):
                yield Button("Cancel", id="cancel")
                yield Button("Save", variant="primary", id="save")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "cancel":
            self.dismiss(False)
        elif event.button.id == "save":
            name = self.query_one("#name", Input).value.strip()
            desc = self.query_one("#description", Input).value.strip()
            if not name:
                self.notify("Name is required", severity="error")
                return
            add_environment(name, desc)
            self.dismiss(True)


class SetCredentialModal(ModalScreen[bool]):
    """Modal to set a credential for a server in an environment."""

    CSS = """
    SetCredentialModal {
        align: center middle;
    }
    #dialog {
        width: 65;
        height: auto;
        border: thick $accent;
        background: $surface;
        padding: 1 2;
    }
    #dialog Label { margin-top: 1; }
    #dialog Input, #dialog Select { margin-bottom: 1; }
    .buttons { height: 3; margin-top: 1; align: right middle; }
    .buttons Button { margin-left: 1; }
    """

    def compose(self) -> ComposeResult:
        config = load_config()
        env_options = [(n, n) for n in config.environments]
        server_options = [(n, n) for n in config.servers]

        with Vertical(id="dialog"):
            yield Label("Set Credential")
            yield Label("Environment:")
            yield Select(env_options, id="env_name")
            yield Label("Server:")
            yield Select(server_options, id="server_name")
            yield Label("Field name:")
            yield Input(id="field", placeholder="e.g. token")
            yield Label("Value:")
            yield Input(id="value", password=True, placeholder="secret value")
            with Horizontal(classes="buttons"):
                yield Button("Cancel", id="cancel")
                yield Button("Save", variant="primary", id="save")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "cancel":
            self.dismiss(False)
        elif event.button.id == "save":
            env_name = self.query_one("#env_name", Select).value
            server_name = self.query_one("#server_name", Select).value
            field = self.query_one("#field", Input).value.strip()
            value = self.query_one("#value", Input).value

            if not all([env_name, server_name, field, value]):
                self.notify("All fields are required", severity="error")
                return

            set_credential(str(env_name), str(server_name), field, value)
            self.dismiss(True)


class EnvironmentPane(Static):
    """Pane showing all configured environments."""

    def compose(self) -> ComposeResult:
        yield DataTable(id="env-table")
        with Horizontal(classes="buttons"):
            yield Button("Add Environment", variant="primary", id="add-env")
            yield Button("Set Credential", variant="warning", id="set-cred")
            yield Button("Remove Selected", variant="error", id="remove-env")

    def on_mount(self) -> None:
        self._refresh_table()

    def _refresh_table(self) -> None:
        table = self.query_one("#env-table", DataTable)
        table.clear(columns=True)
        table.add_columns("Name", "Description", "Configured Servers")
        table.cursor_type = "row"

        config = load_config()
        for name, env in config.environments.items():
            servers = ", ".join(env.credentials.keys()) if env.credentials else "-"
            table.add_row(name, env.description or "-", servers, key=name)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "add-env":
            self.app.push_screen(AddEnvironmentModal(), callback=self._on_modal_dismiss)
        elif event.button.id == "set-cred":
            self.app.push_screen(SetCredentialModal(), callback=self._on_modal_dismiss)
        elif event.button.id == "remove-env":
            table = self.query_one("#env-table", DataTable)
            if table.cursor_row is not None and table.row_count > 0:
                row_key = table.get_row_at(table.cursor_row)
                name = str(row_key[0])
                remove_environment(name)
                self._refresh_table()

    def _on_modal_dismiss(self, result: bool) -> None:
        if result:
            self._refresh_table()
