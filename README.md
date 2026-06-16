# olwrap

A CLI wrapper for [ollama](https://ollama.com) models with persistent agents, named chat sessions, and rich terminal output.

## Installation

```bash
pip install -e .
```

This installs the `olwrap` entry-point on your PATH.

## Command reference

```
olwrap
├── model
│   └── list                          List locally installed ollama models
│
├── agent
│   ├── list                          List all configured agents
│   ├── create                        Create a new agent interactively
│   ├── show   <agent>                Show full config and system prompt
│   ├── edit   <agent>                Edit an agent's system prompt
│   ├── validate <agent>              Validate an agent's config
│   └── delete <agent>...             Delete one or more agents
│
├── chat <agent>
│   ├── (no flags)                    Start an interactive chat session
│   ├── --prompt  "..."   (-p)        One-shot prompt (no interactive session)
│   └── --session "..."   (-s)        Resume or create a named session directly
│
└── session
    ├── list   <agent>                List saved sessions for an agent
    ├── show   <agent> <session>      Print full message history of a session
    ├── delete <agent> <session>...   Delete one or more sessions
    └── clear  <agent>               Delete ALL sessions for an agent
```

## Quick start

```bash
# See available models
olwrap model list

# Create your first agent
olwrap agent create

# Chat interactively
olwrap chat myagent

# One-shot query
olwrap chat myagent --prompt "Explain merge sort in plain English"

# Jump straight into a named session
olwrap chat myagent --session work-notes

# Inspect a saved session
olwrap session show myagent work-notes
```

## In-chat slash commands

| Command                       | Description                                         |
| ----------------------------- | --------------------------------------------------- |
| `/help`                       | Show this help message                              |
| `/exit` or `/quit`            | Exit and auto-save the session                      |
| `/agent list`                 | List all configured agents                          |
| `/agent show`                 | Show current agent config and system prompt preview |
| `/agent edit`                 | Open the system prompt file in your editor          |
| `/agent switch <agent>`       | Switch to a different agent                         |
| `/agent reload`               | Reload agent config from disk                       |
| `/<agent>`                    | Shortcut: instantly switch to a named agent         |
| `/session list`               | List all saved sessions for this agent              |
| `/session save`               | Checkpoint (save) the current session               |
| `/session load <name>`        | Load a saved session (replaces current history)     |
| `/session delete <name>`      | Delete a saved session                              |
| `/session rename <old> <new>` | Rename a saved session                              |
| `/session info`               | Show info about the current session                 |
| `/model info`                 | Show current model details                          |
| `/model switch <model>`       | Switch the model for this session                   |
| `/response copy`              | Copy the last response to the clipboard             |
| `/response save [file]`       | Save the last response to a file                    |
| `/response view`              | Re-display the last response                        |
| `/code list`                  | List code blocks in the last response               |
| `/code copy [n]`              | Copy all (or the nth) code block to the clipboard   |
| `/code save [n] [file]`       | Save all (or the nth) code block to a file          |
| `/retry`                      | Regenerate the last assistant response              |
| `/stats`                      | Show session statistics                             |
| `/export [file]`              | Export the full conversation to a Markdown file     |

## Project layout

```
repo/
├── olwrap/
│   ├── __init__.py
│   ├── agents.py           Agent registry and dataclass
│   ├── chat.py             Interactive and one-shot chat logic
│   ├── cli.py              Argument parser
│   ├── client.py           Ollama client singleton
│   ├── command_functions.py  CLI command implementations
│   ├── exceptions.py       Custom exception hierarchy
│   ├── history.py          Session persistence
│   ├── main.py             Entry-point dispatcher
│   ├── paths.py            Filesystem paths
│   ├── render_latex.py     LaTeX → Unicode rendering
│   ├── slash_commands.py   In-chat slash command handlers
│   └── ui.py               Rich console helpers
├── pyproject.toml
├── README.md
└── LICENSE
```

## Configuration

Agent configs live in `~/.ollama_wrapper/agents/<key>/agent-config.yaml`:

```yaml
name: My Coder
colour: green
model: llama3.2
options:
  temperature: 0.7
  num_ctx: 8192
```

The system prompt is stored separately in `system-prompt.txt` in the same directory.