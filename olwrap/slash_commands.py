import re
import pyperclip
from datetime import datetime
from pathlib import Path

from olwrap.ui import print_success, print_error, print_warning, print_info, print_table, console
from olwrap.exceptions import ExitChat, SwitchAgent
from olwrap.history import (save_session, load_session, list_sessions, 
                            delete_session, SessionNotFoundError, HistoryCorruptedError)

RE_CODE_BLOCK = re.compile(r"```(?:(\w+))?\n(.*?)```", re.DOTALL)

def _require_response(last_response):
    if not last_response:
        print_warning("No previous response to act on.")
        return None
    return last_response

def _extract_code_blocks(text: str) -> list[tuple[str, str]]:
    """Return list of (language, code) pairs from fenced code blocks."""
    return RE_CODE_BLOCK.findall(text)

def _write_file(content: str, path: str | None, default_label: str) -> None:
    if path:
        dest = Path(path)
    else:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        dest = Path(f"{default_label}_{timestamp}.txt")
    dest.write_text(content)
    print_success(f"Saved to {dest.resolve()}")

def _copy_text(text: str) -> None:
    try:
        pyperclip.copy(text)
        print_success("Copied to clipboard.")
    except pyperclip.PyperclipException as e:
        print_error(f"Clipboard error: {e}")

# /help

HELP_ROWS = [
    ["/help",                         "Show this help message."],
    ["/exit  /quit",                  "Exit and auto-save the session."],
    ["",                              ""],
    ["/agent list",                   "List all configured agents."],
    ["/agent show",                   "Show current agent config and system prompt preview."],
    ["/agent edit",                   "Open system-prompt file in your editor."],
    ["/agent switch <agent>",         "Switch to a different agent."],
    ["/agent reload",                 "Reload agent config from disk."],
    ["/<agent>",                      "Shortcut: instantly switch to a named agent."],
    ["",                              ""],
    ["/session list",                 "List all saved sessions for this agent."],
    ["/session save",                 "Checkpoint (save) the current session."],
    ["/session load <name>",          "Load a saved session (replaces current history)."],
    ["/session delete <name>",        "Delete a saved session."],
    ["/session rename <old> <new>",   "Rename a saved session."],
    ["/session info",                 "Show info about the current session."],
    ["",                              ""],
    ["/model info",                   "Show current model details."],
    ["/model switch <model>",         "Switch the model for this session."],
    ["",                              ""],
    ["/response copy",                "Copy the last response to the clipboard."],
    ["/response save [file]",         "Save the last response to a file."],
    ["/response view",                "Re-display the last response."],
    ["",                              ""],
    ["/code list",                    "List code blocks in the last response."],
    ["/code copy [n]",                "Copy all (or nth) code block to clipboard."],
    ["/code save [n] [file]",         "Save all (or nth) code block to a file."],
    ["",                              ""],
    ["/retry",                        "Regenerate the last assistant response."],
    ["/stats",                        "Show session statistics."],
    ["/export [file]",                "Export full conversation to a Markdown file."],
]

def cmd_help(**_kwargs):
    print_table(HELP_ROWS, ["COMMAND", "DESCRIPTION"])

# /exit

def cmd_exit(**_kwargs):
    raise ExitChat()

# /agent

