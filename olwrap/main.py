#!/usr/bin/env python3

from olwrap.cli import CLI
from olwrap.command_functions import (
    # model
    cmd_model_list,
    # agent
    cmd_agent_list,
    cmd_agent_show,
    cmd_agent_edit,
    cmd_agent_validate,
    cmd_agent_create,
    cmd_agent_delete,
    # chat
    cmd_chat,
    # session
    cmd_session_list,
    cmd_session_show,
    cmd_session_delete,
    cmd_session_clear,
)


def main():
    parser = CLI()
    args = parser.parse_args()

    # ── model ──────────────────────────────────────────────────────────────
    if args.command == "model":
        if args.model_command == "list" or args.model_command is None:
            cmd_model_list()
        else:
            parser.parse_args(["model", "--help"])

    # ── agent ──────────────────────────────────────────────────────────────
    elif args.command == "agent":
        if args.agent_command == "list" or args.agent_command is None:
            cmd_agent_list()
        elif args.agent_command == "create":
            cmd_agent_create()
        elif args.agent_command == "show":
            cmd_agent_show(args.agent)
        elif args.agent_command == "edit":
            cmd_agent_edit(args.agent)
        elif args.agent_command == "validate":
            cmd_agent_validate(args.agent)
        elif args.agent_command == "delete":
            cmd_agent_delete(args.agents)
        else:
            parser.parse_args(["agent", "--help"])

    # ── chat ───────────────────────────────────────────────────────────────
    elif args.command == "chat":
        cmd_chat(
            agent_name=args.agent,
            prompt=getattr(args, "prompt", None),
            session=getattr(args, "session", None),
        )

    # ── session ────────────────────────────────────────────────────────────
    elif args.command == "session":
        if args.session_command == "list" or args.session_command is None:
            cmd_session_list(args.agent)
        elif args.session_command == "show":
            cmd_session_show(args.agent, args.session)
        elif args.session_command == "delete":
            cmd_session_delete(args.agent, args.sessions)
        elif args.session_command == "clear":
            cmd_session_clear(args.agent)
        else:
            parser.parse_args(["session", "--help"])

    # ── no command ─────────────────────────────────────────────────────────
    else:
        parser.print_help()


if __name__ == "__main__":
    main()