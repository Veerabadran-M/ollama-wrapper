import subprocess
import ollama
import yaml
import time
import os

from olwrap.paths import BIN_DIR, get_agent_config_file, get_agent_sysprompt_file
from olwrap.ui import print_table, ask_input, print_success, print_error, print_info, print_warning, console, Panel, Markdown
from olwrap.agents import Agent, AGENTS
from olwrap.chat import one_shot_chat, interactive_chat
from olwrap.history import list_sessions, load_session, delete_session, delete_all_sessions
from olwrap.exceptions import SessionNotFoundError, HistoryCorruptedError

# Agent shortcut command

def create_agent_command(agent_name: str) -> None:
    BIN_DIR.mkdir(parents=True, exist_ok=True)

    script_path = BIN_DIR / agent_name.capitalize()
    script_path.write_text(
        f"""#!/usr/bin/env bash

if [ $# -eq 0 ]; then
    exec olwrap chat {agent_name}
fi

if [[ "$1" != -* ]]; then
    exec olwrap chat {agent_name} --prompt "$*"
fi

exec olwrap chat {agent_name} "$@"
"""
    )

    os.chmod(script_path, 0o755)

# System-prompt editor

def edit_system_prompt(agent_name: str, editor: str) -> str:
    """Open the agent's system-prompt file in *editor* and return the content."""
    from olwrap.paths import get_agent_directory
    get_agent_directory(agent_name).mkdir(exist_ok=True)
    prompt_path = get_agent_sysprompt_file(agent_name)
    prompt_path.touch(exist_ok=True)
    try:
        subprocess.run([editor, str(prompt_path)], check=True)
    except (FileNotFoundError, subprocess.CalledProcessError):
        print_warning(f"Editor '{editor}' not found or failed, falling back to nano.")
        subprocess.run(["nano", str(prompt_path)])
    return prompt_path.read_text()

# model commands

def cmd_model_list() -> None:
    """List locally installed ollama models."""
    try:
        response = ollama.list()
    except Exception as e:
        print_error(f"Could not reach ollama: {e}")
        return
    rows = [
        [m.model, m.digest[:12], f"{m.size / (1000 ** 3):.1f} GB"]
        for m in response.models
    ]
    print_table(rows, ["NAME", "ID", "SIZE"])

# agent commands

def cmd_agent_list() -> None:
    """List all configured agents."""
    rows = []
    for agent_name in AGENTS.names():
        agent = AGENTS.get(agent_name)
        preview = agent.system_prompt.replace("\n", " ")[:80]
        if len(agent.system_prompt) > 80:
            preview += "…"
        rows.append([agent_name, agent.name, agent.model, agent.colour, preview])
    print_table(rows, ["KEY", "DISPLAY NAME", "MODEL", "COLOUR", "SYSTEM PROMPT"])

def cmd_agent_show(agent_name: str) -> None:
    """Show full configuration and system prompt for a single agent."""
    if agent_name not in AGENTS:
        print_error(f"Agent '{agent_name}' not found.")
        return

    agent = AGENTS.get(agent_name)
    config_file = get_agent_config_file(agent_name)

    console.print(f"\n[bold]Agent:[/bold] {agent_name}")
    console.print(f"[bold]Display name:[/bold] {agent.name}")
    console.print(f"[bold]Model:[/bold]        {agent.model}")
    console.print(f"[bold]Colour:[/bold]       {agent.colour}")
    console.print(f"[bold]Config file:[/bold]  {config_file}")

    if agent.options:
        console.print(f"[bold]Options:[/bold]")
        for k, v in agent.options.items():
            console.print(f"  {k}: {v}")

    console.print()
    console.print(
        Panel(
            agent.system_prompt or "[dim](no system prompt)[/dim]",
            title="System Prompt",
            border_style=agent.colour,
        )
    )

def cmd_agent_edit(agent_name: str) -> None:
    """Edit an existing agent's system prompt (and optionally its config)."""
    if agent_name not in AGENTS:
        print_error(f"Agent '{agent_name}' not found.")
        return

    editor = ask_input("Editor (default: nano): ").strip() or "nano"
    print_info("Opening system-prompt editor… (save & close when done)")
    time.sleep(0.5)
    new_prompt = edit_system_prompt(agent_name, editor)

    # Persist updated prompt and reload registry
    prompt_file = get_agent_sysprompt_file(agent_name)
    prompt_file.write_text(new_prompt)
    AGENTS.reload()
    print_success(f"Agent '{agent_name}' updated.")

    config_file = get_agent_config_file(agent_name)
    print_info(f"To change model or options, edit: {config_file}")

def cmd_agent_validate(agent_name: str) -> None:
    """Validate an agent's config file and system prompt."""
    if agent_name not in AGENTS:
        print_error(f"Agent '{agent_name}' not found.")
        return

    errors = []
    warnings = []

    config_file = get_agent_config_file(agent_name)
    prompt_file = get_agent_sysprompt_file(agent_name)

    # Config file checks
    if not config_file.exists():
        errors.append("Config file is missing.")
    else:
        try:
            with config_file.open() as f:
                cfg = yaml.safe_load(f) or {}

            for required_key in ("name", "colour", "model"):
                if not cfg.get(required_key):
                    errors.append(f"Config missing required field: '{required_key}'.")

            known_keys = {"name", "colour", "model", "options"}
            for key in cfg:
                if key not in known_keys:
                    warnings.append(f"Unknown config key: '{key}'.")

        except yaml.YAMLError as e:
            errors.append(f"Config YAML parse error: {e}")

    # System prompt checks
    if not prompt_file.exists():
        warnings.append("System prompt file is missing (agent will use an empty prompt).")
    elif not prompt_file.read_text().strip():
        warnings.append("System prompt is empty.")

    # Model reachability (best-effort)
    agent = AGENTS.get(agent_name)
    try:
        available = [m.model for m in ollama.list().models]
        if agent.model not in available:
            warnings.append(
                f"Model '{agent.model}' not found in the local ollama library. "
                "Is it pulled?"
            )
    except Exception:
        warnings.append("Could not reach ollama to verify the model.")

    # Report
    if errors:
        for msg in errors:
            print_error(f"  ERROR:   {msg}")
    if warnings:
        for msg in warnings:
            print_warning(f"  WARNING: {msg}")
    if not errors and not warnings:
        print_success(f"Agent '{agent_name}' looks valid.")
    elif not errors:
        print_success(f"Agent '{agent_name}' is valid (with warnings above).")

