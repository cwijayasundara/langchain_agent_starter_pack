"""Sub-agent orchestrator for managing parallel analysis workflows.

The orchestrator coordinates the lifecycle of sub-agents across multiple phases:
1. Scan phase (sequential) - Initial file discovery
2. Analysis phase (parallel sub-agents) - Main analysis work
3. Report phase (sequential) - Result compilation
"""

from dataclasses import dataclass, field
from typing import Any, Callable

import structlog
from langchain_core.language_models import BaseChatModel

from shared.subagents.types import Skill, SubAgentResult, LLMSubAgentResult
from shared.subagents.subagent import run_subagents_parallel, compile_analysis_report
from shared.subagents.llm_subagent import run_llm_subagents_parallel, compile_llm_analysis_report

logger = structlog.get_logger(__name__)


@dataclass
class SubAgentOrchestrator:
    """Orchestrates sub-agent execution for analysis workflows.

    Manages the lifecycle of sub-agents:
    1. Scan phase (sequential)
    2. Analysis phase (parallel sub-agents)
    3. Report phase (sequential)

    Attributes:
        skills: List of skills to execute
        file_paths: Files to analyze
        timeout: Timeout per sub-agent in seconds
        max_concurrent: Maximum concurrent sub-agents
    """

    skills: list[Skill]
    file_paths: list[str]
    timeout: int = 120
    max_concurrent: int = 10

    async def run_analysis_phase(self) -> list[SubAgentResult]:
        """Run all analysis sub-agents in parallel.

        Returns:
            List of SubAgentResult objects
        """
        return await run_subagents_parallel(
            skills=self.skills,
            file_paths=self.file_paths,
            timeout=self.timeout,
            max_concurrent=self.max_concurrent,
        )

    def get_summary(self, results: list[SubAgentResult]) -> dict[str, Any]:
        """Get summary of all sub-agent results.

        Args:
            results: List of execution results

        Returns:
            Summary dictionary with stats and per-skill breakdown
        """
        return {
            "total_subagents": len(results),
            "successful": sum(1 for r in results if r.success),
            "failed": sum(1 for r in results if not r.success),
            "total_issues": sum(r.issues_found for r in results),
            "total_time": sum(r.execution_time for r in results),
            "results_by_skill": {
                r.skill_id: {
                    "success": r.success,
                    "issues": r.issues_found,
                    "time": r.execution_time,
                    "error": r.error if not r.success else None,
                }
                for r in results
            },
        }

    def generate_report(self, results: list[SubAgentResult]) -> str:
        """Generate a markdown report from results.

        Args:
            results: List of execution results

        Returns:
            Formatted markdown report
        """
        return compile_analysis_report(results)


@dataclass
class LLMSubAgentOrchestrator:
    """Orchestrates LLM-powered sub-agent execution.

    Similar to SubAgentOrchestrator but uses LLM-powered agents
    for more intelligent analysis.

    Attributes:
        skills: List of skills to execute
        file_paths: Files to analyze
        llm: Language model to use
        codebase_path: Optional path to source code
        timeout: Timeout per sub-agent in seconds
        max_concurrent: Maximum concurrent sub-agents
        max_iterations: Maximum tool call iterations per agent
        prompt_fn: Optional custom prompt function
    """

    skills: list[Skill]
    file_paths: list[str]
    llm: BaseChatModel
    codebase_path: str | None = None
    timeout: int = 120
    max_concurrent: int = 5
    max_iterations: int = 3
    prompt_fn: Callable[[str], str] | None = None

    async def run_analysis_phase(self) -> list[LLMSubAgentResult]:
        """Run all LLM sub-agents in parallel.

        Returns:
            List of LLMSubAgentResult objects
        """
        return await run_llm_subagents_parallel(
            skills=self.skills,
            file_paths=self.file_paths,
            llm=self.llm,
            codebase_path=self.codebase_path,
            timeout=self.timeout,
            max_concurrent=self.max_concurrent,
            max_iterations=self.max_iterations,
            prompt_fn=self.prompt_fn,
        )

    def get_summary(self, results: list[LLMSubAgentResult]) -> dict[str, Any]:
        """Get summary of all LLM sub-agent results.

        Args:
            results: List of execution results

        Returns:
            Summary dictionary with stats and per-skill breakdown
        """
        return {
            "total_subagents": len(results),
            "successful": sum(1 for r in results if r.success),
            "failed": sum(1 for r in results if not r.success),
            "total_issues": sum(r.issues_found for r in results),
            "total_time": sum(r.execution_time for r in results),
            "total_tool_calls": sum(r.tool_calls_made for r in results),
            "results_by_skill": {
                r.skill_id: {
                    "success": r.success,
                    "issues": r.issues_found,
                    "time": r.execution_time,
                    "tool_calls": r.tool_calls_made,
                    "error": r.error if not r.success else None,
                }
                for r in results
            },
        }

    def generate_report(self, results: list[LLMSubAgentResult]) -> str:
        """Generate a markdown report from results.

        Args:
            results: List of execution results

        Returns:
            Formatted markdown report
        """
        return compile_llm_analysis_report(results)


