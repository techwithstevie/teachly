"""
Pydantic schema for full college-style courses.

- Concepts are taught with runnable code demonstrations
- speaker_notes = complete instructor TRANSCRIPT
"""
from pydantic import BaseModel, Field
from typing import List, Optional, Literal

AudienceLevel = Literal["beginner", "intermediate", "advanced"]
CourseSize = Literal["small", "medium", "large"]
ProgrammingLanguage = Literal["python", "javascript", "typescript", "react", "react-native", "expo", "swift", "kotlin", "java", "go", "rust", "cpp"]


class CodeExample(BaseModel):
    language: ProgrammingLanguage = "python"
    code: str = Field(
        description="Complete runnable code that DEMONSTRATES the concept being taught"
    )
    explanation: str = Field(
        description="What the code shows and how it maps to the concept"
    )
    expected_output: str = Field(
        default="",
        description="What students should see when they run the code (stdout or result summary)",
    )




class Lesson(BaseModel):
    lesson_number: int
    title: str
    duration_minutes: int = 75
    learning_objectives: List[str]
    summary: str = Field(
        description="2-3 paragraph overview of what this lesson covers"
    )
    code_example: Optional[CodeExample] = None
    lesson_transcript_intro: str = Field(
        default="",
        description="Opening lecture monologue — full spoken transcript",
    )
    readings: List[str] = Field(
        default_factory=list,
        description="Suggested readings as plain strings",
    )
    key_takeaways: List[str]
    lesson_transcript_close: str = Field(
        default="",
        description="Closing monologue — full spoken transcript",
    )


class CourseOutline(BaseModel):
    title: str
    subtitle: str = ""
    audience_level: AudienceLevel
    description: str
    prerequisites: List[str]
    learning_outcomes: List[str]
    total_weeks: int
    size: CourseSize = Field(description="Course size: small, medium, or large")
    lessons: List[dict] = Field(
        description="List of lesson outlines with lesson_number, title, duration_minutes, focus"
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
    size: CourseSize = Field(description="Course size: small, medium, or large")
    lessons: List[Lesson]