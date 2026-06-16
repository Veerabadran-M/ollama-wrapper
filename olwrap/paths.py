from pathlib import Path
import os

HOME = Path.home()

BIN_DIR = HOME / ".local" / "bin"

if str(BIN_DIR) not in os.environ["PATH"].split(":"):
    print(
        f"{BIN_DIR} is not in PATH. Add it to your shell configuration.\n"
        "Add 'export PATH='$HOME/.local/bin:$PATH'' inside your shell RC file."
    )

MASTER_DIR = HOME / ".ollama-wrapper"
AGENTS_DIR = MASTER_DIR / "agents"

MASTER_DIR.mkdir(parents=True, exist_ok=True)
AGENTS_DIR.mkdir(parents=True, exist_ok=True)

def get_agent_directory(agent_name: str) -> Path:
    return AGENTS_DIR / agent_name

def get_agent_history_directory(agent_name: str) -> Path:
    return get_agent_directory(agent_name) / "history"

def get_agent_config_file(agent_name: str) -> Path:
    return get_agent_directory(agent_name) / "agent-config.yaml"

def get_agent_sysprompt_file(agent_name: str) -> Path:
    return get_agent_directory(agent_name) / "system-prompt.txt"