"""
Pydantic schema that Ollama's structured output is constrained to.
This guarantees every lecture we generate has the same shape.
"""
from pydantic import BaseModel, Field
from typing import List, Optional, Literal


class ChartData(BaseModel):
    chart_type: Literal["line", "bar", "scatter", "heatmap"] = Field(
        description="Type of chart best suited to illustrate this concept"
    )
    title: str
    x_label: str
    y_label: str
    # For line/bar/scatter: x_values + y_values (same length)
    # For heatmap: y_values is a flat list, treat as matrix rows via matrix_rows/cols
    x_values: List[float] = []
    y_values: List[float] = []
    series_name: Optional[str] = "Series 1"
    matrix: Optional[List[List[float]]] = None  # used only for heatmap


class CodeExample(BaseModel):
    language: Literal["python"] = "python"
    code: str
    explanation: str


class Slide(BaseModel):
    title: str
    bullets: List[str] = Field(description="3-6 concise teaching bullet points")
    speaker_notes: str = Field(description="Full paragraph script for the presenter to speak aloud")
    chart_data: Optional[ChartData] = None
    code_example: Optional[CodeExample] = None


class Lecture(BaseModel):
    title: str
    audience_level: Literal["beginner", "intermediate", "advanced"]
    learning_objectives: List[str]
    slides: List[Slide]
