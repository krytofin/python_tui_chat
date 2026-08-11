
import asyncio
import json
from typing import Type

from textual.app import App, ComposeResult, CSSPathType, Driver
from textual.containers import Center, Middle, VerticalScroll, Horizontal
from textual.screen import Screen
from textual.widgets import Button, Footer, Header, Input, Static


# --- SCREEN 1: Connection & Setup Screen ---
class ConnectionScreen(Screen):
    """Screen for gathering connection details."""

    def compose(self) -> ComposeResult:
        yield Header()
        with Center():
            with Middle():
                yield Static("Enter Connection Details:")
                yield Input(placeholder="Your Name...", id="name_input", value="User1")
                yield Input(placeholder="Server IP...", id="ip_input", value="127.0.0.1")
                yield Input(placeholder="Port...", id="port_input", value="8888")
                yield Button("Connect & Start Chat", id="connect_btn", variant="primary")
                yield Static("", id="error_msg")
        yield Footer()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "connect_btn":
            self.process_connection()

    def process_connection(self) -> None:
        name = self.query_one("#name_input", Input).value.strip()
        ip = self.query_one("#ip_input", Input).value.strip()
        port_str = self.query_one("#port_input", Input).value.strip()

        if not name or not ip or not port_str:
            self.query_one("#error_msg", Static).update("[red]All fields are required.[/red]")
            return

        try:
            port = int(port_str)
        except ValueError:
            self.query_one("#error_msg", Static).update("[red]Port must be a number.[/red]")
            return

        self.app.push_screen(MainChatScreen(user_name=name, server_ip=ip, server_port=port))


# --- SCREEN 2: Live Chat Interface Screen ---
class MainChatScreen(Screen):
    """A real-time chat interface displaying a message history log and a message input dock."""
    
    CSS = """
    #scroll_container {
        height: 1fr;
        border: solid green;
        margin-bottom: 1;
    }
    #input_row {
        height: 3;
    }
    #chat_input {
        width: 4fr;
    }
    #send_btn {
        width: 1fr;
    }
    """

    def __init__(self, user_name: str, server_ip: str, server_port: int) -> None:
        super().__init__()
        self.user_name = user_name
        self.server_ip = server_ip
        self.server_port = server_port
        
        self.reader: asyncio.StreamReader | None = None
        self.writer: asyncio.StreamWriter | None = None

    def compose(self) -> ComposeResult:
        yield Header()
        
        with VerticalScroll(id="scroll_container"):
            yield Static("Connecting to room...\n", id="text_display")
            
        with Horizontal(id="input_row"):
            yield Input(placeholder="Type a message here...", id="chat_input")
            yield Button("Send", id="send_btn", variant="success")
            
        yield Footer()

    async def on_mount(self) -> None:
        text_widget = self.query_one("#text_display", Static)
        try:
            self.reader, self.writer = await asyncio.open_connection(self.server_ip, self.server_port)
            text_widget.update(f"[green]Connected to server! Welcome to the chat room, {self.user_name}.[/green]\n")
            
            self.run_worker(self.listen_to_server())
            self.query_one("#chat_input", Input).focus()
        except Exception as e:
            text_widget.update(f"[red]Connection failed:[/red]\n{str(e)}\n\nPress 'Q' to quit.")

    async def listen_to_server(self) -> None:
        """Asynchronously updates chat history when a JSON message line comes in."""
        text_widget = self.query_one("#text_display", Static)
        container = self.query_one("#scroll_container", VerticalScroll)

        try:
            while self.reader and not self.reader.at_eof():
                line_bytes = await self.reader.readline()
                if not line_bytes:
                    break

                line_str = line_bytes.decode('utf-8').strip()
                if not line_str:
                    continue

                try:
                    data = json.loads(line_str)
                    sender = data.get("sender", "Unknown")
                    message = data.get("message", "")
                    
                    # Formats your own incoming broadcasted messages as "You"
                    if sender == self.user_name:
                        display_name = "[b][green]You[/green][/b]"
                    else:
                        display_name = f"<{sender}>"
                    
                    current_text = str(text_widget.content)
                    text_widget.update(f"{current_text}\n{display_name}: {message}")
                    container.scroll_end(animate=True)

                except json.JSONDecodeError:
                    current_text = str(text_widget.content)
                    text_widget.update(f"{current_text}\n[yellow][System Log Exception: Failed to decode JSON][/yellow]")
                    container.scroll_end(animate=True)

        except asyncio.CancelledError:
            pass
        finally:
            current_text = str(text_widget.content)
            text_widget.update(f"{current_text}\n[red]Disconnected from chat host.[/red]")

    async def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "send_btn":
            await self.send_chat_message()

    async def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id == "chat_input":
            await self.send_chat_message()

    async def send_chat_message(self) -> None:
        input_widget = self.query_one("#chat_input", Input)
        message_text = input_widget.value.strip()
        
        if not message_text or not self.writer:
            return

        payload = {
            "sender": self.user_name,
            "message": message_text
        }

        try:
            json_str = json.dumps(payload) + "\n"
            self.writer.write(json_str.encode('utf-8'))
            await self.writer.drain()
            
            input_widget.value = ""
        except Exception as e:
            text_widget = self.query_one("#text_display", Static)
            text_widget.update(f"{str(text_widget.content)}\n[red]Error transmitting packet: {e}[/red]")

    async def on_unmount(self) -> None:
        if self.writer:
            self.writer.close()
            await self.writer.wait_closed()


# --- MAIN ENTRY APPLICATION ---
class ChatApp(App):
    def __init__(self, driver_class: Type[Driver] | None = None, css_path: CSSPathType | None = None, watch_css: bool = False, ansi_color: bool | None = None):
        super().__init__(driver_class, css_path, watch_css, ansi_color)

    BINDINGS = [("q", "quit", "Quit")]

    def on_mount(self) -> None:
        self.push_screen(ConnectionScreen())


if __name__ == "__main__":
    app = ChatApp()
    app.run()
