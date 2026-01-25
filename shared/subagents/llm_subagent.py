"""LLM-powered sub-agent execution for intelligent parallel analysis.

Each sub-agent runs with its own LLM instance and specialized prompt,
allowing parallel execution with intelligent reasoning per analysis type.
"""

import asyncio
import re
import time
from dataclasses import dataclass
from typing import Callable

import structlog
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage, ToolMessage
from langchain_core.language_models import BaseChatModel
from langchain_core.tools import StructuredTool

from shared.subagents.types import Skill, LLMSubAgentResult

logger = structlog.get_logger(__name__)


# Default sub-agent prompts by skill type
DEFAULT_SUBAGENT_PROMPTS: dict[str, str] = {
    "security": """You are a specialized Security Analysis sub-agent.
Your task is to analyze files for security vulnerabilities and risks.
Focus on: injection attacks, authentication issues, data exposure, and insecure configurations.
Provide severity ratings and actionable remediation steps.""",

    "performance": """You are a specialized Performance Analysis sub-agent.
Your task is to analyze files for performance issues and bottlenecks.
Focus on: slow operations, memory leaks, inefficient algorithms, and resource usage.
Provide performance metrics and optimization recommendations.""",

    "complexity": """You are a specialized Complexity Analysis sub-agent.
Your task is to analyze code complexity and maintainability.
Focus on: cyclomatic complexity, coupling, cohesion, and code smells.
Provide complexity scores and refactoring suggestions.""",

    "error": """You are a specialized Error Detection sub-agent.
Your task is to analyze logs and code for errors and exceptions.
Focus on: error patterns, stack traces, root causes, and error handling.
Provide error categorization and resolution steps.""",

    "default": """You are a specialized Analysis sub-agent.
Your task is to analyze the provided files thoroughly.
Focus on identifying issues, patterns, and providing actionable insights.
Provide clear findings with severity and recommendations.""",
}


def get_subagent_prompt(skill_id: str) -> str:
    """Get the system prompt for a skill's sub-agent.

    Args:
        skill_id: The skill identifier

    Returns:
        Appropriate system prompt for the skill type
    """
    skill_lower = skill_id.lower()

    # Check for keyword matches
    for keyword, prompt in DEFAULT_SUBAGENT_PROMPTS.items():
        if keyword in skill_lower:
            return prompt

    return DEFAULT_SUBAGENT_PROMPTS["default"]