def cmd_agent_create() -> None:
    """Interactively create a new agent."""
    agent_name = ask_input("Enter agent key (used in commands): ").strip().lower()

    if not agent_name:
        print_error("Agent key cannot be empty.")
        return

    if agent_name in AGENTS.names():
        print_error(f"Agent '{agent_name}' already exists.")
        return

    display_name = ask_input(f"Display name (default: {agent_name}): ").strip() or agent_name
    colour = ask_input("Display colour (e.g. green, #00aaff) [default: white]: ").strip() or "white"

    print_info("\nInstalled ollama models:")
    cmd_model_list()
    model = ask_input("Enter the ollama model to use: ").strip()

    if not model:
        print_error("Model name cannot be empty.")
        return

    editor = ask_input("Editor for system prompt (default: nano): ").strip() or "nano"
    print_info("Opening editor… (save & close when done)")
    time.sleep(1)
    system_prompt = edit_system_prompt(agent_name, editor)

    new_agent = Agent(
        name=display_name,
        colour=colour,
        model=model,
        system_prompt=system_prompt,
        options={}
    )
    AGENTS.add(agent_name, new_agent)
    create_agent_command(agent_name)

    config_path = get_agent_config_file(agent_name)
    print_success(f"\nAgent '{agent_name}' created successfully.")
    print_info(f"To set model parameters (e.g. temperature), edit: {config_path}")

def cmd_agent_delete(agent_names: list[str]) -> None:
    """Delete one or more agents."""
    for agent_name in agent_names:
        if agent_name not in AGENTS.names():
            print_error(f"Agent '{agent_name}' not found.")
            continue

        AGENTS.delete(agent_name)

        shortcut = BIN_DIR / agent_name.capitalize()
        if shortcut.exists():
            shortcut.unlink()

        print_success(f"Agent '{agent_name}' deleted.")

# chat commands

def cmd_chat(agent_name: str, prompt: str | None, session: str | None) -> None:
    if prompt:
        one_shot_chat(agent_name, prompt)
    else:
        interactive_chat(agent_name, session_hint=session)

# session commands

def cmd_session_list(agent_name: str) -> None:
    if agent_name not in AGENTS.names():
        print_error(f"Agent '{agent_name}' not found.")
        return

    sessions = list_sessions(agent_name)
    if not sessions:
        print_info(f"No saved sessions for agent '{agent_name}'.")
        return

    rows = [[s["session_name"], s["model"], str(s["message_count"]), s["updated_at"]] for s in sessions]
    print_table(rows, ["SESSION", "MODEL", "MESSAGES", "LAST ACTIVE"])

def cmd_session_show(agent_name: str, session_name: str) -> None:
    """Print the full message history of a saved session."""
    if agent_name not in AGENTS.names():
        print_error(f"Agent '{agent_name}' not found.")
        return

    try:
        messages, model = load_session(agent_name, session_name)
    except SessionNotFoundError:
        print_error(f"Session '{session_name}' not found for agent '{agent_name}'.")
        return
    except HistoryCorruptedError as e:
        print_error(str(e))
        return

    agent = AGENTS.get(agent_name)
    console.print(f"\n[bold]Session:[/bold] {session_name}  [bold]Model:[/bold] {model}\n")

    for msg in messages:
        role = msg.get("role", "unknown")
        content = msg.get("content", "")

        if role == "system":
            console.print(Panel(content, title="[dim]system[/dim]", border_style="dim"))
        elif role == "user":
            console.print(Panel(Markdown(content), title="[bold]You[/bold]", border_style="cyan"))
        elif role == "assistant":
            console.print(
                Panel(
                    Markdown(content),
                    title=f"[bold]{agent.name.capitalize()}[/bold]",
                    border_style=agent.colour
                )
            )

def cmd_session_delete(agent_name: str, session_names: list[str]) -> None:
    if agent_name not in AGENTS.names():
        print_error(f"Agent '{agent_name}' not found.")
        return

    for sname in session_names:
        try:
            delete_session(agent_name, sname)
            print_success(f"Session '{sname}' deleted.")
        except SessionNotFoundError as e:
            print_error(str(e))

def cmd_session_clear(agent_name: str) -> None:
    if agent_name not in AGENTS.names():
        print_error(f"Agent '{agent_name}' not found.")
        return

    confirm = ask_input(f"Delete ALL sessions for '{agent_name}'? This cannot be undone. [y/N]: ").strip().lower()

    if confirm != "y":
        print_info("Aborted.")
        return

    count = delete_all_sessions(agent_name)
    print_success(f"Deleted {count} session(s) for agent '{agent_name}'.")