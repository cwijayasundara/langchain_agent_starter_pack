"""Shared sub-agent framework for parallel analysis workflows.

This module provides reusable components for building multi-agent systems:

- **SubAgent**: Simple parallel execution of analysis tasks
- **LLMSubAgent**: LLM-powered intelligent analysis with tool calling
- **Orchestrators**: Coordinate multiple sub-agents in workflows

Example Usage:

    # Simple parallel execution
    from shared.subagents import SubAgent, run_subagents_parallel

    results = await run_subagents_parallel(
        skills=[security_skill, complexity_skill],
        file_paths=["/src/app.py", "/src/utils.py"],
        max_concurrent=5,
    )

    # LLM-powered parallel execution
    from shared.subagents import LLMSubAgent, run_llm_subagents_parallel

    results = await run_llm_subagents_parallel(
        skills=[security_skill, complexity_skill],
        file_paths=["/src/app.py"],
        llm=llm_instance,
        max_concurrent=3,
    )

    # Orchestrated workflow
    from shared.subagents import SubAgentOrchestrator

    orchestrator = SubAgentOrchestrator(
        skills=parallel_skills,
        file_paths=file_list,
    )
    results = await orchestrator.run_analysis_phase()
    report = orchestrator.generate_report(results)
"""

from shared.subagents.types import (
    Skill,
    SkillMetadata,
    SkillLoadLevel,
    SubAgentResult,
    LLMSubAgentResult,
)
from shared.subagents.subagent import (
    SubAgent,
    run_subagents_parallel,
    compile_analysis_report,
)
from shared.subagents.llm_subagent import (
    LLMSubAgent,
    run_llm_subagents_parallel,
    compile_llm_analysis_report,
    get_subagent_prompt,
    DEFAULT_SUBAGENT_PROMPTS,
)
from shared.subagents.orchestrator import (
    SubAgentOrchestrator,
    LLMSubAgentOrchestrator,
    HybridOrchestrator,
)

__all__ = [
    # Types
    "Skill",
    "SkillMetadata",
    "SkillLoadLevel",
    "SubAgentResult",
    "LLMSubAgentResult",
    # Simple sub-agents
    "SubAgent",
    "run_subagents_parallel",
    "compile_analysis_report",
    # LLM sub-agents
    "LLMSubAgent",
    "run_llm_subagents_parallel",
    "compile_llm_analysis_report",
    "get_subagent_prompt",
    "DEFAULT_SUBAGENT_PROMPTS",
    # Orchestrators
    "SubAgentOrchestrator",
    "LLMSubAgentOrchestrator",
    "HybridOrchestrator",
]
