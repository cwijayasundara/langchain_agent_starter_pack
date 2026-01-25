"""Multi-agent pattern catalog and suggester.

This module provides pattern definitions and an LLM-powered suggester
for choosing appropriate multi-agent architectures.

Available Patterns:
- **supervisor**: Central coordinator routes to specialized workers
- **parallel**: Concurrent execution with semaphore control
- **hierarchical**: Multi-level supervisor hierarchy
- **network**: Peer-to-peer A2A communication
- **human-in-loop**: Human approval gates
- **single**: Simple ReAct + Tools pattern

Example Usage:

    # List all patterns
    from shared.patterns import get_all_patterns
    for pattern in get_all_patterns():
        print(f"{pattern.name}: {pattern.description}")

    # Get specific pattern
    from shared.patterns import get_pattern
    supervisor = get_pattern("supervisor")
    print(supervisor.use_cases)

    # Use pattern suggester (rule-based)
    from shared.patterns import suggest_pattern_interactive
    recommendation = suggest_pattern_interactive(
        "I need parallel code analysis with security and complexity checks"
    )
    print(recommendation)

    # Use LLM-powered suggester
    from shared.patterns import PatternSuggesterAgent
    from langchain_openai import ChatOpenAI

    suggester = PatternSuggesterAgent(llm=ChatOpenAI())
    result = await suggester.suggest("Build a customer support system")
    print(result.top_recommendation.pattern.name)
"""

from shared.patterns.catalog import (
    AgentPattern,
    PatternCategory,
    PatternComplexity,
    PATTERN_CATALOG,
    get_pattern,
    get_all_patterns,
    get_patterns_for_template,
    get_patterns_by_category,
    get_patterns_by_complexity,
    # Individual patterns for direct access
    SUPERVISOR_PATTERN,
    PARALLEL_SWARM_PATTERN,
    HIERARCHICAL_PATTERN,
    NETWORK_MESH_PATTERN,
    HUMAN_IN_LOOP_PATTERN,
    REACT_TOOLS_PATTERN,
)
from shared.patterns.suggester_agent import (
    PatternSuggesterAgent,
    PatternRecommendation,
    SuggesterResult,
    suggest_pattern_interactive,
)
from shared.patterns.prompts import (
    PATTERN_SUGGESTER_SYSTEM_PROMPT,
    PATTERN_ANALYSIS_PROMPT_TEMPLATE,
    format_analysis_prompt,
    format_comparison_prompt,
)

__all__ = [
    # Pattern types
    "AgentPattern",
    "PatternCategory",
    "PatternComplexity",
    # Catalog access
    "PATTERN_CATALOG",
    "get_pattern",
    "get_all_patterns",
    "get_patterns_for_template",
    "get_patterns_by_category",
    "get_patterns_by_complexity",
    # Individual patterns
    "SUPERVISOR_PATTERN",
    "PARALLEL_SWARM_PATTERN",
    "HIERARCHICAL_PATTERN",
    "NETWORK_MESH_PATTERN",
    "HUMAN_IN_LOOP_PATTERN",
    "REACT_TOOLS_PATTERN",
    # Suggester
    "PatternSuggesterAgent",
    "PatternRecommendation",
    "SuggesterResult",
    "suggest_pattern_interactive",
    # Prompts
    "PATTERN_SUGGESTER_SYSTEM_PROMPT",
    "PATTERN_ANALYSIS_PROMPT_TEMPLATE",
    "format_analysis_prompt",
    "format_comparison_prompt",
]
