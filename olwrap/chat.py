from ollama import chat, ResponseError
import sys

from olwrap.ui import console, render_stream, print_error, print_info, print_warning, print_success, ask_input
from olwrap.agents import AGENTS
from olwrap.slash_commands import handle_slash_command
from olwrap.exceptions import (ExitChat, SwitchAgent, SwitchModel, RetryLast, SessionNotFoundError, 
                               SessionAlreadyExistsError, HistoryCorruptedError, ContextWindowWarning)
from olwrap.history import save_session, load_session, list_sessions, check_context_window


def prompt_session_name(agent_name: str, session_hint: str | None = None) -> tuple[str, list[dict]]:
    """
    Resolve which session to use.

    If *session_hint* is provided (via ``--session``):
      - load it if it exists, otherwise start a new session with that name.

    Otherwise, prompt the user interactively.
    Returns (session_name, initial_messages).
    """
    sessions = list_sessions(agent_name)

    # If a session specified
    if session_hint is not None:
        session_name = session_hint
        try:
            messages, _ = load_session(agent_name, session_name)
            print_success(f"Resumed session '{session_name}'.")
            return session_name, messages
        except SessionNotFoundError:
            print_info(f"No existing session '{session_name}'. Starting a new one.")
            return session_name, []
        except HistoryCorruptedError as e:
            print_warning(f"{e}  Starting a new session.")
            return session_name, []

    # If no session specified
    if sessions:
        print_info("\nSaved sessions for this agent:")
        for i, s in enumerate(sessions, 1):
            print_info(f"  [{i}] {s['session_name']}  ({s['message_count']} messages, last active {s['updated_at']})")
        print_info("  [N] Start a new session\n")

        choice = ask_input("Resume a session (enter name or N for new): ").strip()

        if choice.upper() != "N" and choice != "":
            session_name = choice
            if choice.isdigit():
                idx = int(choice) - 1
                if 0 <= idx < len(sessions):
                    session_name = sessions[idx]["session_name"]

            try:
                messages, _ = load_session(agent_name, session_name)
                print_success(f"Resumed session '{session_name}'.")
                return session_name, messages
            except SessionNotFoundError:
                print_warning(f"Session '{session_name}' not found. Starting a new session.")
            except HistoryCorruptedError as e:
                print_warning(f"{e}  Starting a new session.")

    # New session
    session_name = ask_input("Name this session (leave blank for a timestamp): ").strip()
    if not session_name:
        from datetime import datetime
        session_name = datetime.now().strftime("%Y%m%d_%H%M%S")

    session_names = [session["session_name"] for session in sessions]
    if session_name in session_names:
        raise SessionAlreadyExistsError(session_name)

    return session_name, []

def warn_context(model: str, messages: list[dict]) -> None:
    try:
        used, limit = check_context_window(model, messages)
        if limit:
            pct = used / limit * 100
            if pct >= 80:
                print_warning(f"Context usage: {used:,} / {limit:,} tokens ({pct:.1f}%)  — consider starting a new session soon.")
    except ContextWindowWarning as e:
        print_warning(str(e))
        print_warning(
            "The conversation has exceeded the model's context window. "
            "Older messages may be truncated by the model. "
            "Save this session and start a new one to keep full context."
        )

def autosave(agent_name: str, session_name: str, model: str, messages: list[dict]) -> None:
    try:
        save_session(agent_name, session_name, model, messages, overwrite=True)
        print_info(f"Session '{session_name}' saved.")
    except Exception as e:
        print_warning(f"Could not auto-save session: {e}")

def one_shot_chat(agent_name: str, question: str) -> None:
    try:
        agent = AGENTS.get(agent_name)

        stream = chat(
            model=agent.model,
            messages=[
                {"role": "system", "content": agent.system_prompt},
                {"role": "user",   "content": question},
            ],
            options=agent.options,
            stream=True
        )

        render_stream(stream, agent, one_shot=True)

    except ResponseError as e:
        print_error(f"Model error: {e}")
    except KeyError:
        print_error(f"No agent named '{agent_name}' was found.")
    except KeyboardInterrupt:
        print_error("Interrupted.")
        sys.exit(0)

def interactive_chat(agent_name: str, session_hint: str | None = None) -> None:
    try:
        agent = AGENTS.get(agent_name)
    except KeyError:
        print_error(f"No agent named '{agent_name}' was found.")
        return

    console.print(f"\nChat session with {agent.name}", style=f"bold {agent.colour}")

    # Session setup
    session_name, loaded_messages = prompt_session_name(agent_name, session_hint)
    console.print(f"Session: [bold]{session_name}[/bold]\n", style=agent.colour)

    system_message = {"role": "system", "content": agent.system_prompt}

    if loaded_messages:
        messages = [system_message] + [m for m in loaded_messages if m.get("role") != "system"]
    else:
        messages = [system_message]

    # active_model may diverge from agent.model if the user runs /model switch
    active_model: str = agent.model
    last_response: str | None = None

    # Chat loop
    while True:
        try:
            user_content = ask_input("> You: ")

            if not user_content.strip():
                continue

            if user_content.startswith("/"):
                try:
                    handle_slash_command(
                        user_content,
                        last_response,
                        AGENTS.names(),
                        agent_name=agent_name,
                        session_name=session_name,
                        model=active_model,
                        messages=messages,
                        agent_options=agent.options
                    )
                except ExitChat:
                    autosave(agent_name, session_name, active_model, messages)
                    break
                except SwitchAgent as sw:
                    autosave(agent_name, session_name, active_model, messages)
                    print_info(f"Switching to agent: {sw.agent_name}")
                    interactive_chat(sw.agent_name)
                    break
                except SwitchModel as sm:
                    active_model = sm.model_name
                    print_success(f"Model switched to '{active_model}' for this session.")
                except RetryLast:
                    if not messages or messages[-1].get("role") != "user":
                        print_warning("Nothing to retry.")
                        continue
                    print_info("Retrying last message…")
                    stream = chat(
                        model=active_model,
                        messages=messages,
                        options=agent.options,
                        stream=True
                    )
                    last_response = render_stream(stream, agent)
                    messages.append({"role": "assistant", "content": last_response})
                    warn_context(active_model, messages)
                continue

            messages.append({"role": "user", "content": user_content})

            stream = chat(
                model=active_model,
                messages=messages,
                options=agent.options,
                stream=True
            )

            last_response = render_stream(stream, agent)
            messages.append({"role": "assistant", "content": last_response})

            warn_context(active_model, messages)

        except KeyboardInterrupt:
            autosave(agent_name, session_name, active_model, messages)
            print_error("Interrupted.")
            break

        except ResponseError as e:
            print_error(f"Model error: {e}")
            break