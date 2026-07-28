"""
Multi-step course generator for gpt-oss:120b-cloud via local Ollama.

1) CourseOutline (modules + class titles + structured course plan)
2) Expand each class: transcripts, code demos

Pedagogy rules:
- Teach with runnable code demonstrations (worked examples)
"""
import json
import re
import ollama
from typing import Any
from schema import (
    Course,
    CourseOutline,
    Lesson,
)

SYSTEM_PROMPT = """Reasoning: low

You are a senior university professor who teaches by DEMONSTRATION.
Every concept is shown with real, runnable code in the appropriate programming language.
Speaker_notes is a FULL ORAL TRANSCRIPT (not short notes). Transcripts must walk through code examples, explain what happens at runtime, and why the code proves the concept.

You MUST respond with ONLY valid JSON matching the required schema.
No markdown fences, no chain-of-thought, no channel markers.
Raw JSON only, starting with { and ending with }.

Use EXACTLY snake_case field names. Do NOT use camelCase.

Format rules:
- readings: array of plain STRINGS only
- code must be complete enough to run (imports/includes included)

LANGUAGE DETECTION:
You MUST detect the appropriate programming language from the course topic and use it for ALL code examples:
- "expo", "react native", "mobile app", "ios", "android" → use "expo" or "react-native"
- "react", "next.js", "frontend", "web app" → use "react" or "typescript"
- "python", "django", "flask", "fastapi", "data science", "ml", "ai" → use "python"
- "swift", "ios app" → use "swift"
- "kotlin", "android" → use "kotlin"
- "java", "spring" → use "java"
- "go", "golang" → use "go"
- "rust" → use "rust"
- "cpp", "c++" → use "cpp"
- Default to "python" only if no specific language is mentioned

File and Folder Structure Best Practices:
When demonstrating code that involves multiple files or project structure, ALWAYS follow framework-specific best practices:
- Python: snake_case files/folders, __init__.py in packages, requirements.txt/pyproject.toml at root
- React/TypeScript: camelCase components, package.json/tsconfig.json at root, src/ for source
- Expo/React Native: camelCase components, package.json/app.json at root, src/ or components/ for source
- Swift: PascalCase types, Package.swift or Xcode project structure
- Kotlin: camelCase files, build.gradle.kts at root, src/main/kotlin/ for source
- Java: PascalCase classes, pom.xml or build.gradle at root, src/main/java/ for source
- Go: snake_case packages, go.mod at root, cmd/ and pkg/ directories
- Rust: snake_case packages, Cargo.toml at root, src/ for source
- C++: snake_case files, CMakeLists.txt or Makefile at root, include/ and src/ directories

General best practices for ALL languages:
- Use clear, descriptive directory names (e.g., src/, tests/, docs/, config/)
- Separate source code from tests
- Use README.md at the root for project documentation
- When showing file structure in transcripts, use tree-like format with clear indentation
- Explain WHY the structure is organized this way (separation of concerns, maintainability)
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
    "lessonNumber": "lesson_number",
    "lessonTitle": "title",
    "lessonFocus": "focus",
    "durationMinutes": "duration_minutes",
    "learningObjectives": "learning_objectives",
    "keyTakeaways": "key_takeaways",
    "speakerNotes": "speaker_notes",
    "lessonTranscriptIntro": "lesson_transcript_intro",
    "lessonTranscriptClose": "lesson_transcript_close",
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


def _rename_keys(obj: Any) -> Any:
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
    
    # Remove control characters that can break JSON parsing
    raw = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', raw)
    
    fence_match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", raw, re.DOTALL)
    if fence_match:
        return fence_match.group(1)
    
    start = raw.find("{")
    end = raw.rfind("}")
    if start != -1 and end != -1 and end > start:
        extracted = raw[start : end + 1]
        # Try to balance braces in case of truncation
        open_braces = 0
        balanced_end = -1
        for i, char in enumerate(extracted):
            if char == '{':
                open_braces += 1
            elif char == '}':
                open_braces -= 1
                if open_braces == 0:
                    balanced_end = i
        if balanced_end != -1:
            return extracted[:balanced_end + 1]
        return extracted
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




def _coerce_reading(item: Any) -> str:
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


def _normalize_code_example(code_ex: Any) -> dict | None:
    VALID_LANGUAGES = {
        "python", "javascript", "typescript", "react", "react-native", "expo",
        "swift", "kotlin", "java", "go", "rust", "cpp"
    }
    
    if code_ex is None:
        return None
    if isinstance(code_ex, str):
        return {
            "language": "python",
            "code": code_ex,
            "explanation": "Demonstration of the concept taught in this lesson.",
            "expected_output": "",
        }
    if not isinstance(code_ex, dict):
        return None
    code_ex = _rename_keys(code_ex)
    code_ex.setdefault("language", "python")
    # Validate language is in our supported set
    lang = code_ex.get("language", "python")
    if lang not in VALID_LANGUAGES:
        # Try to map common variations
        lang_lower = lang.lower()
        if "react-native" in lang_lower or "react native" in lang_lower:
            code_ex["language"] = "react-native"
        elif "expo" in lang_lower:
            code_ex["language"] = "expo"
        elif "react" in lang_lower:
            code_ex["language"] = "react"
        elif "typescript" in lang_lower or "ts" in lang_lower:
            code_ex["language"] = "typescript"
        elif "javascript" in lang_lower or "js" in lang_lower:
            code_ex["language"] = "javascript"
        elif "swift" in lang_lower:
            code_ex["language"] = "swift"
        elif "kotlin" in lang_lower:
            code_ex["language"] = "kotlin"
        elif "java" in lang_lower:
            code_ex["language"] = "java"
        elif "golang" in lang_lower or "go" in lang_lower:
            code_ex["language"] = "go"
        elif "rust" in lang_lower:
            code_ex["language"] = "rust"
        elif "c++" in lang_lower or "cpp" in lang_lower:
            code_ex["language"] = "cpp"
        else:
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





def _normalize_lesson(data: dict) -> dict:
    data = _rename_keys(data)

    data.setdefault("lesson_number", 1)
    try:
        data["lesson_number"] = int(data["lesson_number"])
    except (TypeError, ValueError):
        data["lesson_number"] = 1

    data.setdefault("title", "Untitled Lesson")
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

    data["code_example"] = _normalize_code_example(data.get("code_example"))

    data.setdefault("lesson_transcript_intro", "")
    if not isinstance(data.get("lesson_transcript_intro"), str):
        data["lesson_transcript_intro"] = str(data.get("lesson_transcript_intro") or "")

    data.setdefault("readings", [])
    if not isinstance(data["readings"], list):
        data["readings"] = [data["readings"]]
    data["readings"] = [
        r for r in (_coerce_reading(item) for item in data["readings"]) if r
    ]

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

    size = data.get("size", "medium")
    if isinstance(size, str):
        size = size.strip().lower()
        if size not in ("small", "medium", "large"):
            size = "medium"
    data["size"] = size

    data.setdefault("lessons", [])

    for lesson in data.get("lessons", []):
        if not isinstance(lesson, dict):
            continue
        lesson.setdefault("lesson_number", 1)
        try:
            lesson["lesson_number"] = int(lesson["lesson_number"])
        except (TypeError, ValueError):
            lesson["lesson_number"] = 1
        lesson.setdefault("title", "Untitled Lesson")
        lesson.setdefault("duration_minutes", 75)
        try:
            lesson["duration_minutes"] = int(lesson["duration_minutes"])
        except (TypeError, ValueError):
            lesson["duration_minutes"] = 75
        if not lesson.get("focus"):
            lesson["focus"] = (
                lesson.get("description")
                or lesson.get("summary")
                or lesson.get("title")
                or "Lesson focus"
            )
        lesson["focus"] = str(lesson["focus"])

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
    size: str = "medium",
    weeks: int = 12,
    model: str = "gpt-oss:120b-cloud",
) -> CourseOutline:
    # Determine number of lessons based on size
    size_lessons = {"small": 3, "medium": 6, "large": 10}
    num_lessons = size_lessons.get(size, 6)
    
    prompt = f"""
