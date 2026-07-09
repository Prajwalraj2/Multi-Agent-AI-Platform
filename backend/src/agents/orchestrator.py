"""
Agent Orchestrator - Central coordination of agent execution.

WHAT:
    The orchestrator is the entry point for running agents.
    It handles:
    - Agent instantiation based on configuration
    - Task execution with checkpointing
    - Multi-agent delegation and coordination
    - State persistence and recovery

WHY:
    - Single Entry Point: One place to run any agent
    - Coordination: Manage multi-agent workflows
    - Reliability: Handle failures and recovery
    - Monitoring: Track all agent executions

WHAT IT DOES:
    - Load agent configuration from database
    - Create agent instance with proper tools
    - Execute agent with checkpointing
    - Handle delegation between agents
    - Save results back to task
"""

from typing import Optional, Any, TYPE_CHECKING
from datetime import datetime
import structlog

from sqlalchemy.ext.asyncio import AsyncSession
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from src.config.settings import get_settings
from src.agents.state import AgentState, ExecutionStatus, state_to_dict
from src.agents.memory import get_memory_manager

if TYPE_CHECKING:
    from src.models import Agent, Task

logger = structlog.get_logger()
settings = get_settings()


class AgentOrchestrator:
    """
    Central orchestrator for agent execution.
    
    Usage:
        orchestrator = AgentOrchestrator(db_session)
        result = await orchestrator.run_task(task_id)
    """
    
    def __init__(self, db: AsyncSession):
        """
        Initialize the orchestrator.
        
        Args:
            db: Database session for queries and updates
        """
        self.db = db
        self.memory_manager = get_memory_manager()
        self._checkpointer: Optional[AsyncPostgresSaver] = None
    
    async def _get_checkpointer(self) -> Optional[AsyncPostgresSaver]:
        """
        Get or create the PostgreSQL checkpointer.
        
        The checkpointer enables pause/resume of agent execution.
        It stores the graph state in PostgreSQL.
        
        Returns None if checkpointer setup fails (allows execution without persistence).
        """
        if self._checkpointer is None:
            try:
                # Convert async URL to sync format for checkpointer
                db_url = settings.database_url.replace("postgresql+asyncpg", "postgresql")
                self._checkpointer = AsyncPostgresSaver.from_conn_string(db_url)
                await self._checkpointer.setup()
            except Exception as e:
                logger.warning(
                    "Failed to setup checkpointer, running without state persistence",
                    error=str(e),
                )
                return None
        return self._checkpointer
    
    async def run_task(
        self,
        task_id: str,
        agent_id: str,
        org_id: str,
        task_input: dict[str, Any],
        task_type: str = "manual",
    ) -> AgentState:
        """
        Run an agent for a specific task.
        
        This is the main entry point for task execution.
        
        Args:
            task_id: Task to execute
            agent_id: Agent configuration to use
            org_id: Organization context
            task_input: Input data for the task
            task_type: How the task was triggered
            
        Returns:
            Final agent state after execution
        """
        logger.info(
            "Orchestrator starting task",
            task_id=task_id,
            agent_id=agent_id,
            org_id=org_id,
        )
        
        try:
            # 1. Load agent configuration
            agent_config = await self._load_agent_config(agent_id)
            
            # 2. Create agent instance
            agent = self._create_agent(agent_config)
            
            # 3. Prepare context (RAG, memory)
            context = await self._prepare_context(
                task_input=task_input,
                org_id=org_id,
                agent_id=agent_id,
            )
            
            # 4. Merge context into task input
            enriched_input = {
                **task_input,
                "_context": context,
            }
            
            # 5. Get checkpointer for persistence (optional, skip for now)
            # checkpointer = await self._get_checkpointer()
            checkpointer = None  # Disable for initial testing
            
            # 6. Execute agent
            result = await agent.run(
                task_id=task_id,
                org_id=org_id,
                task_input=enriched_input,
                task_type=task_type,
                checkpointer=checkpointer,
            )
            
            # 7. Post-execution: save to memory if successful
            if result.get("status") == ExecutionStatus.COMPLETED:
                await self._save_to_memory(
                    agent_id=agent_id,
                    task_id=task_id,
                    org_id=org_id,
                    task_input=task_input,
                    result=result,
                )
            
            logger.info(
                "Orchestrator task completed",
                task_id=task_id,
                status=result.get("status"),
            )
            
            return result
            
        except Exception as e:
            logger.error(
                "Orchestrator task failed",
                task_id=task_id,
                error=str(e),
            )
            raise
    
    async def resume_task(
        self,
        task_id: str,
        agent_id: str,
        approval_response: Optional[dict] = None,
    ) -> AgentState:
        """
        Resume a paused task (e.g., after approval).
        
        Args:
            task_id: Task to resume
            agent_id: Agent configuration
            approval_response: User's approval decision (if any)
            
        Returns:
            Final agent state after resumption
        """
        logger.info(
            "Orchestrator resuming task",
            task_id=task_id,
            has_approval=approval_response is not None,
        )
        
        try:
            # Load agent
            agent_config = await self._load_agent_config(agent_id)
            agent = self._create_agent(agent_config)
            
            # Get checkpointer
            checkpointer = await self._get_checkpointer()
            
            # Resume execution
            result = await agent.resume(
                task_id=task_id,
                approval_response=approval_response,
                checkpointer=checkpointer,
            )
            
            return result
            
        except Exception as e:
            logger.error(
                "Orchestrator resume failed",
                task_id=task_id,
                error=str(e),
            )
            raise
    
    async def _load_agent_config(self, agent_id: str) -> dict:
        """
        Load agent configuration from database.
        
        Args:
            agent_id: Agent ID
            
        Returns:
            Agent configuration dict
        """
        from src.repositories import AgentRepository
        
        repo = AgentRepository(self.db)
        agent = await repo.get(agent_id)
        
        if not agent:
            raise ValueError(f"Agent not found: {agent_id}")
        
        return {
            "id": str(agent.id),
            "name": agent.name,
            "agent_type": agent.agent_type.value,
            "instructions": agent.instructions,
            "model": agent.model,
            "temperature": agent.temperature,
            "max_tokens": agent.max_tokens,
            "tools": agent.tools,
            "permissions": agent.permissions,
        }
    
    def _create_agent(self, config: dict):
        """
        Create an agent instance from configuration.
        
        Maps agent_type from database to the appropriate agent class.
        
        Args:
            config: Agent configuration dict
            
        Returns:
            Agent instance
        """
        from src.agents.graphs import (
            GeneralPurposeAgent,
            DeveloperAgent,
            ContentAgent,
            CEOAgent,
        )
        
        agent_type = config.get("agent_type", "general")
        
        # Map database agent_type to agent classes
        agent_classes = {
            # General purpose
            "general": GeneralPurposeAgent,
            
            # Developer/Technical
            "developer": DeveloperAgent,
            "engineer": DeveloperAgent,
            "coder": DeveloperAgent,
            
            # Content/Marketing
            "content": ContentAgent,
            "marketing": ContentAgent,
            "writer": ContentAgent,
            
            # Executive/Coordination
            "ceo": CEOAgent,
            "coordinator": CEOAgent,
            "manager": CEOAgent,
        }
        
        agent_class = agent_classes.get(agent_type.lower(), GeneralPurposeAgent)
        
        logger.debug(
            "Creating agent instance",
            agent_type=agent_type,
            agent_class=agent_class.__name__,
        )
        
        return agent_class(
            agent_id=config["id"],
            name=config["name"],
            instructions=config.get("instructions"),
            model=config.get("model"),
            temperature=config.get("temperature"),
            max_tokens=config.get("max_tokens"),
            tools_config=config.get("tools"),
            permissions=config.get("permissions"),
        )
    
    async def _prepare_context(
        self,
        task_input: dict,
        org_id: str,
        agent_id: str,
    ) -> dict:
        """
        Prepare context for the agent (RAG, memory).
        
        Args:
            task_input: Task input data
            org_id: Organization ID
            agent_id: Agent ID
            
        Returns:
            Context dict with relevant docs and memories
        """
        context = {
            "relevant_documents": [],
            "similar_tasks": [],
        }
        
        # Get task description for search
        task_desc = task_input.get("description", "")
        if not task_desc:
            return context
        
        try:
            # Search knowledge base
            docs = await self.memory_manager.search_knowledge(
                query=task_desc,
                org_id=org_id,
                limit=5,
            )
            context["relevant_documents"] = docs
            
            # Search episodic memory
            episodes = await self.memory_manager.recall_similar_episodes(
                query=task_desc,
                agent_id=agent_id,
                org_id=org_id,
                limit=3,
            )
            context["similar_tasks"] = episodes
            
        except Exception as e:
            logger.warning(
                "Failed to prepare context",
                error=str(e),
            )
        
        return context
    
    async def _save_to_memory(
        self,
        agent_id: str,
        task_id: str,
        org_id: str,
        task_input: dict,
        result: AgentState,
    ) -> None:
        """
        Save completed task to episodic memory.
        
        Args:
            agent_id: Agent that performed the task
            task_id: Task ID
            org_id: Organization ID
            task_input: Original task input
            result: Final agent state
        """
        try:
            await self.memory_manager.store_episode(
                agent_id=agent_id,
                task_id=task_id,
                org_id=org_id,
                description=task_input.get("description", "Unknown task"),
                approach="Completed via agent execution",
                outcome=str(result.get("final_output", {}))[:500],
                lessons=None,  # Could be extracted from result
                metadata={
                    "iterations": result.get("iteration", 0),
                    "tokens_used": result.get("tokens_used", 0),
                },
            )
        except Exception as e:
            logger.warning(
                "Failed to save to memory",
                task_id=task_id,
                error=str(e),
            )


# Factory function for dependency injection
async def get_orchestrator(db: AsyncSession) -> AgentOrchestrator:
    """Create an orchestrator instance."""
    return AgentOrchestrator(db)