def cmd_agent(subcommand: str | None, args: list[str], *, agent_name: str, **kwargs):
    sub = (subcommand or "").lower()

    if sub == "list":
        from olwrap.agents import AGENTS
        rows = []
        for key in AGENTS.names():
            a = AGENTS.get(key)
            rows.append([key, a.name, a.model, a.colour])
        print_table(rows, ["KEY", "DISPLAY NAME", "MODEL", "COLOUR"])

    elif sub == "show":
        from olwrap.agents import AGENTS
        if agent_name not in AGENTS:
            print_error(f"Agent '{agent_name}' not found.")
            return
        a = AGENTS.get(agent_name)
        console.print(f"\n[bold]Key:[/bold]    {agent_name}")
        console.print(f"[bold]Name:[/bold]   {a.name}")
        console.print(f"[bold]Model:[/bold]  {a.model}")
        console.print(f"[bold]Colour:[/bold] {a.colour}")
        if a.options:
            for k, v in a.options.items():
                console.print(f"  {k}: {v}")
        preview = a.system_prompt.replace("\n", " ")[:120]
        if len(a.system_prompt) > 120:
            preview += "…"
        console.print(f"[bold]Prompt:[/bold] {preview}\n")

    elif sub == "edit":
        import subprocess, time
        from olwrap.agents import AGENTS
        from olwrap.paths import get_agent_sysprompt_file
        prompt_file = get_agent_sysprompt_file(agent_name)
        editor = "nano"
        print_info(f"Opening {prompt_file} …")
        time.sleep(0.3)
        try:
            subprocess.run([editor, str(prompt_file)], check=True)
        except Exception:
            subprocess.run(["nano", str(prompt_file)])
        AGENTS.reload()
        print_success("Agent reloaded.")

    elif sub == "switch":
        if not args:
            print_warning("Usage: /agent switch <agent-name>")
            return
        raise SwitchAgent(args[0])

    elif sub == "reload":
        from olwrap.agents import AGENTS
        AGENTS.reload()
        print_success("Agent registry reloaded.")

    else:
        print_warning("Usage: /agent  list | show | edit | switch <agent> | reload")

# /session

def cmd_session(subcommand: str | None, args: list[str], *, agent_name: str, 
                session_name: str, model: str, messages: list, **kwargs):
    sub = (subcommand or "").lower()

    if sub == "list":
        sessions = list_sessions(agent_name)
        if not sessions:
            print_info("No saved sessions for this agent.")
            return
        rows = [[s["session_name"], s["model"], str(s["message_count"]), s["updated_at"]] for s in sessions]
        print_table(rows, ["NAME", "MODEL", "MESSAGES", "LAST ACTIVE"])

    elif sub == "save":
        try:
            path = save_session(agent_name, session_name, model, messages, overwrite=True)
            print_success(f"Session '{session_name}' saved to {path}.")
        except Exception as e:
            print_error(f"Could not save: {e}")

    elif sub == "load":
        if not args:
            print_warning("Usage: /session load <session-name>")
            return
        target = args[0]
        try:
            loaded_msgs, loaded_model = load_session(agent_name, target)
            # Splice loaded history into live messages list in-place
            messages.clear()
            messages.extend(loaded_msgs)
            print_success(f"Session '{target}' loaded ({len(loaded_msgs)} messages).")
        except SessionNotFoundError:
            print_error(f"Session '{target}' not found.")
        except HistoryCorruptedError as e:
            print_error(str(e))

    elif sub == "delete":
        if not args:
            print_warning("Usage: /session delete <session-name>")
            return
        target = args[0]
        try:
            delete_session(agent_name, target)
            print_success(f"Session '{target}' deleted.")
        except SessionNotFoundError as e:
            print_error(str(e))

    elif sub == "rename":
        if len(args) < 2:
            print_warning("Usage: /session rename <old-name> <new-name>")
            return
        old, new = args[0], args[1]
        from olwrap.paths import get_agent_history_directory
        old_path = get_agent_history_directory(agent_name) / f"{old}.json"
        new_path = get_agent_history_directory(agent_name) / f"{new}.json"
        if not old_path.exists():
            print_error(f"Session '{old}' not found.")
            return
        if new_path.exists():
            print_error(f"A session named '{new}' already exists.")
            return
        old_path.rename(new_path)
        print_success(f"Renamed '{old}' → '{new}'.")

    elif sub == "info":
        non_system = [m for m in messages if m.get("role") != "system"]
        from olwrap.history import estimate_tokens
        tokens = estimate_tokens(messages)
        console.print(f"\n[bold]Agent:[/bold]    {agent_name}")
        console.print(f"[bold]Session:[/bold]  {session_name}")
        console.print(f"[bold]Model:[/bold]    {model}")
        console.print(f"[bold]Messages:[/bold] {len(non_system)}")
        console.print(f"[bold]~Tokens:[/bold]  {tokens:,}\n")

    else:
        print_warning("Usage: /session  list | save | load <name> | delete <name> | rename <old> <new> | info")

