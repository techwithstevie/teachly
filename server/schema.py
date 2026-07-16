"""
Pydantic schema for full college-style courses.
speaker_notes = complete instructor TRANSCRIPT (word-for-word teach-aloud script).
"""
from pydantic import BaseModel, Field
from typing import List, Optional, Literal

AudienceLevel = Literal["beginner", "intermediate", "advanced"]
ChartType = Literal["line", "bar", "scatter", "heatmap"]


class ChartData(BaseModel):
    chart_type: ChartType = Field(
        description="Type of chart best suited to illustrate this concept"
    )
    title: str
    x_label: str
    y_label: str
    x_values: List[float] = []
    y_values: List[float] = []
    series_name: Optional[str] = "Series 1"
    matrix: Optional[List[List[float]]] = None


class CodeExample(BaseModel):
    language: Literal["python"] = "python"
    code: str
    explanation: str


class QuizQuestion(BaseModel):
    question: str
    options: List[str] = Field(description="Exactly 4 multiple-choice options")
    correct_index: int = Field(description="0-based index of the correct option")
    explanation: str


class HomeworkItem(BaseModel):
    title: str
    description: str
    estimated_minutes: int = 30


class Slide(BaseModel):
    title: str
    bullets: List[str] = Field(
        description="4-8 short on-slide bullet points (student-facing)"
    )
    speaker_notes: str = Field(
        description=(
            "COMPLETE teaching TRANSCRIPT for this slide only: a full word-for-word "
            "script the instructor can read aloud (minimum ~250-450 words). "
            "Must teach the concept fully—definitions, intuition, examples, "
            "common mistakes, transitions to the next idea. "
            "NOT a short summary and NOT a restatement of the bullets."
        )
    )
    chart_data: Optional[ChartData] = None
    code_example: Optional[CodeExample] = None


class ClassSession(BaseModel):
    """One class meeting within a module (like one college class period)."""
    class_number: int
    title: str
    duration_minutes: int = 75
    learning_objectives: List[str]
    summary: str = Field(
        description="2-3 paragraph overview of what this class covers"
    )
    class_transcript_intro: str = Field(
        default="",
        description=(
            "Opening lecture monologue for the start of class (warm-up, agenda, "
            "motivation)—full spoken transcript, not bullet points"
        ),
    )
    readings: List[str] = Field(
        default_factory=list,
        description="Suggested readings as plain strings",
    )
    slides: List[Slide] = Field(
        description="Full slide deck (target 10-16 slides)"
    )
    quiz: List[QuizQuestion] = Field(
        default_factory=list,
        description="3-5 formative quiz questions",
    )
    homework: List[HomeworkItem] = Field(
        default_factory=list,
        description="1-3 homework assignments",
    )
    key_takeaways: List[str]
    class_transcript_close: str = Field(
        default="",
        description=(
            "Closing monologue: recap, what to practice, preview of next class—"
            "full spoken transcript"
        ),
    )


class Module(BaseModel):
    module_number: int
    title: str
    description: str
    classes: List[ClassSession]


class CourseOutlineClass(BaseModel):
    class_number: int
    title: str
    duration_minutes: int = 75
    focus: str = Field(description="1-2 sentence description of class focus")


class CourseOutlineModule(BaseModel):
    module_number: int
    title: str
    description: str
    classes: List[CourseOutlineClass]


class CourseOutline(BaseModel):
    title: str
    subtitle: str = ""
    audience_level: AudienceLevel
    description: str
    prerequisites: List[str]
    learning_outcomes: List[str]
    total_weeks: int
    modules: List[CourseOutlineModule]
    capstone_project: str


class Course(BaseModel):
    id: Optional[str] = None
    title: str
    subtitle: str = ""
    audience_level: AudienceLevel
    description: str
    prerequisites: List[str]
    learning_outcomes: List[str]
    total_weeks: int
    modules: List[Module]
    capstone_project: str