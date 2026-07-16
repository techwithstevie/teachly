import type { Course, AudienceLevel } from "./types/course";

const BASE_URL = "http://localhost:5001";

export interface GenerateCourseParams {
  topic: string;
  audience_level: AudienceLevel;
  num_modules?: number;
  classes_per_module?: number;
  weeks?: number;
  target_slides_per_class?: number;
  model?: string;
}

export type ProgressHandler = (message: string) => void;

export async function generateCourseStream(
  params: GenerateCourseParams,
  onProgress: ProgressHandler
): Promise<Course> {
  const res = await fetch(`${BASE_URL}/course/generate/stream`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Accept: "text/event-stream",
    },
    body: JSON.stringify({
      topic: params.topic,
      audience_level: params.audience_level,
      num_modules: params.num_modules ?? 4,
      classes_per_module: params.classes_per_module ?? 3,
      weeks: params.weeks ?? 12,
      target_slides_per_class: params.target_slides_per_class ?? 12,
      model: params.model ?? "gpt-oss:120b-cloud",
    }),
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(
      (err as { error?: string }).error || `Request failed: ${res.status}`
    );
  }
  if (!res.body) {
    throw new Error("No response body for SSE stream");
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let course: Course | null = null;

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const parts = buffer.split("\n\n");
    buffer = parts.pop() ?? "";

    for (const part of parts) {
      const line = part
        .split("\n")
        .map((l) => l.trim())
        .find((l) => l.startsWith("data:"));
      if (!line) continue;

      const jsonStr = line.replace(/^data:\s*/, "");
      let event: {
        type: string;
        message?: string;
        course?: Course;
      };
      try {
        event = JSON.parse(jsonStr);
      } catch {
        continue;
      }

      if (event.type === "progress" && event.message) {
        onProgress(event.message);
      } else if (event.type === "complete" && event.course) {
        course = event.course;
      } else if (event.type === "error") {
        throw new Error(event.message || "Generation failed");
      }
    }
  }

  if (!course) {
    throw new Error("Stream ended without a complete course");
  }
  return course;
}

export async function generateCourse(
  params: GenerateCourseParams
): Promise<Course> {
  const res = await fetch(`${BASE_URL}/course/generate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      topic: params.topic,
      audience_level: params.audience_level,
      num_modules: params.num_modules ?? 4,
      classes_per_module: params.classes_per_module ?? 3,
      weeks: params.weeks ?? 12,
      target_slides_per_class: params.target_slides_per_class ?? 12,
      model: params.model ?? "gpt-oss:120b-cloud",
    }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(
      (err as { error?: string }).error || `Request failed: ${res.status}`
    );
  }
  return res.json();
}

export async function exportCourse(courseId: string): Promise<void> {
  const res = await fetch(`${BASE_URL}/course/export`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ course_id: courseId }),
  });
  if (!res.ok) throw new Error(`Export failed: ${res.status}`);
  const blob = await res.blob();
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "course.pptx";
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.URL.revokeObjectURL(url);
}