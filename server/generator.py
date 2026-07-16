"""
Multi-step course generator for gpt-oss:120b-cloud via local Ollama.

1) CourseOutline (modules + class titles + structured capstone plan)
2) Expand each class: transcripts, code demos, homework with solutions

Pedagogy rules:
- Teach with runnable code demonstrations (worked examples)
- Homework & capstone include instructor solution + build process
"""
import json
import re
import ollama
from schema import (
    Course,
    CourseOutline,
    Module,
    ClassSession,
    CapstoneProject,
)

SYSTEM_PROMPT = """Reasoning: low

You are a senior university professor who teaches by DEMONSTRATION.
Every concept is shown with real, runnable Python code.
Homework and capstone always include a complete instructor worked example
and a clear build-process narrative so students know what quality looks like
and how to construct it.

speaker_notes is a FULL ORAL TRANSCRIPT (not short notes). When a slide has
code_example, the transcript must live-code walkthrough: explain each part,
what to expect when run, and how it proves the concept.

You MUST respond with ONLY valid JSON matching the required schema.
No markdown fences, no chain-of-thought, no channel markers.
Raw JSON only, starting with { and ending with }.

Use EXACTLY snake_case field names. Do NOT use camelCase.

Format rules:
- readings: array of plain STRINGS only
- chart x_values and y_values: NUMBERS only
- code must be complete enough to run (imports included)
- homework solution_code and capstone solution_code are REQUIRED full examples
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
    "expectedOutput": "expected_output",
    "learningGoals": "learning_goals",
    "starterCode": "starter_code",
    "buildProcess": "build_process",
    "solutionCode": "solution_code",
    "solutionWalkthrough": "solution_walkthrough",
    "sampleOutput": "sample_output",
    "solutionArchitecture": "solution_architecture",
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


def _normalize_code_example(code_ex) -> dict | None:
    if code_ex is None:
        return None
    if isinstance(code_ex, str):
        return {
            "language": "python",
            "code": code_ex,
            "explanation": "Demonstration of the concept taught on this slide.",
            "expected_output": "",
        }
    if not isinstance(code_ex, dict):
        return None
    code_ex = _rename_keys(code_ex)
    code_ex.setdefault("language", "python")
    if code_ex.get("language") not in ("python",):
        code_ex["language"] = "python"
    code_ex.setdefault("code", "")
    code_ex["code"] = str(code_ex["code"])
    code_ex.setdefault("explanation", "")
    code_ex["explanation"] = str(code_ex["explanation"])
    code_ex.setdefault("expected_output", "")
    code_ex["expected_output"] = str(code_ex["expected_output"])
    if not code_ex["code"].strip():
        return None
    return code_ex


def _normalize_homework_item(h: dict) -> dict:
    h = _rename_keys(h)
    h.setdefault("title", "Homework")
    h.setdefault("description", "")
    h["title"] = str(h["title"])
    h["description"] = str(h["description"])
    try:
        h["estimated_minutes"] = int(h.get("estimated_minutes", 45))
    except (TypeError, ValueError):
        h["estimated_minutes"] = 45

    goals = h.get("learning_goals") or []
    if not isinstance(goals, list):
        goals = [str(goals)]
    h["learning_goals"] = [str(g) for g in goals]

    h.setdefault("starter_code", "")
    h["starter_code"] = str(h.get("starter_code") or "")

    h.setdefault("build_process", "")
    h["build_process"] = str(h.get("build_process") or "")
    if len(h["build_process"].strip()) < 40:
        h["build_process"] = (
            h["build_process"].strip()
            + "\n\nBuild process: (1) clarify inputs/outputs from the requirements, "
            "(2) write the smallest runnable sketch, (3) implement core logic with tests, "
            "(4) add edge cases and documentation, (5) compare against the reference solution."
        ).strip()

    # Accept alternate keys models invent
    if not h.get("solution_code"):
        h["solution_code"] = (
            h.get("reference_solution")
            or h.get("example_solution")
            or h.get("answer_code")
            or ""
        )
    h["solution_code"] = str(h.get("solution_code") or "")
    if not h["solution_code"].strip():
        h["solution_code"] = (
            "# Instructor reference solution placeholder\n"
            "# Re-generate if empty — must demonstrate a complete answer.\n"
            f'print("Complete the assignment: {h["title"]}")\n'
        )

    h.setdefault("solution_walkthrough", "")
    h["solution_walkthrough"] = str(h.get("solution_walkthrough") or "")
    if len(h["solution_walkthrough"].strip()) < 40:
        h["solution_walkthrough"] = (
            "Walkthrough: The solution_code implements the full assignment requirements. "
            "Read it top-to-bottom: imports and setup first, core algorithm next, "
            "then evaluation/printing. Compare each function to the corresponding "
            "requirement in the description and build_process."
        )

    h.setdefault("sample_output", "")
    h["sample_output"] = str(h.get("sample_output") or "")
    return h


def _normalize_capstone(raw) -> dict:
    """Capstone may arrive as a string (legacy) or a full object."""
    if raw is None:
        raw = {}
    if isinstance(raw, str):
        text = raw.strip()
        return {
            "title": "Capstone Project",
            "overview": text or "Apply course concepts in an end-to-end project.",
            "objectives": [
                "Integrate major course techniques into one system",
                "Evaluate results with appropriate metrics",
                "Document design decisions and limitations",
            ],
            "requirements": [
                "Working Python implementation",
                "Brief report of method and results",
                "Reproducible run instructions",
            ],
            "rubrics": [
                "Correctness and completeness (40%)",
                "Code quality and reproducibility (25%)",
                "Evaluation and analysis (25%)",
                "Documentation (10%)",
            ],
            "build_process": (
                "Phase 1 — Scope: turn the overview into concrete inputs/outputs.\n"
                "Phase 2 — Data/setup: prepare sample data and project layout.\n"
                "Phase 3 — Core model/logic: implement the main algorithm.\n"
                "Phase 4 — Evaluation: metrics, plots, error analysis.\n"
                "Phase 5 — Package: README, requirements, sample run.\n"
                f"Project context:\n{text}"
            ),
            "solution_architecture": (
                "Instructor exemplar structure: (1) data loading, (2) preprocessing, "
                "(3) core algorithm module, (4) evaluation script, (5) main entrypoint. "
                "Keep modules small and testable."
            ),
            "solution_code": (
                '"""Instructor capstone exemplar — expand during generation."""\n'
                "def main():\n"
                '    print("Capstone exemplar: implement end-to-end pipeline here")\n'
                "\n"
                "if __name__ == '__main__':\n"
                "    main()\n"
            ),
            "solution_walkthrough": (
                "The exemplar is organized as a small pipeline. Start from main(), "
                "then implement each phase in build_process. Replace the stub with "
                "course-specific algorithms and real evaluation."
            ),
            "sample_output": "Capstone exemplar: implement end-to-end pipeline here\n",
        }

    if not isinstance(raw, dict):
        return _normalize_capstone(str(raw))

    c = _rename_keys(raw)
    # If model nested under "project" etc.
    for k in ("project", "details", "capstone_details"):
        if k in c and isinstance(c[k], dict):
            inner = _rename_keys(c[k])
            inner.update({kk: vv for kk, vv in c.items() if kk != k})
            c = inner
            break

    c.setdefault("title", "Capstone Project")
    c["title"] = str(c["title"])

    for text_key in (
        "overview",
        "build_process",
        "solution_architecture",
        "solution_code",
        "solution_walkthrough",
        "sample_output",
    ):
        c.setdefault(text_key, "")
        if not isinstance(c[text_key], str):
            c[text_key] = str(c[text_key] or "")

    if not c["overview"]:
        c["overview"] = "End-to-end project applying the full course skill set."

    for list_key in ("objectives", "requirements", "rubrics"):
        c.setdefault(list_key, [])
        if isinstance(c[list_key], str):
            c[list_key] = [c[list_key]]
        if not isinstance(c[list_key], list):
            c[list_key] = [str(c[list_key])]
        c[list_key] = [str(x) for x in c[list_key]]

    if not c["objectives"]:
        c["objectives"] = ["Deliver a working end-to-end system using course methods"]
    if not c["requirements"]:
        c["requirements"] = [
            "Runnable Python project",
            "Evaluation of results",
            "Short design write-up",
        ]
    if not c["rubrics"]:
        c["rubrics"] = [
            "Technical correctness (40%)",
            "Depth of analysis (30%)",
            "Code quality (20%)",
            "Communication (10%)",
        ]

    if len(c["build_process"].strip()) < 60:
        c["build_process"] = (
            "Phase 1: Requirements → checklist of inputs, outputs, metrics.\n"
            "Phase 2: Scaffold repo and sample data.\n"
            "Phase 3: Implement core algorithms taught in the course.\n"
            "Phase 4: Evaluate, ablate, and document failures.\n"
            "Phase 5: Polish README and reproduce results from a clean environment.\n"
            + c["build_process"]
        )

    if not c.get("solution_code") or len(c["solution_code"].strip()) < 40:
        c["solution_code"] = (
            '"""Instructor capstone reference implementation (exemplar)."""\n'
            "from __future__ import annotations\n"
            "\n"
            "def load_data():\n"
            '    """Load or synthesize a small demo dataset."""\n'
            "    return [0, 1, 2, 3, 4]\n"
            "\n"
            "def fit_model(data):\n"
            '    """Placeholder for course algorithms (replace with real logic)."""\n'
            "    return {'mean': sum(data) / max(len(data), 1)}\n"
            "\n"
            "def evaluate(model, data):\n"
            "    return {'n': len(data), **model}\n"
            "\n"
            "def main():\n"
            "    data = load_data()\n"
            "    model = fit_model(data)\n"
            "    metrics = evaluate(model, data)\n"
            "    print(metrics)\n"
            "\n"
            "if __name__ == '__main__':\n"
            "    main()\n"
        )

    if len(c["solution_architecture"].strip()) < 40:
        c["solution_architecture"] = (
            "Modules: load_data → fit_model → evaluate → main. "
            "Data flows one way; evaluation is separate from training so students "
            "can swap algorithms without rewriting I/O."
        )

    if len(c["solution_walkthrough"].strip()) < 40:
        c["solution_walkthrough"] = (
            "Walkthrough: Start at main(). load_data builds a minimal dataset so the "
            "pipeline runs offline. fit_model is where course algorithms belong. "
            "evaluate reports metrics students can compare. Extend each function "
            "following build_process phases without breaking the pipeline contract."
        )

    c.setdefault("sample_output", "")
    c["sample_output"] = str(c.get("sample_output") or "")
    return c


def _normalize_slide(slide: dict) -> dict:
    if not isinstance(slide, dict):
        return slide

    slide["code_example"] = _normalize_code_example(slide.get("code_example"))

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
        if isinstance(h, str):
            fixed_hw.append(
                _normalize_homework_item(
                    {
                        "title": "Homework",
                        "description": h,
                        "build_process": "Follow the description and implement in Python.",
                        "solution_code": f'print("Solution for: {h[:80]}")\n',
                        "solution_walkthrough": "See solution_code for the reference approach.",
                    }
                )
            )
            continue
        if isinstance(h, dict):
            fixed_hw.append(_normalize_homework_item(h))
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
    data["capstone_project"] = _normalize_capstone(data.get("capstone_project"))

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
    temperature: float = 0.15,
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
            options={"temperature": temperature, "num_predict": num_predict},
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
Design a complete college course outline with a RICH capstone object.

Topic / subject: "{topic}"
Audience level: {audience_level}
Target weeks: {weeks}
Target modules: {num_modules}
Classes per module: about {classes_per_module}

Use EXACTLY these snake_case field names:
title, subtitle, audience_level, description, prerequisites, learning_outcomes,
total_weeks, modules, capstone_project

modules[]: module_number, title, description, classes
classes[]: class_number, title, duration_minutes, focus

capstone_project MUST be an OBJECT (not a string) with:
title, overview, objectives, requirements, rubrics,
build_process, solution_architecture, solution_code,
solution_walkthrough, sample_output

Capstone rules:
- overview: multi-paragraph project brief
- build_process: phased how-to build narrative (students follow this)
- solution_code: substantial Python instructor exemplar (worked example)
- solution_walkthrough: explain how the exemplar was built
- solution_architecture: modules and data flow

Return ONLY the CourseOutline JSON.
"""
    outline, _ = _chat_json(
        model,
        prompt,
        CourseOutline,
        normalize=_normalize_course_outline_dict,
        num_predict=12288,
        temperature=0.15,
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
Expand ONE college class into a FULL teaching package.

Course: {course_title}
Module: {module_title}
Class number: {class_number}
Class title: {class_title}
Class focus: {class_focus}
Audience level: {audience_level}
Target slides: {target_slides}

=== TEACH WITH CODE (CRITICAL) ===
- Every technical concept must be DEMONSTRATED with runnable Python.
- At least 70% of content slides must include a code_example object.
- Minimum 6 slides with code_example (more is better).
- code_example fields: language ("python"), code, explanation, expected_output
- code must include imports and be runnable as a small demo
- speaker_notes on code slides: live walkthrough of the code (line/section level),
  what happens at runtime, and how the output proves the concept

=== TRANSCRIPTS ===
- speaker_notes: full oral transcript per slide (~250-500 words), NOT bullet restatement
- class_transcript_intro: 400-700 word opening monologue
- class_transcript_close: 300-500 word closing monologue

=== HOMEWORK WITH INSTRUCTOR SOLUTION (CRITICAL) ===
Provide 2 homework items. Each homework object MUST include:
title, description, estimated_minutes, learning_goals,
starter_code (optional stubs),
build_process (step-by-step how to build it),
solution_code (COMPLETE instructor reference solution in Python),
solution_walkthrough (explain the solution),
sample_output

Students should see a model of excellent work AND how it was constructed.

=== OTHER FIELDS ===
snake_case only:
class_number, title, duration_minutes, learning_objectives, summary,
class_transcript_intro, readings, slides, quiz, homework, key_takeaways,
class_transcript_close

slides[]: title, bullets, speaker_notes, chart_data, code_example
chart_data: chart_type, title, x_label, y_label, x_values, y_values, series_name, matrix
quiz: question, options, correct_index, explanation

Format:
- readings: plain strings only
- chart axes: numbers only
- At least 2 slides with numeric chart_data
- learning_objectives: 4-6; quiz: 4 MCQs; key_takeaways: 4-6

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


def expand_capstone(
    course_title: str,
    topic: str,
    audience_level: str,
    learning_outcomes: list,
    draft: CapstoneProject,
    model: str = "gpt-oss:120b-cloud",
) -> CapstoneProject:
    """Second pass: ensure capstone has rich exemplar code + build process."""
    prompt = f"""
Expand this course capstone into a FULL instructor package with a real worked example.

Course: {course_title}
Topic: {topic}
Audience: {audience_level}
Learning outcomes: {learning_outcomes}

Draft title: {draft.title}
Draft overview: {draft.overview}

Return a CapstoneProject JSON object with snake_case fields:
title, overview, objectives, requirements, rubrics,
build_process, solution_architecture, solution_code,
solution_walkthrough, sample_output

Requirements:
- overview: 2-4 rich paragraphs
- objectives: 4-6 measurable goals
- requirements: concrete deliverables
- rubrics: grading criteria
- build_process: detailed multi-phase HOW TO BUILD (students follow this)
- solution_architecture: clear module/data-flow design of the exemplar
- solution_code: substantial complete Python instructor solution (worked example)
  that a strong student project would resemble — not a 5-line stub
- solution_walkthrough: explain how the solution was built and how it maps to requirements
- sample_output: realistic example output/metrics

This is the model answer students can learn from after attempting the project.
"""
    try:
        result, _ = _chat_json(
            model,
            prompt,
            CapstoneProject,
            normalize=_normalize_capstone,
            num_predict=12288,
            temperature=0.2,
        )
        return result
    except Exception as e:
        print(f"[expand_capstone] failed, using draft: {e}")
        return CapstoneProject.model_validate(_normalize_capstone(draft.model_dump()))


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

    log("Expanding capstone with instructor exemplar solution…")
    capstone = expand_capstone(
        course_title=outline.title,
        topic=topic,
        audience_level=audience_level,
        learning_outcomes=outline.learning_outcomes,
        draft=outline.capstone_project,
        model=model,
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
        capstone_project=capstone,
    )


def generate_lecture(
    topic: str,
    audience_level: str = "intermediate",
    num_slides: int = 8,
    model: str = "gpt-oss:120b-cloud",
    **kwargs,
) -> Course:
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