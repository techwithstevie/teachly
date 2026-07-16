export type ChartType = "line" | "bar" | "scatter" | "heatmap";
export type AudienceLevel = "beginner" | "intermediate" | "advanced";

export interface ChartData {
  chart_type: ChartType;
  title: string;
  x_label: string;
  y_label: string;
  x_values: number[];
  y_values: number[];
  series_name?: string;
  matrix?: number[][] | null;
}

export interface CodeExample {
  language: "python";
  code: string;
  explanation: string;
  expected_output?: string;
}

export interface QuizQuestion {
  question: string;
  options: string[];
  correct_index: number;
  explanation: string;
}

export interface HomeworkItem {
  title: string;
  description: string;
  estimated_minutes: number;
  learning_goals?: string[];
  starter_code?: string;
  build_process: string;
  solution_code: string;
  solution_walkthrough: string;
  sample_output?: string;
}

export interface CapstoneProject {
  title: string;
  overview: string;
  objectives: string[];
  requirements: string[];
  rubrics?: string[];
  build_process: string;
  solution_architecture: string;
  solution_code: string;
  solution_walkthrough: string;
  sample_output?: string;
}

export interface Slide {
  title: string;
  bullets: string[];
  speaker_notes: string;
  chart_data?: ChartData | null;
  chart_image_url?: string;
  code_example?: CodeExample | null;
}

export interface ClassSession {
  class_number: number;
  title: string;
  duration_minutes: number;
  learning_objectives: string[];
  summary: string;
  class_transcript_intro?: string;
  readings: string[];
  slides: Slide[];
  quiz: QuizQuestion[];
  homework: HomeworkItem[];
  key_takeaways: string[];
  class_transcript_close?: string;
}

export interface Module {
  module_number: number;
  title: string;
  description: string;
  classes: ClassSession[];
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
  modules: Module[];
  capstone_project: CapstoneProject;
}