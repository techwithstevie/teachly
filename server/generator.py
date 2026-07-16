"""
Multi-step course generator for gpt-oss:120b-cloud via local Ollama.

1) Generate CourseOutline (modules + class titles)
2) Expand each class into a full ClassSession with complete teaching transcripts

Normalizes camelCase keys, dict readings, and non-numeric chart axes before Pydantic.
Strips Harmony channel artifacts when present.
"""
import json
import re
import ollama
from schema import Course, CourseOutline, Module, ClassSession

SYSTEM_PROMPT = """Reasoning: low

You are a senior university professor delivering live lectures. Your job is to
produce COMPLETE teachable materials so another instructor can present without
improvising.

For every slide, speaker_notes is a FULL ORAL TRANSCRIPT: complete sentences,
classroom voice, examples, analogies, board-work narration, and checks for
understanding. The instructor should be able to read speaker_notes aloud and
successfully teach that section without adding their own content.

You MUST respond with ONLY valid JSON matching the required schema.
No markdown, no code fences, no chain-of-thought, no channel markers.
Output raw JSON only, starting with { and ending with }.

Use EXACTLY snake_case field names. Do NOT use camelCase.

Special rules:
- readings: array of plain STRINGS only
- chart x_values and y_values: NUMBERS only
- speaker_notes: long full transcript per slide (never short bullet restatement)
- class_transcript_intro and class_transcript_close: full spoken monologues
"""

HARMONY_CHANNEL_PATTERN = re.compile(
    r"<\|channel\|>\s*analysis\s*<\|message\|>.*?(?:<\|end\|>|<\|start\|>)",
    re.DOTALL,
)
HARMONY_FINAL_MARKER = re.compile(
    r"<\|channel\|>\s*final\s*<\|message\|>",
    re.IGNORECASE,
)
HARMONY_STRAY_TAGS = re.compile(r"<\|[a-z_]+\|>", re.IGNORECASE)

FIELD_ALIASES = {
    "courseTitle": "title",
    "course_title": "title",
    "subject": "subtitle",
    "audience": "audience_level",
    "audienceLevel": "audience_level",
    "weeks": "total_weeks",
    "totalWeeks": "total_weeks",
    "learningOutcomes": "learning_outcomes",
    "objectives": "learning_outcomes",
    "capstoneProject": "capstone_project",
    "capstone": "capstone_project",
    "moduleNumber": "module_number",
    "moduleTitle": "title",
    "moduleDescription": "description",
    "classNumber": "class_number",
    "classTitle": "title",
    "classFocus": "focus",
    "durationMinutes": "duration_minutes",
    "learningObjectives": "learning_objectives",
    "keyTakeaways": "key_takeaways",
    "speakerNotes": "speaker_notes",
    "chartData": "chart_data",
    "codeExample": "code_example",
    "chartType": "chart_type",
    "xLabel": "x_label",
    "yLabel": "y_label",
    "xValues": "x_values",
    "yValues": "y_values",
    "seriesName": "series_name",
    "type": "chart_type",
    "x": "x_values",
    "y": "y_values",
    "label": "series_name",
    "correctIndex": "correct_index",
    "estimatedMinutes": "estimated_minutes",
    "classTranscriptIntro": "class_transcript_intro",
    "classTranscriptClose": "class_transcript_close",
}


def _camel_to_snake(name: str) -> str:
    out = []
    for i, ch in enumerate(name):
        if ch.isupper() and i > 0:
            out.append("_")
            out.append(ch.lower())
        else:
            out.append(ch.lower() if ch.isupper() else ch)
    return "".join(out)


def _rename_keys(obj):
    if isinstance(obj, list):
        return [_rename_keys(x) for x in obj]
    if not isinstance(obj, dict):
        return obj
    renamed = {}
    for key, value in obj.items():
        if key in FIELD_ALIASES:
            new_key = FIELD_ALIASES[key]
        else:
            snake = _camel_to_snake(key)
            new_key = FIELD_ALIASES.get(snake, snake)
        if new_key in renamed and renamed[new_key] not in (None, "", [], {}):
            continue
        renamed[new_key] = _rename_keys(value)
    return renamed


