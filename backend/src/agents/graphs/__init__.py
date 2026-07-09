"""
Agent Graphs Package.

WHAT:
    Collection of specific agent implementations, each
    with its own system prompt and tool configuration.

WHY:
    - Specialization: Different agents for different tasks
    - Encapsulation: Each agent type in its own module
    - Extensibility: Easy to add new agent types

AGENT TYPES:
    - GeneralPurposeAgent: Versatile, default agent
    - DeveloperAgent: Code and technical tasks
    - ContentAgent: Content creation and marketing
    - CEOAgent: Business coordination and delegation
"""

from src.agents.graphs.general_purpose import GeneralPurposeAgent
from src.agents.graphs.developer import DeveloperAgent
from src.agents.graphs.content import ContentAgent
from src.agents.graphs.ceo import CEOAgent

__all__ = [
    "GeneralPurposeAgent",
    "DeveloperAgent",
    "ContentAgent",
    "CEOAgent",
]
