import json
from langchain_core.tools import tool

from src.services.visualization_service import create_chart_data


def build_visualization_tools(shared_rows: list[dict], result_sink: dict | None = None) -> list:
    """Factory that builds a thin tool wrapper around visualization_service."""

    @tool
    def create_chart_data_tool(
        chart_type: str = "bar",
        x_key: str = "",
        y_key: str = "",
        title: str = "Dataset Chart",
    ) -> str:
        """Prepare compact chart JSON (bar, line, or pie) from query results."""
        # Step 1: Format rows into Recharts-ready payload via visualization_service
        chart = create_chart_data(
            rows=shared_rows,
            chart_type=chart_type,
            x_key=x_key,
            y_key=y_key,
            title=title,
        )

        # Step 2: Save full chart payload in `result_sink` for UI rendering without bloating LLM context
        if result_sink is not None and chart.get("ok"):
            result_sink["chart"] = chart

        return json.dumps({"ok": chart.get("ok"), "chart_type": chart.get("chart_type"), "points": chart.get("points_count", 0)})

    return [create_chart_data_tool]