def _strip_harmony_artifacts(raw: str) -> str:
    raw = HARMONY_CHANNEL_PATTERN.sub("", raw)
    final_match = HARMONY_FINAL_MARKER.search(raw)
    if final_match:
        raw = raw[final_match.end() :]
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


def _to_float(value, default=0.0) -> float:
    if value is None:
        return default
    if isinstance(value, bool):
        return float(int(value))
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        s = value.strip().replace(",", "")
        try:
            return float(s)
        except ValueError:
            return default
    return default


def _looks_numeric(s) -> bool:
    try:
        float(str(s).strip().replace(",", ""))
        return True
    except ValueError:
        return False


def _coerce_numeric_list(values, categorical_fallback=True):
    if not values or not isinstance(values, list):
        return [], None

    floats = []
    all_numeric = True
    labels = []
    for i, v in enumerate(values):
        labels.append(str(v) if v is not None else "")
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            floats.append(float(v))
        elif isinstance(v, str):
            s = v.strip().replace(",", "")
            try:
                floats.append(float(s))
            except ValueError:
                all_numeric = False
                floats.append(float(i) if categorical_fallback else 0.0)
        else:
            all_numeric = False
            floats.append(float(i) if categorical_fallback else _to_float(v))

    if not all_numeric and categorical_fallback:
        return [float(i) for i in range(len(values))], labels
    return floats, None


def _normalize_chart_data(chart: dict) -> dict:
    if not isinstance(chart, dict):
        return {
            "chart_type": "line",
            "title": "Chart",
            "x_label": "X",
            "y_label": "Y",
            "x_values": [],
            "y_values": [],
            "series_name": "Series 1",
            "matrix": None,
        }

    points = chart.pop("points", None)
    if points and isinstance(points, list) and all(isinstance(p, dict) for p in points):
        chart["x_values"] = [p.get("x") for p in points]
        chart["y_values"] = [p.get("y") for p in points]

    categories = chart.pop("categories", None) or chart.pop("x_labels", None)

    normalized = {}
    for key, value in chart.items():
        new_key = FIELD_ALIASES.get(key, key)
        if new_key == key and any(c.isupper() for c in str(key)):
            new_key = _camel_to_snake(str(key))
        normalized[new_key] = value

    ct = normalized.get("chart_type", "line")
    if isinstance(ct, str):
        ct = ct.lower().strip()
        if ct not in ("line", "bar", "scatter", "heatmap"):
            looks_cat = categories or any(
                isinstance(x, str) and not _looks_numeric(x)
                for x in (normalized.get("x_values") or [])
            )
            ct = "bar" if looks_cat else "line"
    normalized["chart_type"] = ct

    x_raw = normalized.get("x_values") or []
    y_raw = normalized.get("y_values") or []

    x_vals, x_labels = _coerce_numeric_list(x_raw, categorical_fallback=True)
    y_vals, _ = _coerce_numeric_list(y_raw, categorical_fallback=False)

    if categories and isinstance(categories, list) and categories:
        x_vals = [float(i) for i in range(len(categories))]
        x_labels = [str(c) for c in categories]

    normalized["x_values"] = x_vals
    normalized["y_values"] = y_vals if y_vals else [0.0] * len(x_vals)

    n = min(len(normalized["x_values"]), len(normalized["y_values"]))
    if n == 0:
        normalized["x_values"] = [0.0, 1.0, 2.0]
        normalized["y_values"] = [1.0, 2.0, 3.0]
        n = 3
    normalized["x_values"] = normalized["x_values"][:n]
    normalized["y_values"] = normalized["y_values"][:n]

    normalized.setdefault("title", "Chart")
    x_label = normalized.get("x_label") or "X"
    if x_labels:
        short = ", ".join(f"{i}={lab}" for i, lab in enumerate(x_labels[:8]))
        x_label = f"{x_label} [{short}]"
    normalized["x_label"] = x_label
    normalized.setdefault("y_label", "Y")
    normalized.setdefault("series_name", "Series 1")

    matrix = normalized.get("matrix")
    if matrix and isinstance(matrix, list):
        coerced_matrix = []
        for row in matrix:
            if isinstance(row, list):
                coerced_matrix.append([_to_float(c) for c in row])
        normalized["matrix"] = coerced_matrix or None
    else:
        normalized["matrix"] = None

    return normalized


