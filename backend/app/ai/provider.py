from abc import ABC, abstractmethod
from typing import Dict, Any, Optional


class AIProvider(ABC):
    """Abstract base interface for LLM reasoning providers."""

    @abstractmethod
    def generate_architecture_review(self, prompt: str, context: Dict[str, Any]) -> str:
        raise NotImplementedError

    @abstractmethod
    def is_available(self) -> bool:
        raise NotImplementedError
