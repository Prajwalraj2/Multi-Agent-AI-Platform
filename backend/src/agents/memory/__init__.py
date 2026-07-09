"""
Agent Memory Package.

WHAT:
    Memory management for AI agents including episodic
    memory, knowledge base, and task context.

WHY:
    - Learning: Agents improve from experience
    - Context: Relevant information available
    - Continuity: State persists
"""

from src.agents.memory.manager import MemoryManager, get_memory_manager

__all__ = [
    "MemoryManager",
    "get_memory_manager",
]
