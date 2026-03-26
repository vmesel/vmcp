"""Project binding management pane for the TUI."""

from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, DataTable, Input, Label, Select, Static

from vmcp.config.store import bind_project, load_config, list_servers
from vmcp.generator.mcp_json import write_mcp_json


class AddProjectModal(ModalScreen[bool]):
    """Modal to bind a project directory to an environment."""

    CSS = """
    AddProjectModal {
        align: center middle;
    }
    #dialog {
        width: 70;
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

        with Vertical(id="dialog"):
            yield Label("Bind Project")
            yield Label("Directory (absolute path):")
            yield Input(id="directory", placeholder="/path/to/project")
            yield Label("Environment:")
            yield Select(env_options, id="env_name")
            yield Label("Servers (comma-separated names, or 'all'):")
            yield Input(id="servers", placeholder="github,sentry or all")
            with Horizontal(classes="buttons"):
                yield Button("Cancel", id="cancel")
                yield Button("Save", variant="primary", id="save")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "cancel":
            self.dismiss(False)
        elif event.button.id == "save":
            directory = self.query_one("#directory", Input).value.strip()
            env_name = self.query_one("#env_name", Select).value
            servers_str = self.query_one("#servers", Input).value.strip()

            if not directory or not env_name:
                self.notify("Directory and environment are required", severity="error")
                return

            if servers_str.lower() == "all":
                servers = list(list_servers().keys())
            else:
                servers = [s.strip() for s in servers_str.split(",") if s.strip()]

            bind_project(directory, str(env_name), servers)
            self.dismiss(True)


class ProjectPane(Static):
    """Pane showing all project bindings."""

    def compose(self) -> ComposeResult:
        yield DataTable(id="project-table")
        with Horizontal(classes="buttons"):
            yield Button("Bind Project", variant="primary", id="add-project")
            yield Button("Apply Selected", variant="success", id="apply-project")
            yield Button("Apply All", variant="warning", id="apply-all")

    def on_mount(self) -> None:
        self._refresh_table()

    def _refresh_table(self) -> None:
        table = self.query_one("#project-table", DataTable)
        table.clear(columns=True)
        table.add_columns("Directory", "Environment", "Servers")
        table.cursor_type = "row"

        config = load_config()
        for path, binding in config.projects.items():
            table.add_row(
                path,
                binding.environment,
                ", ".join(binding.servers),
                key=path,
            )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "add-project":
            self.app.push_screen(AddProjectModal(), callback=self._on_modal_dismiss)
        elif event.button.id == "apply-project":
            table = self.query_one("#project-table", DataTable)
            if table.cursor_row is not None and table.row_count > 0:
                row = table.get_row_at(table.cursor_row)
                path = str(row[0])
                try:
                    out = write_mcp_json(path)
                    self.notify(f"Generated {out}", severity="information")
                except Exception as e:
                    self.notify(f"Error: {e}", severity="error")
        elif event.button.id == "apply-all":
            config = load_config()
            for path in config.projects:
                try:
                    write_mcp_json(path)
                except Exception as e:
                    self.notify(f"Error for {path}: {e}", severity="error")
            self.notify("Applied all projects", severity="information")

    def _on_modal_dismiss(self, result: bool) -> None:
        if result:
            self._refresh_table()
