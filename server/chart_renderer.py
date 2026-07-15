"""
Renders ChartData objects (produced by the LLM) into PNG images using matplotlib.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import os
from schema import ChartData

CHART_DIR = "generated_charts"
os.makedirs(CHART_DIR, exist_ok=True)


def render_chart(chart: ChartData, filename: str) -> str:
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=150)

    if chart.chart_type == "line":
        ax.plot(chart.x_values, chart.y_values, marker="o", linewidth=2, color="#4f46e5")
    elif chart.chart_type == "bar":
        ax.bar(chart.x_values, chart.y_values, color="#4f46e5")
    elif chart.chart_type == "scatter":
        ax.scatter(chart.x_values, chart.y_values, color="#4f46e5", alpha=0.7)
    elif chart.chart_type == "heatmap":
        matrix = np.array(chart.matrix) if chart.matrix else np.zeros((1, 1))
        im = ax.imshow(matrix, cmap="viridis", aspect="auto")
        fig.colorbar(im, ax=ax)

    ax.set_title(chart.title, fontsize=13, fontweight="bold")
    ax.set_xlabel(chart.x_label)
    ax.set_ylabel(chart.y_label)
    ax.grid(alpha=0.3)
    fig.tight_layout()

    path = os.path.join(CHART_DIR, filename)
    fig.savefig(path)
    plt.close(fig)
    return path
