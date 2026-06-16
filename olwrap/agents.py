from dataclasses import dataclass
import shutil
import yaml

from olwrap.exceptions import AgentAlreadyExistsError, AgentNotFoundError
from olwrap.paths import (AGENTS_DIR, get_agent_directory, get_agent_config_file,
                           get_agent_sysprompt_file, get_agent_history_directory)

@dataclass
class Agent:
    name: str
    colour: str
    model: str
    system_prompt: str
    options: dict

class AgentRegistry:

    def __init__(self):
        self.agents = {}
        self.reload()

    def reload(self):
        agents = {}

        for agent_dir in AGENTS_DIR.iterdir():
            if not agent_dir.is_dir():
                continue

            config_file = get_agent_config_file(agent_dir.name)
            prompt_file = get_agent_sysprompt_file(agent_dir.name)

            if not config_file.exists():
                continue

            with config_file.open() as file:
                cfg = yaml.safe_load(file) or {}

            system_prompt = ""
            if prompt_file.exists():
                system_prompt = prompt_file.read_text()

            agents[agent_dir.name] = Agent(
                name=cfg["name"],
                colour=cfg["colour"],
                model=cfg["model"],
                system_prompt=system_prompt,
                options=cfg.get("options", {})
            )

        self.agents = agents

    def add(self, key, agent):
        if self.exists(key):
            raise AgentAlreadyExistsError(key)

        agent_dir = get_agent_directory(key)
        agent_dir.mkdir(parents=True, exist_ok=True)
        get_agent_history_directory(key).mkdir(parents=True, exist_ok=True)

        agent_config = {
            "name": agent.name,
            "colour": agent.colour,
            "model": agent.model,
            "options": agent.options
        }
        config_file = get_agent_config_file(key)
        with config_file.open("w") as file:
            yaml.safe_dump(agent_config, file, sort_keys=False, default_flow_style=False)

        prompt_file = get_agent_sysprompt_file(key)
        prompt_file.write_text(agent.system_prompt)

        self.reload()

    def delete(self, key):
        agent_dir = get_agent_directory(key)
        if not agent_dir.exists():
            raise AgentNotFoundError(key)
        shutil.rmtree(agent_dir)
        self.reload()

    def get(self, key):
        return self.agents[key]

    def exists(self, key):
        return key in self.agents

    def names(self):
        return self.agents.keys()

    def items(self):
        return self.agents.items()

    def values(self):
        return self.agents.values()

    def all(self):
        return self.agents

    def __getitem__(self, key):
        return self.agents[key]

    def __contains__(self, key):
        return key in self.agents

    def __iter__(self):
        return iter(self.agents)

    def __len__(self):
        return len(self.agents)

AGENTS = AgentRegistry()