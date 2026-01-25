"""LLM-powered pattern suggester agent.

This agent analyzes user requirements and recommends appropriate multi-agent
patterns based on the pattern catalog.
"""

import json
import re
from dataclasses import dataclass, field
from typing import Any

import structlog
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage

from shared.patterns.catalog import (
    AgentPattern,
    PATTERN_CATALOG,
    get_pattern,
    get_all_patterns,
)
from shared.patterns.prompts import (
    PATTERN_SUGGESTER_SYSTEM_PROMPT,
    format_analysis_prompt,
)

logger = structlog.get_logger(__name__)


@dataclass
class PatternRecommendation:
    """A pattern recommendation with rationale.

    Attributes:
        pattern: The recommended pattern
        confidence: Confidence score (0.0 to 1.0)
        rationale: Explanation of why this pattern fits
        considerations: Things to consider when using this pattern
    """

    pattern: AgentPattern
    confidence: float
    rationale: str
    considerations: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "pattern_id": self.pattern.id,
            "pattern_name": self.pattern.name,
            "confidence": self.confidence,
            "rationale": self.rationale,
            "considerations": self.considerations,
            "pattern": self.pattern.to_dict(),
        }


@dataclass
class SuggesterResult:
    """Result from the pattern suggester agent.

    Attributes:
        recommendations: Ranked list of pattern recommendations
        extracted_characteristics: Extracted requirement characteristics
        clarifying_questions: Questions if requirements are unclear
        raw_response: Raw LLM response for debugging
    """

    recommendations: list[PatternRecommendation]
    extracted_characteristics: dict[str, bool] = field(default_factory=dict)
    clarifying_questions: list[str] = field(default_factory=list)
    raw_response: str = ""

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "recommendations": [r.to_dict() for r in self.recommendations],
            "extracted_characteristics": self.extracted_characteristics,
            "clarifying_questions": self.clarifying_questions,
        }

    @property
    def top_recommendation(self) -> PatternRecommendation | None:
        """Get the top recommendation."""
        return self.recommendations[0] if self.recommendations else None


