"""Chart and table visualization tool for the supervisor agent."""

from __future__ import annotations

import json
from typing import Any

from langchain_core.tools import tool

CHART_TYPES = {"bar", "line", "pie", "table"}


def _parse_data(data: str | list[dict[str, Any]]) -> list[dict[str, Any]]:
    if isinstance(data, list):
        return data
    parsed = json.loads(data)
    if not isinstance(parsed, list):
        raise ValueError("data must be a JSON array of objects")
    return parsed


def _infer_keys(rows: list[dict[str, Any]], x_key: str, y_key: str) -> tuple[str, list[str]]:
    if not rows:
        return x_key or "label", [y_key] if y_key else ["value"]

    keys = list(rows[0].keys())
    x = x_key or keys[0]
    if y_key:
        y_keys = [y_key]
    else:
        numeric = [
            k for k in keys
            if k != x and isinstance(rows[0].get(k), (int, float))
        ]
        y_keys = numeric[:3] if numeric else ([keys[1]] if len(keys) > 1 else ["value"])
    return x, y_keys


@tool
def generate_chart(
    chart_type: str,
    title: str,
    data: str,
    x_key: str = "",
    y_key: str = "",
) -> str:
    """Create a chart or table visualization from analytics query results.

    Use AFTER query_metrics when presenting numeric or tabular data to the user.
    Do NOT manually format markdown tables — call this tool instead.

    Args:
        chart_type: One of 'bar', 'line', 'pie', or 'table'
        title: Chart title shown above the visualization
        data: JSON array string from query_metrics output, e.g.
              '[{"model":"gpt-4o","total_tokens":1200}]'
        x_key: Column for categories/labels (x-axis). Auto-detected if omitted.
        y_key: Numeric column to plot. Auto-detected if omitted.

    Returns:
        JSON chart specification consumed by the UI renderer.
    """
    chart_type = (chart_type or "bar").strip().lower()
    if chart_type not in CHART_TYPES:
        return json.dumps({"error": f"chart_type must be one of {sorted(CHART_TYPES)}"})

    try:
        rows = _parse_data(data)
    except (json.JSONDecodeError, ValueError) as exc:
        return json.dumps({"error": f"Invalid data JSON: {exc}"})

    if not rows:
        return json.dumps({"error": "No data rows to chart"})

    x, y_keys = _infer_keys(rows, x_key.strip(), y_key.strip())

    spec: dict[str, Any] = {
        "type": chart_type,
        "title": title,
        "data": rows,
        "xKey": x,
        "yKeys": y_keys,
        "columns": list(rows[0].keys()),
    }
    return json.dumps(spec)