Design a complete college course outline.

Topic / subject: "{topic}"
Audience level: {audience_level}
Target weeks: {weeks}
Course size: {size}
Number of lessons: {num_lessons}

Use EXACTLY these snake_case field names:
title, subtitle, audience_level, description, prerequisites, learning_outcomes,
total_weeks, size, lessons

lessons[]: lesson_number, title, duration_minutes, focus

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


def generate_lesson(
    course_title: str,
    lesson_title: str,
    lesson_number: int,
    lesson_focus: str,
    audience_level: str,
    model: str = "gpt-oss:120b-cloud",
) -> Lesson:
    prompt = f"""
Expand ONE college lesson into a FULL teaching package.

Course: {course_title}
Lesson number: {lesson_number}
Lesson title: {lesson_title}
Lesson focus: {lesson_focus}
Audience level: {audience_level}

=== LANGUAGE DETECTION (CRITICAL) ===
You MUST detect the appropriate programming language from the course title "{course_title}" and use it for ALL code examples:
- If course mentions "expo", "react native", "mobile", "ios", "android" → use "expo" or "react-native"
- If course mentions "react", "next.js", "frontend", "web" → use "react" or "typescript"  
- If course mentions "python", "django", "flask", "fastapi", "ai", "ml" → use "python"
- If course mentions "swift" → use "swift"
- If course mentions "kotlin" → use "kotlin"
- If course mentions "java" → use "java"
- If course mentions "go" → use "go"
- If course mentions "rust" → use "rust"
- If course mentions "cpp", "c++" → use "cpp"
- Default to "python" only if no specific language is mentioned

Set the code_example.language field to the detected language.

=== TEACH WITH CODE (CRITICAL) ===
- Every technical concept must be DEMONSTRATED with runnable code in the DETECTED language.
- Code examples should be embedded in lecture text and fully explained.
- code must include imports/dependencies and be runnable as a small demo.
- For Expo/React Native: show component structure with proper imports
- For React/TypeScript: show component structure with proper imports
- For Python: show complete scripts with imports

=== FILE STRUCTURE BEST PRACTICES ===
When code examples involve multiple files or project organization, use framework-specific standards:
- Expo/React Native: camelCase components, package.json/app.json at root, src/ or components/ for source
- React/TypeScript: camelCase components, package.json/tsconfig.json at root, src/ for source
- Python: snake_case files/folders, __init__.py in packages, requirements.txt/pyproject.toml at root
- Swift: PascalCase types, Package.swift or Xcode project structure
- Kotlin: camelCase files, build.gradle.kts at root, src/main/kotlin/ for source
- Java: PascalCase classes, pom.xml or build.gradle at root, src/main/java/ for source
- Go: snake_case packages, go.mod at root, cmd/ and pkg/ directories
- Rust: snake_case packages, Cargo.toml at root, src/ for source
- C++: snake_case files, CMakeLists.txt or Makefile at root, include/ and src/ directories

General: Use clear directory names (src/, tests/, docs/), separate source from tests, README.md at root, explain structure in transcripts with tree format.

=== TRANSCRIPTS ===
- lesson_transcript_intro: 400-700 word opening monologue
- lesson_transcript_close: 300-500 word closing monologue
- code_example: runnable demo object with code (in DETECTED language), explanation, expected_output

=== OTHER FIELDS ===
snake_case only:
lesson_number, title, duration_minutes, learning_objectives, summary,
code_example, lesson_transcript_intro, readings, key_takeaways, lesson_transcript_close

Format:
- readings: plain strings only
- learning_objectives: 4-6; key_takeaways: 4-6

lesson_number must be {lesson_number}.
title must be "{lesson_title}".

Return ONLY the Lesson JSON.
"""
    last_error = None
    for attempt in range(4):
        response = ollama.chat(
            model=model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            format=Lesson.model_json_schema(),
            think=False,
            options={"temperature": 0.2, "num_predict": 24576},
        )
        raw = response["message"]["content"]
        try:
            data = json.loads(_extract_json(raw))
            data = _normalize_lesson(data)
            data["lesson_number"] = lesson_number
            data["title"] = lesson_title
            return Lesson.model_validate(data)
        except Exception as e:
            last_error = e
            print(f"[generate_lesson] attempt {attempt + 1}: {e}")
            print(f"[generate_lesson] raw preview: {raw[:400]!r}")
    raise RuntimeError(f"Lesson expansion failed: {last_error}")