@dataclass
class LLMSubAgent:
    """An LLM-powered sub-agent that executes a specific analysis skill.

    Unlike the simple SubAgent, this runs an actual LLM that can:
    - Reason about the analysis task
    - Call tools intelligently
    - Provide insights beyond raw tool output
    - Generate recommendations

    Attributes:
        skill: The skill to execute
        llm: Language model instance
        file_paths: Files to analyze (can be log paths or code paths)
        codebase_path: Optional path to source code for correlation
        timeout: Maximum execution time in seconds
        max_iterations: Maximum tool call iterations
        prompt_fn: Optional custom prompt function
    """

    skill: Skill
    llm: BaseChatModel
    file_paths: list[str]
    codebase_path: str | None = None
    timeout: int = 120
    max_iterations: int = 3
    prompt_fn: Callable[[str], str] | None = None

    async def run(self) -> LLMSubAgentResult:
        """Execute the LLM sub-agent's analysis task.

        Returns:
            LLMSubAgentResult with analysis output
        """
        start_time = time.time()

        logger.info(
            "llm_subagent_started",
            skill_id=self.skill.id,
            skill_name=self.skill.name,
            file_count=len(self.file_paths),
        )

        try:
            if self.skill.tool_func is None:
                return LLMSubAgentResult(
                    skill_id=self.skill.id,
                    skill_name=self.skill.name,
                    success=False,
                    error=f"No tool function registered for skill '{self.skill.id}'",
                )

            # Get specialized prompt for this skill
            if self.prompt_fn:
                system_prompt = self.prompt_fn(self.skill.id)
            elif self.skill.instructions:
                system_prompt = self.skill.get_subagent_prompt()
            else:
                system_prompt = get_subagent_prompt(self.skill.id)

            # Build the task message
            task_message = self._build_task_message()

            # Create messages
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=task_message),
            ]

            # Get the tool for this skill
            tool = self._get_tool_for_skill()
            if tool is None:
                return LLMSubAgentResult(
                    skill_id=self.skill.id,
                    skill_name=self.skill.name,
                    success=False,
                    error="Could not create tool for skill",
                )

            # Bind tool to LLM
            llm_with_tools = self.llm.bind_tools([tool])

            # Run the agent loop
            tool_calls_made = 0
            raw_outputs = []

            try:
                for iteration in range(self.max_iterations):
                    # Call LLM
                    response = await asyncio.wait_for(
                        llm_with_tools.ainvoke(messages),
                        timeout=self.timeout,
                    )

                    messages.append(response)

                    # Check for tool calls
                    if hasattr(response, "tool_calls") and response.tool_calls:
                        for tool_call in response.tool_calls:
                            tool_calls_made += 1
                            tool_args = tool_call["args"]

                            # Execute the tool
                            try:
                                result = await asyncio.wait_for(
                                    tool.ainvoke(tool_args),
                                    timeout=self.timeout,
                                )
                                raw_outputs.append(str(result))

                                messages.append(ToolMessage(
                                    content=str(result),
                                    tool_call_id=tool_call["id"],
                                ))
                            except asyncio.TimeoutError:
                                messages.append(ToolMessage(
                                    content="Tool execution timed out",
                                    tool_call_id=tool_call["id"],
                                ))
                            except Exception as e:
                                messages.append(ToolMessage(
                                    content=f"Tool error: {str(e)}",
                                    tool_call_id=tool_call["id"],
                                ))
                    else:
                        # No tool calls - LLM has finished
                        break

            except asyncio.TimeoutError:
                return LLMSubAgentResult(
                    skill_id=self.skill.id,
                    skill_name=self.skill.name,
                    success=False,
                    error=f"Timeout after {self.timeout}s",
                    execution_time=time.time() - start_time,
                    tool_calls_made=tool_calls_made,
                )

            # Get final analysis from last AI message
            final_analysis = ""
            for msg in reversed(messages):
                if isinstance(msg, AIMessage) and msg.content:
                    final_analysis = msg.content if isinstance(msg.content, str) else str(msg.content)
                    break

            # Parse issues count
            raw_output = "\n".join(raw_outputs)
            issues_found = self._parse_issues_count(raw_output)

            execution_time = time.time() - start_time

            logger.info(
                "llm_subagent_completed",
                skill_id=self.skill.id,
                skill_name=self.skill.name,
                issues_found=issues_found,
                tool_calls=tool_calls_made,
                execution_time=f"{execution_time:.2f}s",
            )

            return LLMSubAgentResult(
                skill_id=self.skill.id,
                skill_name=self.skill.name,
                success=True,
                analysis=final_analysis,
                raw_tool_output=raw_output,
                issues_found=issues_found,
                execution_time=execution_time,
                tool_calls_made=tool_calls_made,
            )

        except Exception as e:
            execution_time = time.time() - start_time
            logger.error(
                "llm_subagent_failed",
                skill_id=self.skill.id,
                skill_name=self.skill.name,
                error=str(e),
            )

            return LLMSubAgentResult(
                skill_id=self.skill.id,
                skill_name=self.skill.name,
                success=False,
                error=str(e),
                execution_time=execution_time,
            )

    def _build_task_message(self) -> str:
        """Build the task message for the sub-agent."""
        file_paths_str = "\n".join(f"- {p}" for p in self.file_paths[:10])
        if len(self.file_paths) > 10:
            file_paths_str += f"\n- ... and {len(self.file_paths) - 10} more files"

        message = f"""Analyze the following files:

{file_paths_str}

"""
        if self.codebase_path and self.skill.metadata.requires_codebase:
            message += f"""
The source code is available at: {self.codebase_path}

Use this path when calling tools that require codebase access.
"""

        message += """
Please run the appropriate analysis tool and provide your findings.
Focus on actionable insights and prioritize by severity.
"""
        return message

    def _get_tool_for_skill(self) -> StructuredTool | None:
        """Get the LangChain tool for this skill."""
        skill = self.skill
        file_paths = self.file_paths
        codebase_path = self.codebase_path

        # Build default kwargs based on skill type
        input_type = skill.metadata.input_type
        file_paths_str = ",".join(file_paths)

        async def tool_wrapper(**kwargs) -> str:
            """Wrapper that ensures correct parameters are passed."""
            final_kwargs = {}

            if input_type == "log_paths":
                final_kwargs["log_paths"] = kwargs.get("log_paths", file_paths_str)
            elif input_type == "file_paths":
                final_kwargs["file_paths"] = kwargs.get("file_paths", file_paths_str)
            elif input_type == "file_path":
                final_kwargs["file_path"] = kwargs.get("file_path", file_paths[0] if file_paths else "/")
            elif input_type == "codebase_only":
                final_kwargs["codebase_path"] = kwargs.get("codebase_path", codebase_path or "/")
            else:
                final_kwargs["file_paths"] = kwargs.get("file_paths", file_paths_str)

            # Add codebase path if required
            if skill.metadata.requires_codebase and codebase_path:
                final_kwargs["codebase_path"] = kwargs.get("codebase_path", codebase_path)
                if input_type != "codebase_only":
                    final_kwargs["log_file_paths"] = kwargs.get("log_file_paths", file_paths_str)

            # Add any other kwargs passed
            for k, v in kwargs.items():
                if k not in final_kwargs:
                    final_kwargs[k] = v

            return await skill.tool_func(final_kwargs)

        # Create tool description
        tool_name = skill.metadata.tool_name or skill.id
        description = f"{skill.description}. Analyzes files and provides detailed findings."

        return StructuredTool.from_function(
            func=lambda **kwargs: None,  # Sync placeholder
            coroutine=tool_wrapper,
            name=tool_name,
            description=description,
        )

    def _parse_issues_count(self, output: str) -> int:
        """Parse the number of issues from output."""
        patterns = [
            r'\*\*Total Issues Found:\*\*\s*(\d+)',
            r'\*\*Total Issues:\*\*\s*(\d+)',
            r'\*\*Issues Found:\*\*\s*(\d+)',
            r'\*\*Total Errors:\*\*\s*(\d+)',
            r'Found (\d+) issues',
            r'(\d+) issues found',
            r'Detected (\d+) errors',
            r'\*\*Total Stack Traces Found:\*\*\s*(\d+)',
            r'\*\*Total Security Events:\*\*\s*(\d+)',
            r'\*\*Total Performance Events:\*\*\s*(\d+)',
            r'\*\*Unique Error Types:\*\*\s*(\d+)',
        ]

        for pattern in patterns:
            match = re.search(pattern, output, re.IGNORECASE)
            if match:
                return int(match.group(1))

        return 0


