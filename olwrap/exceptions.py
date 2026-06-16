class OllamaWrapperError(Exception):
    """Base exception for all ollama-wrapper errors."""
    pass

# Chat flow

class ExitChat(OllamaWrapperError):
    """Raised to signal the user wants to leave the current chat session."""
    pass

class SwitchAgent(OllamaWrapperError):
    """Raised to signal a switch to a different agent mid-session."""
    def __init__(self, agent_name: str):
        self.agent_name = agent_name
        super().__init__(f"Switch to agent: {agent_name}")

class SwitchModel(OllamaWrapperError):
    """Raised to signal a model switch mid-session."""
    def __init__(self, model_name: str):
        self.model_name = model_name
        super().__init__(f"Switch to model: {model_name}")

class RetryLast(OllamaWrapperError):
    """Raised to signal that the last user turn should be re-sent."""
    pass

# Agent errors

class AgentError(OllamaWrapperError):
    """Base class for agent-related errors."""
    pass

class AgentNotFoundError(AgentError):
    """Raised when a requested agent does not exist."""
    def __init__(self, agent_name: str):
        self.agent_name = agent_name
        super().__init__(f"Agent '{agent_name}' not found.")

class AgentAlreadyExistsError(AgentError):
    """Raised when trying to create an agent that already exists."""
    def __init__(self, agent_name: str):
        self.agent_name = agent_name
        super().__init__(f"Agent '{agent_name}' already exists.")

# History / session errors 

class HistoryError(OllamaWrapperError):
    """Base class for history/session errors."""
    pass

class SessionNotFoundError(HistoryError):
    """Raised when a requested history session file does not exist."""
    def __init__(self, session_name: str):
        self.session_name = session_name
        super().__init__(f"Session '{session_name}' not found.")

class SessionAlreadyExistsError(HistoryError):
    """Raised when trying to save a session under a name that is already taken."""
    def __init__(self, session_name: str):
        self.session_name = session_name
        super().__init__(f"Session '{session_name}' already exists.")

class HistoryCorruptedError(HistoryError):
    """Raised when a session file cannot be parsed."""
    def __init__(self, session_name: str, reason: str = ""):
        self.session_name = session_name
        msg = f"Session '{session_name}' is corrupted and could not be loaded."
        if reason:
            msg += f" Reason: {reason}"
        super().__init__(msg)

# Context-window warning

class ContextWindowWarning(OllamaWrapperError):
    """
    Raised (or caught and surfaced as a warning) when the accumulated token
    count approaches or exceeds the model's context window.
    """
    def __init__(self, used: int, limit: int):
        self.used = used
        self.limit = limit
        pct = (used / limit * 100) if limit else 0
        super().__init__(f"Token usage {used:,} / {limit:,} ({pct:.1f}%) exceeds the context window.")