class PatternSuggesterAgent:
    """An LLM-powered agent that suggests multi-agent patterns.

    The agent analyzes user requirements and recommends appropriate patterns
    based on the pattern catalog, considering factors like:
    - Task structure (parallel vs sequential)
    - Coordination needs (central vs distributed)
    - Human oversight requirements
    - Complexity constraints

    Attributes:
        llm: Language model to use for analysis
        temperature: LLM temperature for analysis
    """

    def __init__(
        self,
        llm: BaseChatModel | None = None,
        temperature: float = 0.2,
    ):
        """Initialize the pattern suggester.

        Args:
            llm: Language model instance (optional, can be provided per-call)
            temperature: Temperature for LLM responses
        """
        self.llm = llm
        self.temperature = temperature

    async def suggest(
        self,
        requirements: str,
        template: str = "any",
        complexity: str = "any",
        llm: BaseChatModel | None = None,
    ) -> SuggesterResult:
        """Suggest patterns based on requirements.

        Args:
            requirements: User's requirements description
            template: Preferred template (or "any")
            complexity: Preferred complexity level (or "any")
            llm: Optional LLM to use (overrides instance LLM)

        Returns:
            SuggesterResult with ranked recommendations

        Raises:
            ValueError: If no LLM is provided
        """
        model = llm or self.llm
        if model is None:
            raise ValueError("No LLM provided. Pass an LLM to __init__ or suggest()")

        logger.info(
            "pattern_suggestion_started",
            requirements_length=len(requirements),
            template=template,
            complexity=complexity,
        )

        # Build messages
        system_message = SystemMessage(content=PATTERN_SUGGESTER_SYSTEM_PROMPT)
        user_message = HumanMessage(
            content=format_analysis_prompt(requirements, template, complexity)
        )

        # Call LLM
        try:
            response = await model.ainvoke([system_message, user_message])
            raw_response = response.content if hasattr(response, "content") else str(response)
        except Exception as e:
            logger.error("llm_call_failed", error=str(e))
            # Fall back to rule-based suggestion
            return self._fallback_suggest(requirements)

        # Parse response
        result = self._parse_response(raw_response)
        result.raw_response = raw_response

        logger.info(
            "pattern_suggestion_completed",
            recommendations=len(result.recommendations),
            top_pattern=result.top_recommendation.pattern.id if result.top_recommendation else None,
        )

        return result

    def suggest_sync(
        self,
        requirements: str,
        template: str = "any",
        complexity: str = "any",
        llm: BaseChatModel | None = None,
    ) -> SuggesterResult:
        """Synchronous version of suggest.

        Args:
            requirements: User's requirements description
            template: Preferred template (or "any")
            complexity: Preferred complexity level (or "any")
            llm: Optional LLM to use (overrides instance LLM)

        Returns:
            SuggesterResult with ranked recommendations
        """
        import asyncio

        # Try to get existing event loop, create new one if needed
        try:
            loop = asyncio.get_running_loop()
            # If we're in an async context, we can't use run_until_complete
            # Fall back to rule-based suggestion
            return self._fallback_suggest(requirements)
        except RuntimeError:
            # No running loop, safe to create one
            return asyncio.run(self.suggest(requirements, template, complexity, llm))

    def _parse_response(self, response: str) -> SuggesterResult:
        """Parse LLM response into structured result.

        Args:
            response: Raw LLM response

        Returns:
            Parsed SuggesterResult
        """
        # Try to extract JSON from response
        json_match = re.search(r"```json\s*(.*?)\s*```", response, re.DOTALL)

        if json_match:
            try:
                data = json.loads(json_match.group(1))
                return self._build_result_from_json(data)
            except json.JSONDecodeError:
                logger.warning("json_parse_failed", response_snippet=response[:200])

        # Try to parse the whole response as JSON
        try:
            data = json.loads(response)
            return self._build_result_from_json(data)
        except json.JSONDecodeError:
            pass

        # Fall back to text parsing
        return self._parse_text_response(response)

    def _build_result_from_json(self, data: dict) -> SuggesterResult:
        """Build SuggesterResult from parsed JSON.

        Args:
            data: Parsed JSON data

        Returns:
            SuggesterResult
        """
        recommendations = []

        for rec in data.get("recommendations", []):
            pattern_id = rec.get("pattern_id", "")
            pattern = get_pattern(pattern_id)

            if pattern:
                recommendations.append(
                    PatternRecommendation(
                        pattern=pattern,
                        confidence=rec.get("confidence", 0.5),
                        rationale=rec.get("rationale", ""),
                        considerations=rec.get("considerations", []),
                    )
                )

        return SuggesterResult(
            recommendations=recommendations,
            extracted_characteristics=data.get("extracted_characteristics", {}),
            clarifying_questions=data.get("clarifying_questions", []),
        )

    def _parse_text_response(self, response: str) -> SuggesterResult:
        """Parse text response when JSON parsing fails.

        Args:
            response: Raw text response

        Returns:
            SuggesterResult with best-effort parsing
        """
        recommendations = []
        response_lower = response.lower()

        # Look for pattern mentions and rank them
        pattern_scores: dict[str, float] = {}

        for pattern_id, pattern in PATTERN_CATALOG.items():
            score = 0.0

            # Check for direct mentions
            if pattern_id in response_lower:
                score += 0.3
            if pattern.name.lower() in response_lower:
                score += 0.3

            # Check for recommendation keywords
            patterns_to_check = [
                (rf"recommend.*{pattern_id}", 0.4),
                (rf"{pattern_id}.*best", 0.3),
                (rf"use.*{pattern_id}", 0.2),
            ]
            for regex_pattern, points in patterns_to_check:
                if re.search(regex_pattern, response_lower):
                    score += points

            if score > 0:
                pattern_scores[pattern_id] = min(score, 1.0)

        # Sort by score and create recommendations
        sorted_patterns = sorted(
            pattern_scores.items(),
            key=lambda x: x[1],
            reverse=True,
        )

        for pattern_id, score in sorted_patterns[:3]:  # Top 3
            pattern = get_pattern(pattern_id)
            if pattern:
                recommendations.append(
                    PatternRecommendation(
                        pattern=pattern,
                        confidence=score,
                        rationale=f"Mentioned in analysis with relevance score {score:.2f}",
                    )
                )

        # If no patterns found, return default
        if not recommendations:
            single_pattern = get_pattern("single")
            if single_pattern:
                recommendations.append(
                    PatternRecommendation(
                        pattern=single_pattern,
                        confidence=0.5,
                        rationale="Default recommendation for unclear requirements",
                    )
                )

        return SuggesterResult(recommendations=recommendations)

    def _fallback_suggest(self, requirements: str) -> SuggesterResult:
        """Rule-based fallback suggestion when LLM is unavailable.

        Args:
            requirements: User's requirements description

        Returns:
            SuggesterResult based on keyword matching
        """
        requirements_lower = requirements.lower()
        recommendations = []

        # Keyword-based scoring
        scores: dict[str, float] = {pid: 0.0 for pid in PATTERN_CATALOG}

        # Parallel keywords
        parallel_keywords = ["parallel", "concurrent", "simultaneously", "batch", "swarm"]
        if any(kw in requirements_lower for kw in parallel_keywords):
            scores["parallel"] += 0.4

        # Supervisor keywords
        supervisor_keywords = ["supervisor", "orchestrate", "delegate", "route", "coordinator"]
        if any(kw in requirements_lower for kw in supervisor_keywords):
            scores["supervisor"] += 0.4

        # Hierarchical keywords
        hierarchical_keywords = ["hierarchy", "team lead", "multi-level", "department", "enterprise"]
        if any(kw in requirements_lower for kw in hierarchical_keywords):
            scores["hierarchical"] += 0.4

        # Human-in-loop keywords
        human_keywords = ["human", "approval", "review", "safety", "compliance"]
        if any(kw in requirements_lower for kw in human_keywords):
            scores["human-in-loop"] += 0.4

        # Network keywords
        network_keywords = ["distributed", "mesh", "peer", "microservice", "a2a"]
        if any(kw in requirements_lower for kw in network_keywords):
            scores["network"] += 0.4

        # Simple keywords
        simple_keywords = ["simple", "basic", "single", "prototype", "quick"]
        if any(kw in requirements_lower for kw in simple_keywords):
            scores["single"] += 0.4

        # Sort and create recommendations
        sorted_patterns = sorted(scores.items(), key=lambda x: x[1], reverse=True)

        for pattern_id, score in sorted_patterns:
            if score > 0:
                pattern = get_pattern(pattern_id)
                if pattern:
                    recommendations.append(
                        PatternRecommendation(
                            pattern=pattern,
                            confidence=min(score + 0.3, 1.0),
                            rationale=f"Matched keywords in requirements",
                        )
                    )

        # Default to single if no matches
        if not recommendations:
            single = get_pattern("single")
            if single:
                recommendations.append(
                    PatternRecommendation(
                        pattern=single,
                        confidence=0.5,
                        rationale="Default for general requirements",
                    )
                )

        return SuggesterResult(recommendations=recommendations)


def suggest_pattern_interactive(requirements: str) -> str:
    """Interactive pattern suggestion without LLM (rule-based).

    Args:
        requirements: User's requirements description

    Returns:
        Formatted recommendation string
    """
    suggester = PatternSuggesterAgent()
    result = suggester._fallback_suggest(requirements)

    lines = [
        "## Pattern Recommendations",
        "",
    ]

    for i, rec in enumerate(result.recommendations[:3], 1):
        lines.extend([
            f"### {i}. {rec.pattern.name}",
            f"**Confidence:** {rec.confidence:.0%}",
            f"**Complexity:** {rec.pattern.complexity.value}",
            "",
            rec.pattern.description,
            "",
            "**Use Cases:**",
        ])
        for use_case in rec.pattern.use_cases[:3]:
            lines.append(f"- {use_case}")
        lines.append("")

    return "\n".join(lines)