@dataclass
class HybridOrchestrator:
    """Orchestrates both simple and LLM sub-agents in a hybrid workflow.

    Useful when some analyses require LLM reasoning while others
    can be done with simple pattern matching.

    Attributes:
        simple_skills: Skills for simple sub-agents
        llm_skills: Skills for LLM sub-agents
        file_paths: Files to analyze
        llm: Language model for LLM sub-agents
        codebase_path: Optional path to source code
        simple_timeout: Timeout for simple sub-agents
        llm_timeout: Timeout for LLM sub-agents
        simple_max_concurrent: Max concurrent simple sub-agents
        llm_max_concurrent: Max concurrent LLM sub-agents
    """

    simple_skills: list[Skill] = field(default_factory=list)
    llm_skills: list[Skill] = field(default_factory=list)
    file_paths: list[str] = field(default_factory=list)
    llm: BaseChatModel | None = None
    codebase_path: str | None = None
    simple_timeout: int = 120
    llm_timeout: int = 180
    simple_max_concurrent: int = 10
    llm_max_concurrent: int = 5

    async def run_all(self) -> tuple[list[SubAgentResult], list[LLMSubAgentResult]]:
        """Run both simple and LLM sub-agents.

        Simple sub-agents run first (faster), then LLM sub-agents.

        Returns:
            Tuple of (simple_results, llm_results)
        """
        import asyncio

        # Run simple sub-agents
        simple_results = []
        if self.simple_skills:
            simple_results = await run_subagents_parallel(
                skills=self.simple_skills,
                file_paths=self.file_paths,
                timeout=self.simple_timeout,
                max_concurrent=self.simple_max_concurrent,
            )

        # Run LLM sub-agents
        llm_results = []
        if self.llm_skills and self.llm:
            llm_results = await run_llm_subagents_parallel(
                skills=self.llm_skills,
                file_paths=self.file_paths,
                llm=self.llm,
                codebase_path=self.codebase_path,
                timeout=self.llm_timeout,
                max_concurrent=self.llm_max_concurrent,
            )

        return simple_results, llm_results

    async def run_parallel(self) -> tuple[list[SubAgentResult], list[LLMSubAgentResult]]:
        """Run both simple and LLM sub-agents in parallel.

        Both types run concurrently for maximum throughput.

        Returns:
            Tuple of (simple_results, llm_results)
        """
        import asyncio

        tasks = []

        # Simple sub-agents task
        if self.simple_skills:
            tasks.append(
                run_subagents_parallel(
                    skills=self.simple_skills,
                    file_paths=self.file_paths,
                    timeout=self.simple_timeout,
                    max_concurrent=self.simple_max_concurrent,
                )
            )
        else:
            tasks.append(asyncio.coroutine(lambda: [])())

        # LLM sub-agents task
        if self.llm_skills and self.llm:
            tasks.append(
                run_llm_subagents_parallel(
                    skills=self.llm_skills,
                    file_paths=self.file_paths,
                    llm=self.llm,
                    codebase_path=self.codebase_path,
                    timeout=self.llm_timeout,
                    max_concurrent=self.llm_max_concurrent,
                )
            )
        else:
            tasks.append(asyncio.coroutine(lambda: [])())

        results = await asyncio.gather(*tasks)
        return results[0], results[1]

    def get_combined_summary(
        self,
        simple_results: list[SubAgentResult],
        llm_results: list[LLMSubAgentResult],
    ) -> dict[str, Any]:
        """Get combined summary from both result types.

        Args:
            simple_results: Results from simple sub-agents
            llm_results: Results from LLM sub-agents

        Returns:
            Combined summary dictionary
        """
        all_success = (
            sum(1 for r in simple_results if r.success) +
            sum(1 for r in llm_results if r.success)
        )
        all_failed = (
            sum(1 for r in simple_results if not r.success) +
            sum(1 for r in llm_results if not r.success)
        )
        all_issues = (
            sum(r.issues_found for r in simple_results) +
            sum(r.issues_found for r in llm_results)
        )
        all_time = (
            sum(r.execution_time for r in simple_results) +
            sum(r.execution_time for r in llm_results)
        )

        return {
            "total_subagents": len(simple_results) + len(llm_results),
            "simple_subagents": len(simple_results),
            "llm_subagents": len(llm_results),
            "successful": all_success,
            "failed": all_failed,
            "total_issues": all_issues,
            "total_time": all_time,
            "total_tool_calls": sum(r.tool_calls_made for r in llm_results),
        }

    def generate_combined_report(
        self,
        simple_results: list[SubAgentResult],
        llm_results: list[LLMSubAgentResult],
    ) -> str:
        """Generate a combined markdown report.

        Args:
            simple_results: Results from simple sub-agents
            llm_results: Results from LLM sub-agents

        Returns:
            Formatted markdown report
        """
        lines = [
            "# Hybrid Analysis Report",
            "",
            "## Executive Summary",
            "",
        ]

        summary = self.get_combined_summary(simple_results, llm_results)
        lines.extend([
            f"- **Total Analyzers:** {summary['total_subagents']}",
            f"  - Simple: {summary['simple_subagents']}",
            f"  - LLM-Powered: {summary['llm_subagents']}",
            f"- **Successful:** {summary['successful']}",
            f"- **Failed:** {summary['failed']}",
            f"- **Total Issues:** {summary['total_issues']}",
            "",
        ])

        # Simple results section
        if simple_results:
            lines.extend([
                "## Simple Analysis Results",
                "",
            ])
            lines.append(compile_analysis_report(simple_results).split("## Analysis Results")[1])

        # LLM results section
        if llm_results:
            lines.extend([
                "## LLM-Powered Analysis Results",
                "",
            ])
            lines.append(compile_llm_analysis_report(llm_results).split("## Detailed Analysis")[1])

        return "\n".join(lines)
