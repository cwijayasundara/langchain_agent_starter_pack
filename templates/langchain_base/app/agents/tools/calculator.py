"""Calculator tool for mathematical operations."""

from langchain_core.tools import tool


@tool
def calculator_tool(expression: str) -> str:
    """
    Evaluate a mathematical expression.

    Args:
        expression: A mathematical expression to evaluate (e.g., "2 + 2", "sqrt(16)", "sin(pi/2)")

    Returns:
        The result of the calculation as a string.
    """
    import math

    # Safe eval with math functions
    allowed_names = {
        k: v for k, v in math.__dict__.items() if not k.startswith("_")
    }
    allowed_names.update({
        "abs": abs,
        "round": round,
        "min": min,
        "max": max,
        "sum": sum,
        "pow": pow,
    })

    try:
        # Remove any potentially dangerous characters
        safe_expr = "".join(c for c in expression if c in "0123456789+-*/.() ,eEpiPI")
        safe_expr = safe_expr.replace("PI", "pi").replace("E", "e")

        result = eval(safe_expr, {"__builtins__": {}}, allowed_names)
        return str(result)
    except Exception as e:
        return f"Error evaluating expression: {e}"
