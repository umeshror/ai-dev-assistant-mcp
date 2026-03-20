import json
import logging
import asyncio
import inspect
from typing import Any, Dict, List, Optional
from openai import OpenAI
from pydantic import ValidationError

from app.core.config import Settings
from app.core.exceptions import LLMError, ToolExecutionError
from app.engines.rag_engine import RAGEngine
from app.models.analysis import AnalysisResponse
from app.prompts import get_full_system_prompt
from app.tools import registry

logger = logging.getLogger(__name__)

class LLMClient:
    """Hardened LLM Orchestrator with type-safe tool execution."""
    def __init__(self, settings: Settings, rag_engine: Optional[RAGEngine] = None):
        self.settings = settings
        self.rag_engine = rag_engine
        self._client = None
        self.model = settings.openai_model

    def _get_client(self) -> OpenAI:
        if self._client is None:
            if not self.settings.openai_api_key:
                raise LLMError("OPENAI_API_KEY is not configured.")
            self._client = OpenAI(api_key=self.settings.openai_api_key)
        return self._client

    async def analyze(self, query: str, context: Optional[Dict[str, Any]] = None) -> AnalysisResponse:
        client = self._get_client()
        system_content = get_full_system_prompt()
        
        messages = [
            {"role": "system", "content": system_content},
            {"role": "user", "content": json.dumps({"query": query, "context": context or {}}, indent=2)},
        ]

        try:
            logger.info("Executing initial inference...")
            completion = client.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=registry.definitions,
                tool_choice="auto"
            )
            
            resp_msg = completion.choices[0].message
            messages.append(resp_msg)

            if resp_msg.tool_calls:
                tool_results = await asyncio.gather(*[
                    self._execute_tool(tc) for tc in resp_msg.tool_calls
                ])
                messages.extend(tool_results)

                logger.info("Synthesizing final analysis...")
                final_completion = client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    response_format={"type": "json_object"}
                )
                return AnalysisResponse.model_validate_json(
                    final_completion.choices[0].message.content or "{}"
                )

            return AnalysisResponse(recommendations=["Please provide code or a security-related query for analysis."])

        except Exception as e:
            logger.exception("Analysis loop failed.")
            raise LLMError(f"Critical analysis failure: {str(e)}")

    async def _execute_tool(self, tool_call: Any) -> Dict[str, Any]:
        name = tool_call.function.name
        try:
            raw_args = json.loads(tool_call.function.arguments)
        except json.JSONDecodeError:
            raw_args = {}

        if name not in registry.tools:
            result: Any = {"error": f"Tool '{name}' is not registered."}
        else:
            func = registry.tools[name]
            model = registry.models.get(name)
            
            # 1. Type-safe validation using Pydantic model
            args = raw_args
            if model:
                try:
                    validated_data = model.model_validate(raw_args)
                    args = validated_data.model_dump()
                except ValidationError as ve:
                    logger.warning("Tool %s argument validation failed: %s", name, ve)
                    return {
                        "tool_call_id": tool_call.id,
                        "role": "tool",
                        "name": name,
                        "content": json.dumps({"error": f"Validation failed: {ve.errors()}"}),
                    }

            # 2. Dependency Injection for engines
            sig = inspect.signature(func)
            if "rag_engine" in sig.parameters:
                args["rag_engine"] = self.rag_engine
            
            # 3. Execution
            try:
                if asyncio.iscoroutinefunction(func):
                    result = await func(**args)
                else:
                    result = func(**args)
            except Exception as e:
                result = {"error": f"Execution failed: {str(e)}"}

        return {
            "tool_call_id": tool_call.id,
            "role": "tool",
            "name": name,
            "content": json.dumps(result),
        }