# /model

def cmd_model(subcommand: str | None, args: list[str], *, model: str, messages: list, **kwargs):
    sub = (subcommand or "").lower()

    if sub == "info":
        from olwrap.client import client
        from olwrap.history import get_context_window
        ctx = get_context_window(model)
        console.print(f"\n[bold]Model:[/bold]   {model}")
        console.print(f"[bold]Context:[/bold] {ctx:,}" if ctx else "[bold]Context:[/bold] unknown")
        # show options if available via kwargs
        agent_opts = kwargs.get("agent_options", {})
        if agent_opts:
            for k, v in agent_opts.items():
                console.print(f"  {k}: {v}")
        console.print()

    elif sub == "switch":
        if not args:
            print_warning("Usage: /model switch <model-name>")
            return
        new_model = args[0]
        from olwrap.exceptions import SwitchModel
        raise SwitchModel(new_model)

    else:
        print_warning("Usage: /model  info | switch <model>")

# /response

def cmd_response(subcommand: str | None, args: list[str], *, last_response, **kwargs):
    sub = (subcommand or "").lower()
    text = _require_response(last_response)
    if text is None:
        return

    if sub == "copy":
        _copy_text(text)

    elif sub == "save":
        _write_file(text, args[0] if args else None, "response")

    elif sub == "view":
        from olwrap.ui import Markdown, Panel
        from render_latex import latex_to_md
        console.print(Panel(Markdown(latex_to_md(text)), title="Last Response", border_style="dim"))

    else:
        print_warning("Usage: /response  copy | save [file] | view")

# /code

def cmd_code(subcommand: str | None, args: list[str], *, last_response, **kwargs):
    sub = (subcommand or "").lower()
    text = _require_response(last_response)
    if text is None:
        return

    blocks = _extract_code_blocks(text)   # list of (lang, code)

    if sub == "list":
        if not blocks:
            print_warning("No code blocks found in the last response.")
            return
        rows = [[str(i + 1), lang or "(none)", code[:60].replace("\n", " ") + ("…" if len(code) > 60 else "")]
                for i, (lang, code) in enumerate(blocks)]
        print_table(rows, ["#", "LANG", "PREVIEW"])

    elif sub == "copy":
        if not blocks:
            print_warning("No code blocks found in the last response.")
            return
        if args and args[0].isdigit():
            idx = int(args[0]) - 1
            if not (0 <= idx < len(blocks)):
                print_error(f"Block #{args[0]} does not exist (found {len(blocks)}).")
                return
            _copy_text(blocks[idx][1])
            print_success(f"Block #{args[0]} copied.")
        else:
            _copy_text("\n\n".join(code for _, code in blocks))
            print_success(f"{len(blocks)} code block(s) copied.")

    elif sub == "save":
        if not blocks:
            print_warning("No code blocks found in the last response.")
            return
        # /code save [n] [file]
        idx = None
        file_arg = None
        if args:
            if args[0].isdigit():
                idx = int(args[0]) - 1
                file_arg = args[1] if len(args) > 1 else None
            else:
                file_arg = args[0]

        if idx is not None:
            if not (0 <= idx < len(blocks)):
                print_error(f"Block #{idx + 1} does not exist (found {len(blocks)}).")
                return
            content = blocks[idx][1]
        else:
            content = "\n\n".join(code for _, code in blocks)

        _write_file(content, file_arg, "code")

    else:
        print_warning("Usage: /code  list | copy [n] | save [n] [file]")

# /retry