def _coerce_reading(item) -> str:
    if item is None:
        return ""
    if isinstance(item, str):
        return item.strip()
    if isinstance(item, dict):
        title = (
            item.get("title")
            or item.get("name")
            or item.get("work")
            or item.get("reading")
            or ""
        )
        source = (
            item.get("source")
            or item.get("author")
            or item.get("citation")
            or item.get("url")
            or item.get("publisher")
            or ""
        )
        year = item.get("year") or item.get("date") or ""
        parts = [str(p).strip() for p in (title, source, year) if p]
        if parts:
            return " — ".join(parts)
        return " — ".join(str(v) for v in item.values() if v)
    return str(item)


def _normalize_slide(slide: dict) -> dict:
    if not isinstance(slide, dict):
        return slide

    code_ex = slide.get("code_example")
    if isinstance(code_ex, str):
        slide["code_example"] = {
            "language": "python",
            "code": code_ex,
            "explanation": "",
        }
    elif isinstance(code_ex, dict):
        code_ex = _rename_keys(code_ex)
        code_ex.setdefault("language", "python")
        code_ex.setdefault("code", "")
        code_ex.setdefault("explanation", "")
        if code_ex.get("language") not in ("python",):
            code_ex["language"] = "python"
        slide["code_example"] = code_ex

    chart = slide.get("chart_data")
    if isinstance(chart, dict):
        slide["chart_data"] = _normalize_chart_data(chart)
    elif chart is not None and not isinstance(chart, dict):
        slide["chart_data"] = None

    slide.setdefault("bullets", [])
    if slide["bullets"] and not all(isinstance(b, str) for b in slide["bullets"]):
        slide["bullets"] = [str(b) for b in slide["bullets"]]

    notes = slide.get("speaker_notes") or ""
    if not isinstance(notes, str):
        notes = str(notes)
    slide["speaker_notes"] = notes.strip()

    slide.setdefault("title", "Untitled Slide")
    if not isinstance(slide.get("title"), str):
        slide["title"] = str(slide.get("title") or "Untitled Slide")
    return slide


def _normalize_class_session(data: dict) -> dict:
    data = _rename_keys(data)

    data.setdefault("class_number", 1)
    try:
        data["class_number"] = int(data["class_number"])
    except (TypeError, ValueError):
        data["class_number"] = 1

    data.setdefault("title", "Untitled Class")
    if not isinstance(data["title"], str):
        data["title"] = str(data["title"])

    data.setdefault("duration_minutes", 75)
    try:
        data["duration_minutes"] = int(data["duration_minutes"])
    except (TypeError, ValueError):
        data["duration_minutes"] = 75

    for list_key in ("learning_objectives", "key_takeaways"):
        data.setdefault(list_key, [])
        if not isinstance(data[list_key], list):
            data[list_key] = [str(data[list_key])]
        data[list_key] = [str(x) for x in data[list_key]]

    data.setdefault("summary", "")
    if not isinstance(data["summary"], str):
        data["summary"] = str(data["summary"] or "")

    data.setdefault("class_transcript_intro", "")
    data.setdefault("class_transcript_close", "")
    if not isinstance(data.get("class_transcript_intro"), str):
        data["class_transcript_intro"] = str(data.get("class_transcript_intro") or "")
    if not isinstance(data.get("class_transcript_close"), str):
        data["class_transcript_close"] = str(data.get("class_transcript_close") or "")

    data.setdefault("readings", [])
    if not isinstance(data["readings"], list):
        data["readings"] = [data["readings"]]
    data["readings"] = [
        r for r in (_coerce_reading(item) for item in data["readings"]) if r
    ]

    data.setdefault("slides", [])
    if not isinstance(data["slides"], list):
        data["slides"] = []
    data["slides"] = [
        _normalize_slide(s) if isinstance(s, dict) else s for s in data["slides"]
    ]

    data.setdefault("quiz", [])
    if not isinstance(data["quiz"], list):
        data["quiz"] = []
    fixed_quiz = []
    for q in data["quiz"]:
        if not isinstance(q, dict):
            continue
        q = _rename_keys(q)
        q.setdefault("question", "")
        q["question"] = str(q["question"])
        opts = q.get("options") or ["A", "B", "C", "D"]
        if not isinstance(opts, list):
            opts = [str(opts)]
        q["options"] = [str(o) for o in opts][:4]
        while len(q["options"]) < 4:
            q["options"].append(f"Option {len(q['options']) + 1}")
        try:
            q["correct_index"] = int(q.get("correct_index", 0))
        except (TypeError, ValueError):
            q["correct_index"] = 0
        q["correct_index"] = max(0, min(3, q["correct_index"]))
        q.setdefault("explanation", "")
        q["explanation"] = str(q["explanation"])
        fixed_quiz.append(q)
    data["quiz"] = fixed_quiz

    data.setdefault("homework", [])
    if not isinstance(data["homework"], list):
        data["homework"] = []
    fixed_hw = []
    for h in data["homework"]:
        if not isinstance(h, dict):
            if isinstance(h, str):
                fixed_hw.append(
                    {"title": "Homework", "description": h, "estimated_minutes": 30}
                )
            continue
        h = _rename_keys(h)
        h.setdefault("title", "Homework")
        h.setdefault("description", "")
        h["title"] = str(h["title"])
        h["description"] = str(h["description"])
        try:
            h["estimated_minutes"] = int(h.get("estimated_minutes", 30))
        except (TypeError, ValueError):
            h["estimated_minutes"] = 30
        fixed_hw.append(h)
    data["homework"] = fixed_hw

    return data


