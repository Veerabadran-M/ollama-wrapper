# ollama-wrapper / olwrap

A terminal-based CLI wrapper around [Ollama](https://ollama.com) that turns raw local models into **persistent, configurable agents** with saved chat sessions, slash commands, streaming markdown/LaTeX rendering, and one-shot scripting support.

Instead of typing `ollama run llama3` and losing your conversation the moment you close the terminal, `olwrap` lets you define named agents (each with its own system prompt, model, color, and generation options), chat with them interactively or as one-off shell commands, and resume any past conversation by name.

---

## Table of Contents

1. [Overview](#overview)
2. [Installation](#installation)
3. [Getting Started](#getting-started)
4. [Command Reference](#command-reference)
5. [In-Chat Slash Commands](#in-chat-slash-commands)
6. [Agent & Session File Formats](#agent--session-file-formats)
7. [Project Structure](#project-structure)
8. [Advantages](#advantages)
9. [Limitations](#limitations)
10. [License](#license)

---

## Overview

`olwrap` is built around three concepts:

| Concept     | Description |
|-------------|-------------|
| **Agent**   | A named, reusable persona: a system prompt + an Ollama model + generation options (temperature, etc.) + a display colour. Stored on disk so it survives restarts. Managed via `olwrap agent ...` (see [Command Reference](#command-reference)). |
| **Session** | A saved conversation thread for a given agent. You can have many sessions per agent (e.g. `coder/debugging-session`, `coder/refactor-notes`) and resume any of them later. Managed via `olwrap session ...` or the in-chat `/session` command. |
| **Chat**    | The interactive (or one-shot) loop that streams model output live to the terminal, with Markdown and LaTeX rendering, and lets you issue [slash commands](#in-chat-slash-commands) mid-conversation. |

Everything is stored locally under `~/.ollama-wrapper/`, with no external server or database required beyond Ollama itself — see [Agent & Session File Formats](#agent--session-file-formats) for the on-disk layout.

What sets it apart from plain `ollama run`:

- Conversations and personas **persist** across terminal restarts instead of vanishing when you close the window.
- Output streams as **rendered Markdown** (via `rich`), with LaTeX math (`$...$`, `$$...$$`, `\(...\)`, `\[...\]`) converted to readable Unicode text rather than shown as raw markup.
- Each agent gets an **auto-generated shell shortcut** (e.g. `~/.local/bin/Coder`), so `Coder "explain this regex"` works from anywhere without the full `olwrap chat coder --prompt "..."` invocation.
- The chat loop tracks estimated **token usage against the model's real context window** and warns before older messages risk being truncated.

---

## Installation

### Prerequisites

- Python **3.11+**
- [Ollama](https://ollama.com) installed, running, and with at least one model pulled (e.g. `ollama pull llama3`)
- A Unix-like shell environment (the shortcut scripts and default editor fallback — `nano` — assume this)

### Install from source

```bash
git clone https://github.com/Veerabadran-M/ollama-wrapper.git
cd ollama-wrapper
pip install .
```

This installs the `olwrap` package and registers the `olwrap` console command (defined via the `[project.scripts]` entry point in `pyproject.toml`, pointing at `olwrap.main:main`).

### Editable / development install

```bash
pip install -e .
```

### PATH setup

Agent shortcut scripts (see [Overview](#overview)) are written to `~/.local/bin`. On first run, `olwrap` checks whether this directory is on your `PATH` and prints a warning with the fix if it isn't:

```bash
export PATH="$HOME/.local/bin:$PATH"
```

Add that line to your shell's RC file (`.bashrc`, `.zshrc`, etc.) to make agent shortcuts (like `Coder`) available globally.

### Dependencies

Installed automatically via `pyproject.toml`:

| Package | Purpose |
|---|---|
| `ollama` | Official Python client for talking to the local Ollama server |
| `rich` | Terminal rendering — live streaming panels, markdown, tables |
| `pylatexenc` | Converts LaTeX math into readable text/Unicode |
| `prompt_toolkit` | Styled, editable input prompts in the chat loop |
| `pyperclip` | Clipboard support for `/response copy` and `/code copy` |
| `PyYAML` | Reads/writes agent config files |

---

## Getting Started

### 1. Create your first agent

```bash
olwrap agent create
```

This walks you through an interactive wizard:
1. Agent **key** (used in commands, e.g. `coder`)
2. Display **name** (defaults to the key)
3. Display **colour** (any Rich-supported colour name or hex code)
4. Choice of **model** (it lists your locally installed Ollama models first)
5. **System prompt**, written in your editor (`nano` by default, or any editor you specify)

Once created, the agent's config lives at `~/.ollama-wrapper/agents/<key>/agent-config.yaml`, its system prompt at `~/.ollama-wrapper/agents/<key>/system-prompt.txt`, and a shortcut script is written to `~/.local/bin/<Key>`.

### 2. Chat with it

```bash
olwrap chat coder
```

You'll be prompted to resume a saved session or start a new one. Type normally to converse; type `/help` to see available in-chat commands.

### 3. Or use the shortcut

```bash
Coder "write a bash one-liner to find files over 100MB"
```

### 4. One-shot, non-interactive use

```bash
olwrap chat coder --prompt "explain this stack trace: ..."
```

Prints the streamed response and exits — no chat loop, no session prompt.

---

## Command Reference

### `olwrap model`

| Command | Description |
|---|---|
| `olwrap model list` | List all locally installed Ollama models with ID and size. |

### `olwrap agent`

| Command | Description |
|---|---|
| `olwrap agent list` | List all configured agents (key, name, model, colour, prompt preview). |
| `olwrap agent create` | Interactively create a new agent. |
| `olwrap agent show <agent>` | Show full config + system prompt for one agent. |
| `olwrap agent edit <agent>` | Open the agent's system prompt in an editor and reload it. |
| `olwrap agent validate <agent>` | Check the agent's config/prompt/model for problems. |
| `olwrap agent delete <agent> [agent2 ...]` | Delete one or more agents (and their shortcut scripts). |

### `olwrap chat`

```bash
olwrap chat <agent> [--prompt "..."] [--session <name>]
```

| Flag | Description |
|---|---|
| `--prompt`, `-p` | One-shot mode: send this prompt, print the response, exit. |
| `--session`, `-s` | Resume/create this named session, skipping the interactive picker. |

### `olwrap session`

| Command | Description |
|---|---|
| `olwrap session list <agent>` | List saved sessions for an agent (name, model, message count, last active). |
| `olwrap session show <agent> <session>` | Print the full message history of a session, nicely formatted. |
| `olwrap session delete <agent> <session> [session2 ...]` | Delete one or more sessions. |
| `olwrap session clear <agent>` | Delete **all** sessions for an agent (asks for confirmation). |

---

## In-Chat Slash Commands

Once inside `olwrap chat <agent>`, type `/help` to see the full list. Highlights:

| Command | Description |
|---|---|
| `/help` | Show the command list. |
| `/exit`, `/quit` | Save the session and leave. |
| `/agent list` \| `show` \| `edit` \| `switch <agent>` \| `reload` | Manage agents without leaving the chat. |
| `/<agent-key>` | Shortcut — instantly switch to that agent (auto-saves current session first). |
| `/session list` \| `save` \| `load <name>` \| `delete <name>` \| `rename <old> <new>` \| `info` | Manage the current agent's saved sessions. |
| `/model info` \| `switch <model>` | Inspect or temporarily change the model used for this session. |
| `/response copy` \| `save [file]` \| `view` | Act on the last assistant response. |
| `/code list` \| `copy [n]` \| `save [n] [file]` | Extract fenced code blocks from the last response. |
| `/retry` | Discard the last assistant reply and regenerate it. |
| `/stats` | Show message counts and estimated token usage for the session. |
| `/export [file]` | Export the full conversation to a Markdown file. |

Switching agents or exiting always auto-saves the current session first, so context is never silently lost.

---

## Agent & Session File Formats

Each agent lives under `~/.ollama-wrapper/agents/<key>/` as `agent-config.yaml`, `system-prompt.txt`, and a `history/` folder holding one JSON file per session:

```yaml
# agent-config.yaml
name: Coder
colour: cyan
model: llama3
options:
  temperature: 0.2
  top_p: 0.9
```

`options` maps directly onto Ollama's generation options and is passed through unchanged on every chat request. `olwrap agent validate` checks that `name`, `colour`, and `model` are present and flags unrecognised keys or an unreachable model.

```json
// history/debugging-session.json
{
  "session_name": "debugging-session",
  "agent": "coder",
  "model": "llama3",
  "created_at": "01/01/2026 12:00:00",
  "updated_at": "01/01/2026 12:30:00",
  "messages": [
    { "role": "system", "content": "..." },
    { "role": "user", "content": "..." },
    { "role": "assistant", "content": "..." }
  ]
}
```

Token usage for context-window warnings is estimated with a simple ~4-characters-per-token heuristic and compared against the model's real context length, read from Ollama's own metadata (`ollama show <model>`) where available.

---

## Project Structure

```
ollama-wrapper/
├── LICENSE
├── pyproject.toml
└── olwrap/
    ├── main.py              # Entry point; routes parsed CLI args to command handlers
    ├── cli.py                # argparse definitions for the whole command tree
    ├── command_functions.py  # Implementations of top-level CLI subcommands
    ├── chat.py                # Interactive & one-shot chat loops, session resolution
    ├── slash_commands.py     # All in-chat "/" commands and their dispatch logic
    ├── agents.py              # Agent dataclass + on-disk AgentRegistry (CRUD, reload)
    ├── history.py              # Session persistence, listing, token/context-window checks
    ├── paths.py                 # Central filesystem layout (~/.ollama-wrapper, ~/.local/bin)
    ├── ui.py                     # rich/prompt_toolkit helpers: streaming panels, tables, prompts
    ├── render_latex.py           # LaTeX → readable text/Unicode conversion for terminal display
    └── exceptions.py              # Custom exceptions used as control-flow signals (e.g. ExitChat)
```

A notable design choice: several control-flow transitions in the chat loop — exiting, switching agents, switching models, retrying — are implemented as **exceptions** (`ExitChat`, `SwitchAgent`, `SwitchModel`, `RetryLast`) raised from slash-command handlers and caught in `chat.py`. This keeps the slash-command dispatcher decoupled from the loop that owns the conversation state.

---

## Advantages

- **Zero external infrastructure** — everything runs against your local Ollama instance and the local filesystem; no cloud account, API key, or database server required.
- **True persistence** — unlike `ollama run`, conversations and agent personas survive terminal restarts, reboots, and reinstalls (as long as `~/.ollama-wrapper` is kept).
- **Fast context switching** — jump between differently-configured personas (different system prompts, models, even temperature settings) with a single slash command, without losing the previous agent's session.
- **Scriptable** — the `--prompt` flag and generated shortcut scripts make it trivial to call an agent from shell scripts, other CLI tools, or editor integrations.
- **Readable math and code in the terminal** — LaTeX is converted to legible Unicode instead of being dumped as raw markup, and code blocks can be extracted individually.
- **Self-validating** — `agent validate` catches broken configs and missing/unpulled models before you hit them mid-conversation.
- **Lightweight, auditable codebase** — a small, dependency-light Python package (no web framework, no heavy ORM) that's easy to read end-to-end and modify.
- **Safety net for long conversations** — proactive context-window warnings reduce the chance of silently losing early context to truncation.

---

## Limitations

- **Local-only, Ollama-only** — there is no support for remote/hosted LLM APIs (OpenAI, Anthropic, etc.); it is tightly coupled to the `ollama` Python client and a running local Ollama server.
- **Character-based token estimation** — the ~4-chars-per-token heuristic used for context-window warnings is an approximation, not an exact tokenizer count, so warnings can be somewhat off for non-English text or unusual formatting.
- **No built-in encryption** — agent configs and session histories are stored as plain YAML/JSON on disk with no encryption; anyone with filesystem access can read your conversation history and system prompts.
- **Single-user, single-machine** — there's no multi-user support, sync, or remote access; everything lives under one local home directory.
- **Editor dependency for prompt authoring/editing** — creating or editing a system prompt shells out to an external editor (`nano` by default), which requires a terminal editor to be available and interactive.
- **No streaming cancellation mid-response** — a response can be interrupted with `Ctrl+C`, but there's no dedicated "stop generating" command while a stream is in progress.
- **Clipboard features are platform-dependent** — `/response copy` and `/code copy` rely on `pyperclip`, which requires an appropriate clipboard mechanism to be available on the host OS (this can be flaky in headless/SSH environments).
- **No automated test suite included** — the project as packaged does not ship unit or integration tests, so correctness relies on manual verification.
- **Shortcut scripts are Bash-specific** — the generated per-agent shortcut commands are Bash scripts, so they assume a POSIX-ish shell environment; native Windows support is not provided.
- **No conversation branching** — sessions are strictly linear; there's no way to fork a conversation at an earlier point without manually duplicating the session file.

---