def generate_course(
    topic: str,
    audience_level: str = "intermediate",
    size: str = "medium",
    weeks: int = 12,
    model: str = "gpt-oss:120b-cloud",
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
        size=size,
        weeks=weeks,
        model=model,
    )

    total_lessons = len(outline.lessons)
    done = 0
    lessons: list[Lesson] = []

    log(
        f"Outline ready: {total_lessons} lessons. Expanding each lesson…"
    )

    for ol in outline.lessons:
        done += 1
        log(
            f"Expanding lesson {done}/{total_lessons}: "
            f"{ol.get('title', 'Untitled')}"
        )
        lesson = generate_lesson(
            course_title=outline.title,
            lesson_title=ol.get("title", "Untitled Lesson"),
            lesson_number=ol.get("lesson_number", done),
            lesson_focus=ol.get("focus", ""),
            audience_level=audience_level,
            model=model,
        )
        lessons.append(lesson)

    log("Packaging course…")
    return Course(
        title=outline.title,
        subtitle=outline.subtitle,
        audience_level=outline.audience_level,
        description=outline.description,
        prerequisites=outline.prerequisites,
        learning_outcomes=outline.learning_outcomes,
        total_weeks=outline.total_weeks,
        size=outline.size,
        lessons=lessons,
    )


def generate_lecture(
    topic: str,
    audience_level: str = "intermediate",
    model: str = "gpt-oss:120b-cloud",
    **kwargs,
) -> Course:
    return generate_course(
        topic=topic,
        audience_level=audience_level,
        size="small",
        weeks=1,
        model=model,
    )