def _normalize_course_outline_dict(data: dict) -> dict:
    data = _rename_keys(data)

    if "title" not in data or not data.get("title"):
        data["title"] = data.get("subtitle") or "Untitled Course"
    data.setdefault("subtitle", "")

    level = data.get("audience_level", "intermediate")
    if isinstance(level, str):
        level = level.strip().lower()
        if level not in ("beginner", "intermediate", "advanced"):
            level = "intermediate"
    data["audience_level"] = level

    data.setdefault("description", data.get("subtitle") or data["title"])
    data.setdefault("prerequisites", [])
    if not isinstance(data["prerequisites"], list):
        data["prerequisites"] = [str(data["prerequisites"])]
    data["prerequisites"] = [str(p) for p in data["prerequisites"]]

    data.setdefault("learning_outcomes", [])
    if not data.get("learning_outcomes") and data.get("objectives"):
        data["learning_outcomes"] = data["objectives"]
    if not isinstance(data["learning_outcomes"], list):
        data["learning_outcomes"] = [str(data["learning_outcomes"])]
    data["learning_outcomes"] = [str(x) for x in data["learning_outcomes"]]

    data.setdefault("total_weeks", 12)
    try:
        data["total_weeks"] = int(data["total_weeks"])
    except (TypeError, ValueError):
        data["total_weeks"] = 12

    data.setdefault("modules", [])
    if not data.get("capstone_project"):
        data["capstone_project"] = (
            "Complete a capstone project applying the course concepts end-to-end."
        )
    if not isinstance(data["capstone_project"], str):
        data["capstone_project"] = str(data["capstone_project"])

    for mod in data.get("modules", []):
        if not isinstance(mod, dict):
            continue
        mod.setdefault("module_number", 1)
        try:
            mod["module_number"] = int(mod["module_number"])
        except (TypeError, ValueError):
            mod["module_number"] = 1
        mod.setdefault("title", "Untitled Module")
        mod.setdefault("description", "")
        mod.setdefault("classes", [])
        for cls in mod["classes"]:
            if not isinstance(cls, dict):
                continue
            cls.setdefault("class_number", 1)
            try:
                cls["class_number"] = int(cls["class_number"])
            except (TypeError, ValueError):
                cls["class_number"] = 1
            cls.setdefault("title", "Untitled Class")
            cls.setdefault("duration_minutes", 75)
            try:
                cls["duration_minutes"] = int(cls["duration_minutes"])
            except (TypeError, ValueError):
                cls["duration_minutes"] = 75
            if not cls.get("focus"):
                cls["focus"] = (
                    cls.get("description")
                    or cls.get("summary")
                    or cls.get("title")
                    or "Class focus"
                )
            cls["focus"] = str(cls["focus"])

    return data