async def run_llm_subagents_parallel(
    skills: list[Skill],
    file_paths: list[str],
    llm: BaseChatModel,
    codebase_path: str | None = None,
    timeout: int = 120,
    max_concurrent: int = 5,
    max_iterations: int = 3,
    prompt_fn: Callable[[str], str] | None = None,
) -> list[LLMSubAgentResult]:
    """Run multiple LLM-powered sub-agents in parallel.

    Args:
        skills: List of skills to execute
        file_paths: Files to analyze
        llm: Language model to use (shared, but each agent gets own context)
        codebase_path: Optional path to source code
        timeout: Timeout per sub-agent
        max_concurrent: Maximum concurrent sub-agents (lower than non-LLM due to cost)
        max_iterations: Maximum tool call iterations per agent
        prompt_fn: Optional custom prompt function

    Returns:
        List of LLMSubAgentResult objects
    """
    start_time = time.time()

    logger.info(
        "llm_parallel_execution_started",
        skill_count=len(skills),
        file_count=len(file_paths),
        max_concurrent=max_concurrent,
    )

    # Create sub-agents
    subagents = [
        LLMSubAgent(
            skill=skill,
            llm=llm,
            file_paths=file_paths,
            codebase_path=codebase_path,
            timeout=timeout,
            max_iterations=max_iterations,
            prompt_fn=prompt_fn,
        )
        for skill in skills
        if skill.tool_func is not None
    ]

    if not subagents:
        logger.warning("no_llm_subagents_to_run")
        return []

    # Use semaphore to limit concurrency (LLM calls are expensive)
    semaphore = asyncio.Semaphore(max_concurrent)

    async def run_with_semaphore(subagent: LLMSubAgent) -> LLMSubAgentResult:
        async with semaphore:
            return await subagent.run()

    # Run all sub-agents in parallel
    results = await asyncio.gather(
        *[run_with_semaphore(sa) for sa in subagents],
        return_exceptions=True,
    )

    # Process results
    final_results: list[LLMSubAgentResult] = []
    for i, result in enumerate(results):
        if isinstance(result, Exception):
            final_results.append(LLMSubAgentResult(
                skill_id=subagents[i].skill.id,
                skill_name=subagents[i].skill.name,
                success=False,
                error=str(result),
            ))
        else:
            final_results.append(result)

    total_time = time.time() - start_time
    successful = sum(1 for r in final_results if r.success)
    total_issues = sum(r.issues_found for r in final_results)
    total_tool_calls = sum(r.tool_calls_made for r in final_results)

    logger.info(
        "llm_parallel_execution_completed",
        total_time=f"{total_time:.2f}s",
        successful=successful,
        failed=len(final_results) - successful,
        total_issues=total_issues,
        total_tool_calls=total_tool_calls,
    )

    return final_results


