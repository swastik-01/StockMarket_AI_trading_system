"""
StockMarket AI - Base Agent
Base class for all AI agents with common logging, state management, and tool access.
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Optional
from dataclasses import dataclass, field

from loguru import logger


@dataclass
class AgentOutput:
    """Standardized output from any agent."""
    agent_name: str
    action: str
    data: dict = field(default_factory=dict)
    reasoning: str = ""
    confidence: float = 0.0
    timestamp: datetime = field(default_factory=datetime.now)
    execution_time_ms: int = 0
    success: bool = True
    error: Optional[str] = None


class BaseAgent(ABC):
    """Base class for all agents in the trading system."""

    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description
        self.last_run: Optional[datetime] = None
        self.tasks_completed: int = 0
        self.total_execution_time_ms: int = 0
        self.status: str = "idle"  # idle, running, error

    @abstractmethod
    async def execute(self, context: dict) -> AgentOutput:
        """Execute the agent's primary task."""
        pass

    async def run(self, context: dict) -> AgentOutput:
        """Run the agent with timing and error handling."""
        self.status = "running"
        start = datetime.now()

        try:
            result = await self.execute(context)
            self.tasks_completed += 1
            self.last_run = datetime.now()
            elapsed = int((datetime.now() - start).total_seconds() * 1000)
            result.execution_time_ms = elapsed
            self.total_execution_time_ms += elapsed
            self.status = "idle"

            logger.info(
                f"✅ Agent [{self.name}] completed in {elapsed}ms | "
                f"confidence: {result.confidence:.2f}"
            )
            return result

        except Exception as e:
            self.status = "error"
            elapsed = int((datetime.now() - start).total_seconds() * 1000)
            logger.error(f"❌ Agent [{self.name}] failed: {e}")

            return AgentOutput(
                agent_name=self.name,
                action="error",
                reasoning=str(e),
                confidence=0.0,
                execution_time_ms=elapsed,
                success=False,
                error=str(e),
            )

    @property
    def avg_execution_time_ms(self) -> float:
        if self.tasks_completed == 0:
            return 0
        return self.total_execution_time_ms / self.tasks_completed

    def get_status(self) -> dict:
        return {
            "name": self.name,
            "status": self.status,
            "last_run": self.last_run.isoformat() if self.last_run else None,
            "tasks_completed": self.tasks_completed,
            "avg_execution_time_ms": round(self.avg_execution_time_ms, 2),
        }