def cmd_retry(*, messages: list, **kwargs):
    """Remove the last assistant message so chat.py re-sends."""
    # Remove trailing assistant message(s) so the loop re-sends the last user turn.
    while messages and messages[-1].get("role") == "assistant":
        messages.pop()
    if not messages or messages[-1].get("role") != "user":
        print_warning("Nothing to retry.")
        return
    from olwrap.exceptions import RetryLast
    raise RetryLast()

# /stats

def cmd_stats(*, messages: list, session_name: str, **kwargs):
    from olwrap.history import estimate_tokens
    non_system = [m for m in messages if m.get("role") != "system"]
    user_msgs = [m for m in non_system if m.get("role") == "user"]
    asst_msgs = [m for m in non_system if m.get("role") == "assistant"]
    tokens = estimate_tokens(messages)
    console.print(f"\n[bold]Session:[/bold]          {session_name}")
    console.print(f"[bold]Total messages:[/bold]   {len(non_system)}")
    console.print(f"[bold]User messages:[/bold]    {len(user_msgs)}")
    console.print(f"[bold]Assistant messages:[/bold] {len(asst_msgs)}")
    console.print(f"[bold]~Tokens used:[/bold]     {tokens:,}\n")

# /export

def cmd_export(args: list[str], *, messages: list, session_name: str, agent_name: str, model: str, **kwargs):
    file_arg = args[0] if args else None
    lines = [f"# Session: {session_name}", f"**Agent:** {agent_name}  **Model:** {model}\n", "---\n"]
    for msg in messages:
        role = msg.get("role", "unknown")
        content = msg.get("content", "")
        if role == "system":
            lines.append(f"**[system]**\n\n{content}\n\n---\n")
        elif role == "user":
            lines.append(f"**You:** {content}\n")
        elif role == "assistant":
            lines.append(f"**Assistant:** {content}\n")
    _write_file("\n".join(lines), file_arg, f"export_{session_name}")

# Dispatch 

def _parse(user_input: str) -> tuple[str, str | None, list[str]]:
    """Return (namespace, subcommand, args) from a slash-command string."""
    parts = user_input.lstrip("/").split()
    namespace = parts[0] if parts else ""
    subcommand = parts[1] if len(parts) > 1 else None
    args = parts[2:]
    return namespace, subcommand, args


def handle_slash_command(user_input: str, last_response, agent_names, *, agent_name: str = "", 
                        session_name: str = "", model: str = "", messages: list | None = None, 
                        agent_options: dict | None = None) -> bool:
    if not user_input.startswith("/"):
        return False

    if messages is None:
        messages = []
    if agent_options is None:
        agent_options = {}

    token = user_input.strip()

    # /help
    if token == "/help":
        cmd_help()
        return True

    # /exit / /quit
    if token in ("/exit", "/quit"):
        cmd_exit()  # raises ExitChat

    namespace, subcommand, args = _parse(token)

    # agent-name shortcuts (/<agent>)
    # Only treat as agent switch if it's a bare single token and matches an agent
    if subcommand is None and namespace in agent_names:
        raise SwitchAgent(namespace)

    # namespaced commands
    ctx = dict(
        last_response=last_response,
        agent_name=agent_name,
        session_name=session_name,
        model=model,
        messages=messages,
        agent_options=agent_options
    )

    if namespace == "agent":
        cmd_agent(subcommand, args, **ctx)
    elif namespace == "session":
        cmd_session(subcommand, args, **ctx)
    elif namespace == "model":
        cmd_model(subcommand, args, **ctx)
    elif namespace == "response":
        cmd_response(subcommand, args, **ctx)
    elif namespace == "code":
        cmd_code(subcommand, args, **ctx)
    elif namespace == "retry":
        cmd_retry(**ctx)
    elif namespace == "stats":
        cmd_stats(**ctx)
    elif namespace == "export":
        cmd_export(([subcommand] + args) if subcommand else args, **ctx)
    else:
        print_warning(f"Unknown command: {token}  (type /help for a list of commands)")

    return True