#!/usr/bin/env python3
"""Analyze a CSV file and output statistics.

Environment variables:
    SKILL_ARG_FILE: Path to CSV file to analyze
    SKILL_ARG_COLUMNS: Comma-separated columns to analyze (optional)
"""

import os
import sys
import json
from pathlib import Path

try:
    import pandas as pd
    import numpy as np
except ImportError:
    print("Error: pandas and numpy are required. Install with: pip install pandas numpy")
    sys.exit(1)


def analyze_dataframe(df: pd.DataFrame, columns: list[str] | None = None) -> dict:
    """Analyze a DataFrame and return statistics."""
    if columns:
        df = df[columns]

    results = {
        "shape": {"rows": len(df), "columns": len(df.columns)},
        "columns": list(df.columns),
        "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
        "missing_values": df.isnull().sum().to_dict(),
        "statistics": {},
        "correlations": None,
    }

    # Numeric columns statistics
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    if len(numeric_cols) > 0:
        stats = df[numeric_cols].describe().to_dict()
        results["statistics"]["numeric"] = stats

        # Correlations
        if len(numeric_cols) > 1:
            corr = df[numeric_cols].corr().to_dict()
            results["correlations"] = corr

    # Categorical columns
    cat_cols = df.select_dtypes(include=["object", "category"]).columns
    if len(cat_cols) > 0:
        cat_stats = {}
        for col in cat_cols:
            value_counts = df[col].value_counts().head(10).to_dict()
            cat_stats[col] = {
                "unique_values": df[col].nunique(),
                "top_values": value_counts,
            }
        results["statistics"]["categorical"] = cat_stats

    # Date columns
    date_cols = df.select_dtypes(include=["datetime64"]).columns
    if len(date_cols) > 0:
        date_stats = {}
        for col in date_cols:
            date_stats[col] = {
                "min": str(df[col].min()),
                "max": str(df[col].max()),
                "range_days": (df[col].max() - df[col].min()).days,
            }
        results["statistics"]["datetime"] = date_stats

    return results


def main():
    file_path = os.environ.get("SKILL_ARG_FILE")
    columns_str = os.environ.get("SKILL_ARG_COLUMNS", "")

    if not file_path:
        print("Error: SKILL_ARG_FILE environment variable is required")
        sys.exit(1)

    path = Path(file_path)
    if not path.exists():
        print(f"Error: File not found: {file_path}")
        sys.exit(1)

    # Parse columns
    columns = [c.strip() for c in columns_str.split(",") if c.strip()] or None

    # Load data
    try:
        if path.suffix.lower() == ".csv":
            df = pd.read_csv(path, parse_dates=True)
        elif path.suffix.lower() in (".xlsx", ".xls"):
            df = pd.read_excel(path)
        elif path.suffix.lower() == ".json":
            df = pd.read_json(path)
        elif path.suffix.lower() == ".parquet":
            df = pd.read_parquet(path)
        else:
            print(f"Error: Unsupported file format: {path.suffix}")
            sys.exit(1)
    except Exception as e:
        print(f"Error loading file: {e}")
        sys.exit(1)

    # Analyze
    results = analyze_dataframe(df, columns)

    # Output as JSON
    print(json.dumps(results, indent=2, default=str))


if __name__ == "__main__":
    main()
