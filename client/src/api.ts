import type { Lecture, AudienceLevel } from "./types/lecture";

const BASE_URL = "http://localhost:5001";

export async function generateLecture(
  topic: string,
  audienceLevel: AudienceLevel
): Promise<Lecture> {
  const res = await fetch(`${BASE_URL}/lecture/generate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ topic, audience_level: audienceLevel }),
  });
  if (!res.ok) throw new Error(`Request failed: ${res.status}`);
  return res.json();
}

export async function exportLecture(lectureId: string): Promise<void> {
  const res = await fetch(`${BASE_URL}/lecture/export`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ lecture_id: lectureId }),
  });
  if (!res.ok) throw new Error(`Export failed: ${res.status}`);
  const blob = await res.blob();
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "lecture.pptx";
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.URL.revokeObjectURL(url);
}
