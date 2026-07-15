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
}

export interface Slide {
  title: string;
  bullets: string[];
  speaker_notes: string;
  chart_data?: ChartData | null;
  chart_image_url?: string;
  code_example?: CodeExample | null;
}

export interface Lecture {
  id: string;
  title: string;
  audience_level: AudienceLevel;
  learning_objectives: string[];
  slides: Slide[];
}
