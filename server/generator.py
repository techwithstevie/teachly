"""
Calls gpt-oss:120b-cloud through the local Ollama daemon.

Cloud models are accessed via `ollama signin` + local Ollama on
http://localhost:11434. No OLLAMA_API_KEY is required.

gpt-oss uses OpenAI's Harmony format (analysis vs final channels). This
file forces low reasoning and strips channel artifacts before JSON validation.
"""
import json
import re
import ollama
from schema import Lecture

SYSTEM_PROMPT = """Reasoning: low

You are an expert AI Engineering and Machine Learning professor.
You design clear, technically accurate, well-structured lectures for teaching others.

You MUST respond with ONLY valid JSON matching the required schema.
Do not include any markdown formatting, code fences, headers, chain-of-thought,
analysis, or explanatory text before or after the JSON.
Do not output any channel markers, tags, or reasoning trace of any kind.
Output raw JSON only, starting with { and ending with }.

Use EXACTLY these field names, no substitutes:
title, audience_level, learning_objectives, slides
Each slide must use: title, bullets, speaker_notes, chart_data, code_example
chart_data must use: chart_type, title, x_label, y_label, x_values, y_values, series_name, matrix
code_example must be an OBJECT (not a string) with: language, code, explanation

Every lecture must include:
- A logical progression from fundamentals to the target concept
- At least one slide with a chart_data block that illustrates a real ML concept
  (e.g. loss curves, accuracy vs epochs, attention weights, bias-variance tradeoff)
- At least one slide with a short, correct, runnable Python code_example
- Speaker notes written as if you are talking out loud to a class, not just bullet restatement
Keep bullets concise (max ~12 words each). Do not pad with fluff.
"""

KEY_ALIASES = {
    "lecture_title": "title",
    "audience": "audience_level",
    "objectives": "learning_objectives",
    "key_takeaways": "learning_objectives",
}

CHART_KEY_ALIASES = {
    "type": "chart_type",
    "x": "x_values",
    "y": "y_values",
    "label": "series_name",
}

HARMONY_CHANNEL_PATTERN = re.compile(
    r"<\|channel\|>\s*analysis\s*<\|message\|>.*?(?:<\|end\|>|<\|start\|>)",
    re.DOTALL,
)
HARMONY_FINAL_MARKER = re.compile(
    r"<\|channel\|>\s*final\s*<\|message\|>",
    re.IGNORECASE,
)
HARMONY_STRAY_TAGS = re.compile(r"<\|[a-z_]+\|>", re.IGNORECASE)


def _strip_harmony_artifacts(raw: str) -> str:
    raw = HARMONY_CHANNEL_PATTERN.sub("", raw)

    final_match = HARMONY_FINAL_MARKER.search(raw)
    if final_match:
        raw = raw[final_match.end():]

    raw = HARMONY_STRAY_TAGS.sub("", raw)
    return raw.strip()


def _extract_json(raw: str) -> str:
    raw = _strip_harmony_artifacts(raw)

    fence_match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", raw, re.DOTALL)
    if fence_match:
        return fence_match.group(1)

    start = raw.find("{")
    end = raw.rfind("}")
    if start != -1 and end != -1 and end > start:
        return raw[start : end + 1]

    return raw


def _normalize_chart_data(chart: dict) -> dict:
    normalized = {}
    points = chart.pop("points", None)
    if points and isinstance(points, list) and all(isinstance(p, dict) for p in points):
        chart["x_values"] = [p.get("x") for p in points]
        chart["y_values"] = [p.get("y") for p in points]

    for key, value in chart.items():
        new_key = CHART_KEY_ALIASES.get(key, key)
        normalized[new_key] = value

    normalized.setdefault("chart_type", "line")
    normalized.setdefault("title", "Chart")
    normalized.setdefault("x_label", "X")
    normalized.setdefault("y_label", "Y")
    normalized.setdefault("x_values", [])
    normalized.setdefault("y_values", [])
    return normalized


def _normalize_lecture_dict(data: dict) -> dict:
    normalized = {}
    for key, value in data.items():
        new_key = KEY_ALIASES.get(key, key)
        normalized[new_key] = value

    normalized.setdefault("title", "Untitled Lecture")
    normalized.setdefault("audience_level", "intermediate")
    normalized.setdefault("learning_objectives", [])
    normalized.setdefault("slides", [])

    for slide in normalized.get("slides", []):
        code_ex = slide.get("code_example")
        if isinstance(code_ex, str):
            slide["code_example"] = {
                "language": "python",
                "code": code_ex,
                "explanation": "",
            }
        chart = slide.get("chart_data")
        if isinstance(chart, dict):
            slide["chart_data"] = _normalize_chart_data(chart)

    return normalized


def generate_lecture(
    topic: str,
    audience_level: str = "intermediate",
    num_slides: int = 8,
    model: str = "gpt-oss:120b-cloud",
    max_retries: int = 2,
) -> Lecture:
    user_prompt = f"""
Create a complete lecture on: "{topic}"
Audience level: {audience_level}
Target slide count: {num_slides}

Structure it as: intro/motivation, core concepts, at least one chart-based slide,
at least one code-example slide, a worked example or intuition slide, and a
wrap-up/summary slide with key takeaways.

Respond with ONLY the final JSON object. Do not think out loud. Do not use
an analysis phase. Go directly to the final JSON answer.
"""

    last_error = None
    for attempt in range(max_retries):
        # Local Ollama daemon (after `ollama signin` for cloud models)
        response = ollama.chat(
            model=model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            format=Lecture.model_json_schema(),
            think=False,
            options={
                "temperature": 0.1,
                "num_predict": 4096,
            },
        )

        raw_content = response["message"]["content"]

        try:
            cleaned = _extract_json(raw_content)
            data = json.loads(cleaned)
            data = _normalize_lecture_dict(data)
            return Lecture.model_validate(data)
        except Exception as e:
            last_error = e
            print(f"[generate_lecture] attempt {attempt + 1} failed: {e}")
            print(f"[generate_lecture] raw content preview: {raw_content[:300]!r}")
            continue

    raise RuntimeError(
        f"Failed to get valid structured JSON from {model} after "
        f"{max_retries} attempts. Last error: {last_error}"
    )


if __name__ == "__main__":
    lecture = generate_lecture("Attention Mechanisms in Transformers", num_slides=6)
    print(lecture.model_dump_json(indent=2))