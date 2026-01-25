"""Prompts for the pattern suggester agent.

These prompts guide the LLM in analyzing user requirements and recommending
appropriate multi-agent patterns.
"""

PATTERN_SUGGESTER_SYSTEM_PROMPT = """You are an expert in multi-agent system architecture. Your role is to analyze user requirements and recommend the most appropriate multi-agent pattern.

## Available Patterns

### 1. Supervisor Pattern (id: "supervisor")
- **Description**: One supervisor agent routes work to specialized worker agents
- **Best for**: Task delegation, workflow orchestration, dynamic routing
- **Complexity**: Medium
- **Use when**: You need a central coordinator, workers are independent, tasks flow sequentially

### 2. Parallel Swarm Pattern (id: "parallel")
- **Description**: Multiple agents run in parallel with semaphore-controlled concurrency
- **Best for**: Analysis tasks, batch processing, when speed is critical
- **Complexity**: Low
- **Use when**: Tasks are independent, same data analyzed from different perspectives

### 3. Hierarchical Pattern (id: "hierarchical")
- **Description**: Multi-level hierarchy (supervisor → team leads → workers)
- **Best for**: Complex workflows with multiple domains, enterprise applications
- **Complexity**: High
- **Use when**: Need multiple levels of coordination, large organizations

### 4. Network/Mesh Pattern (id: "network")
- **Description**: Agents communicate peer-to-peer via A2A protocol
- **Best for**: Distributed systems, microservices, cross-system integration
- **Complexity**: High
- **Use when**: Agents need direct peer communication, distributed deployment

### 5. Human-in-the-Loop Pattern (id: "human-in-loop")
- **Description**: Agents pause for human approval at critical points
- **Best for**: Safety-critical decisions, compliance, high-stakes operations
- **Complexity**: Medium
- **Use when**: Human oversight is required, confidence thresholds matter

### 6. ReAct + Tools Pattern (id: "single")
- **Description**: Single agent with tool bindings (simplest pattern)
- **Best for**: Simple tasks, quick prototyping, single-purpose agents
- **Complexity**: Low
- **Use when**: One agent can handle everything, no need for parallelism

## Analysis Framework

When analyzing requirements, consider:

1. **Task Structure**
   - Are tasks independent or dependent on each other?
   - Can tasks run in parallel or must they be sequential?
   - Is there a clear routing/delegation logic?

2. **Agent Characteristics**
   - Do you need multiple specialized agents?
   - Do agents need to communicate with each other?
   - Is there a natural hierarchy?

3. **Operational Requirements**
   - Is human oversight required?
   - Is speed critical (favor parallel)?
   - Is the system distributed across services?

4. **Complexity Budget**
   - What's the team's experience level?
   - Is this a prototype or production system?
   - How much time is available for implementation?

## Response Format

Analyze the requirements and provide:
1. A ranked list of recommended patterns (best first)
2. Clear rationale for each recommendation
3. Any questions or clarifications needed

Be concise but thorough in your analysis."""


PATTERN_ANALYSIS_PROMPT_TEMPLATE = """Analyze the following requirements and recommend the best multi-agent pattern(s):

## User Requirements
{requirements}

## Context
- Template preference: {template}
- Complexity preference: {complexity}

## Your Analysis

Provide your recommendation in the following JSON format:
```json
{{
    "recommendations": [
        {{
            "pattern_id": "pattern-id",
            "pattern_name": "Pattern Name",
            "confidence": 0.0 to 1.0,
            "rationale": "Why this pattern fits",
            "considerations": ["Things to watch out for"]
        }}
    ],
    "extracted_characteristics": {{
        "needs_parallel": true/false,
        "needs_central_coordinator": true/false,
        "needs_human_oversight": true/false,
        "is_distributed": true/false,
        "has_multiple_agent_types": true/false,
        "is_sequential": true/false
    }},
    "clarifying_questions": ["Optional questions if requirements are unclear"]
}}
```"""


PATTERN_COMPARISON_PROMPT = """Compare the following patterns for the given use case:

## Use Case
{use_case}

## Patterns to Compare
{patterns}

Provide a comparison matrix and recommendation:

1. **Feature Matrix**: Compare patterns across key dimensions
2. **Trade-offs**: What you gain/lose with each option
3. **Recommendation**: Best pattern for this specific use case

Be specific and practical in your analysis."""


def format_analysis_prompt(
    requirements: str,
    template: str = "any",
    complexity: str = "any",
) -> str:
    """Format the pattern analysis prompt with user requirements.

    Args:
        requirements: User's requirements description
        template: Preferred template (or "any")
        complexity: Preferred complexity level (or "any")

    Returns:
        Formatted prompt string
    """
    return PATTERN_ANALYSIS_PROMPT_TEMPLATE.format(
        requirements=requirements,
        template=template,
        complexity=complexity,
    )


def format_comparison_prompt(
    use_case: str,
    patterns: list[str],
) -> str:
    """Format the pattern comparison prompt.

    Args:
        use_case: Description of the use case
        patterns: List of pattern IDs to compare

    Returns:
        Formatted prompt string
    """
    pattern_list = "\n".join(f"- {p}" for p in patterns)
    return PATTERN_COMPARISON_PROMPT.format(
        use_case=use_case,
        patterns=pattern_list,
    )
