"""
Render ChartData to PNG files for the lecture UI and exports.
"""
import os
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from schema import ChartData

CHARTS_DIR = "generated_charts"
os.makedirs(CHARTS_DIR, exist_ok=True)


def render_chart(chart: ChartData, filename: str) -> str:
    path = os.path.join(CHARTS_DIR, filename)
    fig, ax = plt.subplots(figsize=(8, 5))

    x = list(chart.x_values or [])
    y = list(chart.y_values or [])
    n = min(len(x), len(y))
    x, y = x[:n], y[:n]

    if chart.chart_type == "line":
        ax.plot(x, y, marker="o", label=chart.series_name or "Series")
        ax.legend()
    elif chart.chart_type == "bar":
        ax.bar([str(v) for v in x], y, label=chart.series_name or "Series")
        ax.legend()
    elif chart.chart_type == "scatter":
        ax.scatter(x, y, label=chart.series_name or "Series")
        ax.legend()
    elif chart.chart_type == "heatmap":
        matrix = chart.matrix
        if matrix:
            arr = np.array(matrix, dtype=float)
            im = ax.imshow(arr, aspect="auto", cmap="viridis")
            fig.colorbar(im, ax=ax)
        else:
            ax.text(0.5, 0.5, "No matrix data", ha="center", va="center")
    else:
        ax.plot(x, y)

    ax.set_title(chart.title or "Chart")
    ax.set_xlabel(chart.x_label or "X")
    ax.set_ylabel(chart.y_label or "Y")
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)
    return path