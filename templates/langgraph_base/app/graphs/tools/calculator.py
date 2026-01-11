"""Calculator tool for mathematical operations."""

import math
from langchain_core.tools import tool


@tool
def calculator_tool(expression: str) -> str:
    """
    Evaluate a mathematical expression.

    Args:
        expression: A mathematical expression (e.g., "2 + 2", "sqrt(16)")

    Returns:
        The result of the calculation.
    """
    allowed_names = {k: v for k, v in math.__dict__.items() if not k.startswith("_")}
    allowed_names.update({"abs": abs, "round": round, "min": min, "max": max, "pow": pow})

    try:
        safe_expr = "".join(c for c in expression if c in "0123456789+-*/.() ,eEpiPI")
        safe_expr = safe_expr.replace("PI", "pi").replace("E", "e")
        result = eval(safe_expr, {"__builtins__": {}}, allowed_names)
        return str(result)
    except Exception as e:
        return f"Error: {e}"
