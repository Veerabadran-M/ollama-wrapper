import argparse

def CLI():
    parser = argparse.ArgumentParser(prog="olwrap", description="CLI wrapper for ollama models with persistent agents and sessions.")

    sub = parser.add_subparsers(dest="command", metavar="COMMAND")

    # model
    model_p = sub.add_parser("model", help="Manage ollama models.")
    model_sub = model_p.add_subparsers(dest="model_command", metavar="SUBCOMMAND")
    model_sub.add_parser("list", help="List locally installed ollama models.")

    # agent
    agent_p = sub.add_parser("agent", help="Manage agents.")
    agent_sub = agent_p.add_subparsers(dest="agent_command", metavar="SUBCOMMAND")

    agent_sub.add_parser("list", help="List all agents.")
    agent_sub.add_parser("create", help="Create a new agent interactively.")

    agent_show = agent_sub.add_parser("show", help="Show full details for an agent.")
    agent_show.add_argument("agent", help="Agent key.")

    agent_edit = agent_sub.add_parser("edit", help="Edit an agent's system prompt and config.")
    agent_edit.add_argument("agent", help="Agent key.")

    agent_validate = agent_sub.add_parser("validate", help="Validate an agent's config.")
    agent_validate.add_argument("agent", help="Agent key.")

    agent_delete = agent_sub.add_parser("delete", help="Delete one or more agents.")
    agent_delete.add_argument("agents", nargs="+", metavar="AGENT", help="Agent key(s) to delete.")

    # chat
    chat_p = sub.add_parser("chat", help="Start a chat session with an agent.")
    chat_p.add_argument("agent", help="Agent key.")
    chat_p.add_argument("--prompt", "-p", metavar="PROMPT", help="One-shot prompt; prints the response and exits without entering the interactive loop.")
    chat_p.add_argument("--session", "-s", metavar="SESSION", help="Resume or create a named session (skips the interactive session picker).")

    # session
    session_p = sub.add_parser("session", help="Manage saved chat sessions.")
    session_sub = session_p.add_subparsers(dest="session_command", metavar="SUBCOMMAND")

    sess_list = session_sub.add_parser("list", help="List saved sessions for an agent.")
    sess_list.add_argument("agent", help="Agent key.")

    sess_show = session_sub.add_parser("show", help="Show the message history of a session.")
    sess_show.add_argument("agent", help="Agent key.")
    sess_show.add_argument("session", help="Session name.")

    sess_delete = session_sub.add_parser("delete", help="Delete one or more sessions.")
    sess_delete.add_argument("agent", help="Agent key.")
    sess_delete.add_argument("sessions", nargs="+", metavar="SESSION", help="Session name(s) to delete.")

    sess_clear = session_sub.add_parser("clear", help="Delete ALL sessions for an agent.")
    sess_clear.add_argument("agent", help="Agent key.")

    return parser