from __future__ import annotations
import sys, time
from typing import Callable

try:
    from prompt_toolkit import PromptSession
    from prompt_toolkit.key_binding import KeyBindings
    from prompt_toolkit.history import FileHistory
    from prompt_toolkit.styles import Style
    from prompt_toolkit.completion import WordCompleter
    from prompt_toolkit.formatted_text import HTML
    PROMPT_OK = True
except Exception:
    PROMPT_OK = False

try:
    from rich.console import Console
    from rich.markdown import Markdown
    from rich.panel import Panel
    RICH_OK = True
except Exception:
    RICH_OK = False

console = Console() if RICH_OK else None
IS_TTY = sys.stdin.isatty()

def _banner():
    if RICH_OK:
        console.print(Panel(f"[b]CodeCompanion Chat[/b]  •  {time.strftime('%Y-%m-%d %H:%M:%S')}", expand=False, border_style="cyan"))
    else:
        print("=== CodeCompanion Chat ===")

def run_chat(handle_input: Callable[[str], str | None]) -> int:
    _banner()
    if not PROMPT_OK or not IS_TTY:
        print("(lite mode) prompt_toolkit unavailable or no TTY. Using simple input().")
        while True:
            try:
                msg = input("\n> ")
            except (EOFError, KeyboardInterrupt):
                return 0
            msg = msg.strip()
            if not msg: 
                continue
            if msg in ("/exit","exit","quit",":q"):
                return 0
            out = handle_input(msg) or ""
            print(out)
        return 0

    kb = KeyBindings()
    @kb.add("enter")
    def _(event): 
        if event.app.current_buffer.validate_and_handle(): 
            pass
    @kb.add("s-enter")
    def _(event): 
        event.app.current_buffer.insert_text("\\n")
    @kb.add("c-l")
    def _(event): 
        event.app.renderer.clear()

    hist = FileHistory(".cc/.chat_history")
    style = Style.from_dict({"prompt":"bold cyan","bottom-toolbar":"italic #888888"})
    completer = WordCompleter(["/exit","/help","/clear","/history"], ignore_case=True)

    session = PromptSession(
        message=HTML('<prompt>✦ Instruction</prompt>\\n'),
        multiline=True,
        key_bindings=kb,
        history=hist,
        completer=completer,
        style=style,
        bottom_toolbar=lambda: "Shift+Enter=newline · Enter=send · /exit to quit",
    )

    while True:
        try:
            text = session.prompt()
        except (EOFError, KeyboardInterrupt):
            return 0
        msg = (text or "").strip()
        if not msg:
            continue
        if msg in ("/exit","exit","quit",":q"):
            return 0
        reply = handle_input(msg) or ""
        if RICH_OK and reply.strip():
            try:
                console.print(Markdown(reply))
            except Exception:
                console.print(Panel(reply, border_style="green"))
        else:
            print(reply)