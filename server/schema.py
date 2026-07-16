"""
Pydantic schema for full college-style courses.

- Concepts are taught with runnable code demonstrations
- Homework / capstone include instructor worked examples + build process
- speaker_notes = complete instructor TRANSCRIPT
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
    code: str = Field(
        description="Complete runnable Python that DEMONSTRATES the concept being taught"
    )
    explanation: str = Field(
        description="What the code shows and how it maps to the concept"
    )
    expected_output: str = Field(
        default="",
        description="What students should see when they run the code (stdout or result summary)",
    )


class QuizQuestion(BaseModel):
    question: str
    options: List[str] = Field(description="Exactly 4 multiple-choice options")
    correct_index: int = Field(description="0-based index of the correct option")
    explanation: str


class HomeworkItem(BaseModel):
    """Student assignment with a full instructor solution as the model answer."""
    title: str
    description: str = Field(
        description="What the student must build / deliver (requirements)"
    )
    estimated_minutes: int = 45
    learning_goals: List[str] = Field(
        default_factory=list,
        description="What completing this homework should reinforce",
    )
    starter_code: str = Field(
        default="",
        description="Optional scaffold / stubs students start from (Python)",
    )
    build_process: str = Field(
        description=(
            "Step-by-step explanation of HOW to build the solution: design decisions, "
            "order of implementation, how to test, common pitfalls. Written as instructor "
            "guidance students can follow (multi-paragraph)."
        )
    )
    solution_code: str = Field(
        description=(
            "Complete instructor reference solution in Python — the worked example "
            "students can study after attempting (or as a model of quality)."
        )
    )
    solution_walkthrough: str = Field(
        description=(
            "Line-by-line or section-by-section explanation of the solution_code: "
            "why each major block exists, how it satisfies the requirements."
        )
    )
    sample_output: str = Field(
        default="",
        description="Example output / results from running the solution",
    )


class CapstoneProject(BaseModel):
    """Course capstone with full instructor exemplar and build narrative."""
    title: str
    overview: str = Field(
        description="2-4 paragraph project brief: problem, context, why it matters"
    )
    objectives: List[str] = Field(
        description="Measurable project objectives"
    )
    requirements: List[str] = Field(
        description="Concrete deliverables and constraints"
    )
    rubrics: List[str] = Field(
        default_factory=list,
        description="How the project will be evaluated",
    )
    build_process: str = Field(
        description=(
            "End-to-end build process narrative: phases (e.g. data, model, eval, packaging), "
            "milestones, recommended tools, testing strategy. Instructor-quality guidance."
        )
    )
    solution_architecture: str = Field(
        description=(
            "Architecture of the instructor exemplar: modules, data flow, key APIs, "
            "design tradeoffs explained in plain language."
        )
    )
    solution_code: str = Field(
        description=(
            "Substantial instructor reference implementation in Python (can be multi-file "
            "style with clear section comments). Must be a real worked example of the capstone."
        )
    )
    solution_walkthrough: str = Field(
        description=(
            "Detailed walkthrough of the solution_code and architecture — how a student "
            "would recreate it phase by phase."
        )
    )
    sample_output: str = Field(
        default="",
        description="Example results, metrics, or CLI output from the exemplar",
    )


class Slide(BaseModel):
    title: str
    bullets: List[str] = Field(
        description="4-8 short on-slide bullet points (student-facing)"
    )
    speaker_notes: str = Field(
        description=(
            "COMPLETE teaching TRANSCRIPT for this slide: full word-for-word script "
            "(~250-450+ words). Teach the concept fully. When code_example is present, "
            "the transcript MUST walk through the code line-by-line as a live demo."
        )
    )
    chart_data: Optional[ChartData] = None
    code_example: Optional[CodeExample] = None


class ClassSession(BaseModel):
    class_number: int
    title: str
    duration_minutes: int = 75
    learning_objectives: List[str]
    summary: str = Field(
        description="2-3 paragraph overview of what this class covers"
    )
    class_transcript_intro: str = Field(
        default="",
        description="Opening lecture monologue — full spoken transcript",
    )
    readings: List[str] = Field(
        default_factory=list,
        description="Suggested readings as plain strings",
    )
    slides: List[Slide] = Field(
        description="Full slide deck (target 10-16 slides)"
    )
    quiz: List[QuizQuestion] = Field(default_factory=list)
    homework: List[HomeworkItem] = Field(
        default_factory=list,
        description="1-3 homework items each with solution + build process",
    )
    key_takeaways: List[str]
    class_transcript_close: str = Field(
        default="",
        description="Closing monologue — full spoken transcript",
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
    capstone_project: CapstoneProject = Field(
        description="Full capstone with exemplar solution and build process"
    )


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
    capstone_project: CapstoneProject