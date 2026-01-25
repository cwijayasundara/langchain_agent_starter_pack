"""Simple sub-agent execution for parallel analysis.

Each analyzer runs as an independent sub-agent with its own context,
allowing parallel execution while maintaining context isolation.
"""

import asyncio
import re
import time
from dataclasses import dataclass
from typing import Any

import structlog

from shared.subagents.types import Skill, SubAgentResult

logger = structlog.get_logger(__name__)


@dataclass
class SubAgent:
    """A sub-agent that executes a specific analysis skill.

    Sub-agents run independently with their own context, enabling:
    - Parallel execution of multiple analyses
    - Context isolation (each agent has focused context)
    - Better token efficiency
    - Specialized prompts per analysis type

    Attributes:
        skill: The skill to execute
        file_paths: Files to analyze
        timeout: Maximum execution time in seconds
    """

    skill: Skill
    file_paths: list[str]
    timeout: int = 120

    async def run(self) -> SubAgentResult:
        """Execute the sub-agent's analysis task.

        Returns:
            SubAgentResult with output or error
        """
        start_time = time.time()

        logger.info(
            "subagent_started",
            skill_id=self.skill.id,
            skill_name=self.skill.name,
            file_count=len(self.file_paths),
        )

        try:
            if self.skill.tool_func is None:
                return SubAgentResult(
                    skill_id=self.skill.id,
                    skill_name=self.skill.name,
                    success=False,
                    error=f"No tool function registered for skill '{self.skill.id}'",
                )

            # Execute the tool with timeout
            file_paths_str = ",".join(self.file_paths)

            try:
                output = await asyncio.wait_for(
                    self.skill.tool_func(file_paths=file_paths_str),
                    timeout=self.timeout,
                )
            except asyncio.TimeoutError:
                return SubAgentResult(
                    skill_id=self.skill.id,
                    skill_name=self.skill.name,
                    success=False,
                    error=f"Timeout after {self.timeout}s",
                    execution_time=time.time() - start_time,
                )

            # Parse issues count from output
            issues_found = self._parse_issues_count(output)

            execution_time = time.time() - start_time

            logger.info(
                "subagent_completed",
                skill_id=self.skill.id,
                skill_name=self.skill.name,
                issues_found=issues_found,
                execution_time=f"{execution_time:.2f}s",
            )

            return SubAgentResult(
                skill_id=self.skill.id,
                skill_name=self.skill.name,
                success=True,
                output=output,
                issues_found=issues_found,
                execution_time=execution_time,
            )

        except Exception as e:
            execution_time = time.time() - start_time
            logger.error(
                "subagent_failed",
                skill_id=self.skill.id,
                skill_name=self.skill.name,
                error=str(e),
            )

            return SubAgentResult(
                skill_id=self.skill.id,
                skill_name=self.skill.name,
                success=False,
                error=str(e),
                execution_time=execution_time,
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


async def run_subagents_parallel(
    skills: list[Skill],
    file_paths: list[str],
    timeout: int = 120,
    max_concurrent: int = 10,
) -> list[SubAgentResult]:
    """Run multiple sub-agents in parallel.

    Args:
        skills: List of skills to execute
        file_paths: Files to analyze
        timeout: Timeout per sub-agent
        max_concurrent: Maximum concurrent sub-agents

    Returns:
        List of SubAgentResult objects
    """
    start_time = time.time()

    logger.info(
        "parallel_execution_started",
        skill_count=len(skills),
        file_count=len(file_paths),
        max_concurrent=max_concurrent,
    )

    # Create sub-agents
    subagents = [
        SubAgent(skill=skill, file_paths=file_paths, timeout=timeout)
        for skill in skills
        if skill.tool_func is not None
    ]

    if not subagents:
        logger.warning("no_subagents_to_run")
        return []

    # Use semaphore to limit concurrency
    semaphore = asyncio.Semaphore(max_concurrent)

    async def run_with_semaphore(subagent: SubAgent) -> SubAgentResult:
        async with semaphore:
            return await subagent.run()

    # Run all sub-agents in parallel
    results = await asyncio.gather(
        *[run_with_semaphore(sa) for sa in subagents],
        return_exceptions=True,
    )

    # Process results
    final_results: list[SubAgentResult] = []
    for i, result in enumerate(results):
        if isinstance(result, Exception):
            final_results.append(SubAgentResult(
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

    logger.info(
        "parallel_execution_completed",
        total_time=f"{total_time:.2f}s",
        successful=successful,
        failed=len(final_results) - successful,
        total_issues=total_issues,
    )

    return final_results


def compile_analysis_report(results: list[SubAgentResult]) -> str:
    """Compile all sub-agent analyses into a unified report.

    Args:
        results: List of sub-agent results

    Returns:
        Compiled markdown report
    """
    lines = [
        "# Parallel Analysis Report",
        "",
        "## Executive Summary",
        "",
    ]

    # Summary stats
    successful = [r for r in results if r.success]
    failed = [r for r in results if not r.success]
    total_issues = sum(r.issues_found for r in results)

    lines.extend([
        f"- **Analyzers Run:** {len(results)}",
        f"- **Successful:** {len(successful)}",
        f"- **Failed:** {len(failed)}",
        f"- **Total Issues Found:** {total_issues}",
        "",
    ])

    # Individual analyses
    lines.extend([
        "## Analysis Results",
        "",
    ])

    for result in results:
        lines.append(f"### {result.skill_name}")
        lines.append("")

        if result.success:
            lines.append(f"**Status:** Completed in {result.execution_time:.1f}s")
            lines.append(f"**Issues Found:** {result.issues_found}")
            lines.append("")

            if result.output:
                lines.append("#### Output")
                lines.append("")
                lines.append(result.output)
                lines.append("")
        else:
            lines.append(f"**Status:** Failed")
            lines.append(f"**Error:** {result.error}")
            lines.append("")

        lines.append("---")
        lines.append("")

    return "\n".join(lines)