def compile_llm_analysis_report(results: list[LLMSubAgentResult]) -> str:
    """Compile all LLM sub-agent analyses into a unified report.

    Args:
        results: List of LLM sub-agent results

    Returns:
        Compiled markdown report
    """
    lines = [
        "# Intelligent Analysis Report",
        "",
        "This report was generated by parallel LLM-powered analysis agents.",
        "",
        "## Executive Summary",
        "",
    ]

    # Summary stats
    successful = [r for r in results if r.success]
    failed = [r for r in results if not r.success]
    total_issues = sum(r.issues_found for r in results)

    lines.extend([
        f"- **Analysis Agents Run:** {len(results)}",
        f"- **Successful:** {len(successful)}",
        f"- **Failed:** {len(failed)}",
        f"- **Total Issues Identified:** {total_issues}",
        "",
    ])

    # Individual analyses
    lines.extend([
        "## Detailed Analysis by Agent",
        "",
    ])

    for result in results:
        lines.append(f"### {result.skill_name}")
        lines.append("")

        if result.success:
            lines.append(f"**Status:** Completed in {result.execution_time:.1f}s")
            lines.append(f"**Issues Found:** {result.issues_found}")
            lines.append(f"**Tool Calls:** {result.tool_calls_made}")
            lines.append("")

            if result.analysis:
                lines.append("#### Analysis")
                lines.append("")
                lines.append(result.analysis)
                lines.append("")
        else:
            lines.append(f"**Status:** Failed")
            lines.append(f"**Error:** {result.error}")
            lines.append("")

        lines.append("---")
        lines.append("")

    # Failed agents
    if failed:
        lines.extend([
            "## Failed Analyses",
            "",
        ])
        for result in failed:
            lines.append(f"- **{result.skill_name}:** {result.error}")
        lines.append("")

    return "\n".join(lines)
