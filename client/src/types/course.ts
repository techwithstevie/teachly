export type AudienceLevel = "beginner" | "intermediate" | "advanced";
export type CourseSize = "small" | "medium" | "large";

export interface CodeExample {
  language: "python";
  code: string;
  explanation: string;
  expected_output?: string;
}

export interface Lesson {
  lesson_number: number;
  title: string;
  duration_minutes: number;
  learning_objectives: string[];
  summary: string;
  code_example?: CodeExample;
  lesson_transcript_intro?: string;
  readings: string[];
  key_takeaways: string[];
  lesson_transcript_close?: string;
}

export interface Course {
  id: string;
  title: string;
  subtitle: string;
  audience_level: AudienceLevel;
  description: string;
  prerequisites: string[];
  learning_outcomes: string[];
  total_weeks: number;
  size: CourseSize;
  lessons: Lesson[];
}