def _chat_json(
    model: str,
    user_prompt: str,
    schema_model,
    max_retries: int = 2,
    normalize=None,
    num_predict: int = 8192,
):
    last_error = None
    for attempt in range(max_retries):
        response = ollama.chat(
            model=model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            format=schema_model.model_json_schema(),
            think=False,
            options={"temperature": 0.15, "num_predict": num_predict},
        )
        raw = response["message"]["content"]
        try:
            cleaned = _extract_json(raw)
            data = json.loads(cleaned)
            if normalize:
                data = normalize(data)
            return schema_model.model_validate(data), raw
        except Exception as e:
            last_error = e
            print(f"[generator] attempt {attempt + 1} failed: {e}")
            print(f"[generator] raw preview: {raw[:400]!r}")
            continue
    raise RuntimeError(
        f"JSON generation failed after {max_retries} attempts: {last_error}"
    )


def generate_course_outline(
    topic: str,
    audience_level: str = "intermediate",
    num_modules: int = 4,
    classes_per_module: int = 3,
    weeks: int = 12,
    model: str = "gpt-oss:120b-cloud",
) -> CourseOutline:
    prompt = f"""
Design a complete college course outline.

Topic / subject: "{topic}"
Audience level: {audience_level}
Target weeks: {weeks}
Target modules: {num_modules}
Classes per module: about {classes_per_module}

IMPORTANT — use EXACTLY these snake_case field names (not camelCase):
title, subtitle, audience_level, description, prerequisites, learning_outcomes,
total_weeks, modules, capstone_project
Inside modules: module_number, title, description, classes
Inside classes: class_number, title, duration_minutes, focus

Requirements:
- University-caliber structure (like a semester course)
- Prerequisites and measurable learning outcomes
- Modules that progress from foundations to advanced application
- Each class has a clear title and focus
- A substantial capstone_project description (string)

Return ONLY the CourseOutline JSON.
"""
    outline, _ = _chat_json(
        model,
        prompt,
        CourseOutline,
        normalize=_normalize_course_outline_dict,
        num_predict=8192,
    )
    return outline


def generate_class_session(
    course_title: str,
    module_title: str,
    class_title: str,
    class_number: int,
    class_focus: str,
    audience_level: str,
    model: str = "gpt-oss:120b-cloud",
    target_slides: int = 12,
) -> ClassSession:
    prompt = f"""
Expand ONE college class into a FULL teaching package that another instructor
can deliver by reading the transcripts aloud — they should NOT need to invent
explanations themselves.

Course: {course_title}
Module: {module_title}
Class number: {class_number}
Class title: {class_title}
Class focus: {class_focus}
Audience level: {audience_level}
Target slides: {target_slides}

=== TRANSCRIPT REQUIREMENTS (MOST IMPORTANT) ===
- speaker_notes on EVERY slide is a COMPLETE SECTION TRANSCRIPT, not "notes".
- Write as if you are speaking to students for 3–6 minutes per slide.
- Minimum ~250 words per slide; aim 300–500 words for concept-heavy slides.
- Include: motivation, clear definition, intuition, worked example, common
  mistakes, and a transition sentence into the next topic.
- Do NOT merely restate the bullets. Bullets are for the projector; speaker_notes
  is the full lecture for that section.
- class_transcript_intro: 400–700 word opening monologue (welcome, why this matters,
  agenda, prerequisites reminder).
- class_transcript_close: 300–500 word closing monologue (recap, practice advice,
  preview of next class).

Use EXACTLY these snake_case field names:
class_number, title, duration_minutes, learning_objectives, summary,
class_transcript_intro, readings, slides, quiz, homework, key_takeaways,
class_transcript_close

Each slide: title, bullets, speaker_notes, chart_data, code_example
chart_data: chart_type, title, x_label, y_label, x_values, y_values, series_name, matrix
code_example: language, code, explanation
quiz: question, options, correct_index, explanation
homework: title, description, estimated_minutes

CRITICAL format rules:
- readings: array of plain strings only
  Good: ["Bishop 2006 Chapter 2", "sklearn neighbors docs"]
  Bad: [{{"title": "...", "source": "..."}}]
- chart x_values/y_values: numbers only
  Good: x_values [0,1,2], y_values [0.62, 0.88, 0.91]
  Bad: x_values ["Raw", "Standardized", "Min-Max"]

Also include:
- learning_objectives: 4-6
- summary: 2-3 paragraphs
- readings: 2-4 strings
- slides: {target_slides} with 4-8 bullets each
- At least 2 slides with numeric chart_data
- At least 2 slides with code_example; on those slides, speaker_notes must walk
  through the code line-by-line as a spoken tutorial
- quiz: 4 MCQs with 4 options; homework: 2; key_takeaways: 4-6

class_number must be {class_number}.
title must be "{class_title}".

Return ONLY the ClassSession JSON.
"""
    last_error = None
    for attempt in range(2):
        response = ollama.chat(
            model=model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            format=ClassSession.model_json_schema(),
            think=False,
            options={"temperature": 0.2, "num_predict": 16384},
        )
        raw = response["message"]["content"]
        try:
            data = json.loads(_extract_json(raw))
            data = _normalize_class_session(data)
            data["class_number"] = class_number
            data["title"] = class_title
            return ClassSession.model_validate(data)
        except Exception as e:
            last_error = e
            print(f"[generate_class_session] attempt {attempt + 1}: {e}")
            print(f"[generate_class_session] raw preview: {raw[:400]!r}")
    raise RuntimeError(f"Class expansion failed: {last_error}")


