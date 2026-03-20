import logging
from pathlib import Path
from functools import lru_cache

logger = logging.getLogger(__name__)

class PromptManager:
    """Enterprise prompt manager that loads and caches markdown prompts."""
    def __init__(self, base_dir: Path):
        self.base_dir = base_dir

    def _load_prompt(self, filename: str) -> str:
        path = self.base_dir / filename
        if not path.exists():
            logger.warning("Prompt file %s not found. Using empty string.", path)
            return ""
        return path.read_text().strip()

    @property
    def system(self) -> str:
        return self._load_prompt("system.md")

    @property
    def tool_usage(self) -> str:
        return self._load_prompt("tool_usage.md")

    @property
    def output_format(self) -> str:
        return self._load_prompt("output_format.md")

@lru_cache()
def get_prompt_manager() -> PromptManager:
    return PromptManager(Path("data/prompts"))

# For legacy compatibility in the code during refactor
def get_full_system_prompt() -> str:
    pm = get_prompt_manager()
    return f"{pm.system}\n\n{pm.tool_usage}\n\n{pm.output_format}"
