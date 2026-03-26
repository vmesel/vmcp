"""vMCP TUI Application built with Textual."""

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.widgets import Footer, Header, TabbedContent, TabPane

from vmcp.tui.screens.env_list import EnvironmentPane
from vmcp.tui.screens.project_list import ProjectPane
from vmcp.tui.screens.server_list import ServerPane


class VmcpApp(App):
    """vMCP Configuration TUI."""

    TITLE = "vMCP - Virtual MCP Environments"
    BINDINGS = [
        Binding("q", "quit", "Quit"),
    ]
    CSS = """
    TabbedContent {
        height: 1fr;
    }
    """

    def compose(self) -> ComposeResult:
        yield Header()
        with TabbedContent():
            with TabPane("Servers", id="servers-tab"):
                yield ServerPane()
            with TabPane("Environments", id="envs-tab"):
                yield EnvironmentPane()
            with TabPane("Projects", id="projects-tab"):
                yield ProjectPane()
        yield Footer()