def generate_course(
    topic: str,
    audience_level: str = "intermediate",
    num_modules: int = 4,
    classes_per_module: int = 3,
    weeks: int = 12,
    model: str = "gpt-oss:120b-cloud",
    target_slides_per_class: int = 12,
    progress_callback=None,
) -> Course:
    def log(msg: str):
        print(msg)
        if progress_callback:
            progress_callback(msg)

    log(f'Generating course outline for "{topic}"…')
    outline = generate_course_outline(
        topic=topic,
        audience_level=audience_level,
        num_modules=num_modules,
        classes_per_module=classes_per_module,
        weeks=weeks,
        model=model,
    )

    total_classes = sum(len(m.classes) for m in outline.modules)
    done = 0
    modules: list[Module] = []

    log(
        f"Outline ready: {len(outline.modules)} modules, "
        f"{total_classes} classes. Expanding each class…"
    )

    for om in outline.modules:
        log(f"Module {om.module_number}/{len(outline.modules)}: {om.title}")
        classes: list[ClassSession] = []
        for oc in om.classes:
            done += 1
            log(
                f"Expanding class {done}/{total_classes}: "
                f"{oc.title} (Module {om.module_number})"
            )
            session = generate_class_session(
                course_title=outline.title,
                module_title=om.title,
                class_title=oc.title,
                class_number=oc.class_number,
                class_focus=oc.focus,
                audience_level=audience_level,
                model=model,
                target_slides=target_slides_per_class,
            )
            classes.append(session)
        modules.append(
            Module(
                module_number=om.module_number,
                title=om.title,
                description=om.description,
                classes=classes,
            )
        )

    log("Rendering charts and packaging course…")
    return Course(
        title=outline.title,
        subtitle=outline.subtitle,
        audience_level=outline.audience_level,
        description=outline.description,
        prerequisites=outline.prerequisites,
        learning_outcomes=outline.learning_outcomes,
        total_weeks=outline.total_weeks,
        modules=modules,
        capstone_project=outline.capstone_project,
    )


def generate_lecture(
    topic: str,
    audience_level: str = "intermediate",
    num_slides: int = 8,
    model: str = "gpt-oss:120b-cloud",
    **kwargs,
) -> Course:
    """Legacy alias: mini-course with 1 module / 1 class."""
    return generate_course(
        topic=topic,
        audience_level=audience_level,
        num_modules=1,
        classes_per_module=1,
        weeks=1,
        model=model,
        target_slides_per_class=max(num_slides, 10),
    )


if __name__ == "__main__":
    course = generate_course(
        "KNN vs K-Means",
        audience_level="beginner",
        num_modules=2,
        classes_per_module=2,
        weeks=8,
    )
    print(course.model_dump_json(indent=2)[:2000])