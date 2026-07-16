"""
Export a full Course to PowerPoint.
Includes code demos, homework solutions, and capstone exemplar.
"""
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE
from schema import Course

CHART_TYPE_MAP = {
    "line": XL_CHART_TYPE.LINE_MARKERS,
    "bar": XL_CHART_TYPE.COLUMN_CLUSTERED,
    "scatter": XL_CHART_TYPE.XY_SCATTER,
}


def _add_title_slide(prs, title, subtitle=""):
    layout = prs.slide_layouts[0]
    slide = prs.slides.add_slide(layout)
    slide.shapes.title.text = title
    if len(slide.placeholders) > 1:
        slide.placeholders[1].text = subtitle


def _add_bullets_slide(prs, title, lines):
    layout = prs.slide_layouts[1]
    slide = prs.slides.add_slide(layout)
    slide.shapes.title.text = title[:100]
    body = slide.placeholders[1].text_frame
    lines = [str(x) for x in (lines or [])][:30]
    if not lines:
        body.text = ""
        return
    body.text = lines[0][:900]
    for line in lines[1:]:
        p = body.add_paragraph()
        p.text = line[:900]


def _add_code_notes_slide(prs, title, code, notes=""):
    blank = prs.slide_layouts[6]
    s = prs.slides.add_slide(blank)
    title_box = s.shapes.add_textbox(Inches(0.5), Inches(0.3), Inches(9), Inches(0.6))
    tf = title_box.text_frame
    tf.text = title[:120]
    tf.paragraphs[0].font.size = Pt(22)
    tf.paragraphs[0].font.bold = True

    code_box = s.shapes.add_textbox(Inches(0.5), Inches(1.0), Inches(9), Inches(5.5))
    ctf = code_box.text_frame
    ctf.word_wrap = True
    ctf.text = (code or "")[:4500]
    for para in ctf.paragraphs:
        para.font.name = "Consolas"
        para.font.size = Pt(11)
    if notes:
        s.notes_slide.notes_text_frame.text = notes[:20000]


def export_course_to_pptx(course: Course, output_path: str = "course.pptx"):
    prs = Presentation()

    _add_title_slide(
        prs,
        course.title,
        f"{course.subtitle}\nLevel: {course.audience_level} · {course.total_weeks} weeks",
    )
    _add_bullets_slide(prs, "Course Description", [course.description])
    _add_bullets_slide(prs, "Prerequisites", course.prerequisites or ["None"])
    _add_bullets_slide(prs, "Learning Outcomes", course.learning_outcomes)

    for module in course.modules:
        _add_title_slide(
            prs,
            f"Module {module.module_number}: {module.title}",
            module.description,
        )
        for cls in module.classes:
            _add_title_slide(
                prs,
                f"Class {cls.class_number}: {cls.title}",
                f"{cls.duration_minutes} min · {module.title}",
            )
            _add_bullets_slide(prs, "Learning Objectives", cls.learning_objectives)
            _add_bullets_slide(prs, "Class Summary", [cls.summary])
            if cls.readings:
                _add_bullets_slide(prs, "Readings / Prep", cls.readings)

            for si, slide_data in enumerate(cls.slides):
                blank = prs.slide_layouts[6]
                s = prs.slides.add_slide(blank)
                title_box = s.shapes.add_textbox(
                    Inches(0.5), Inches(0.3), Inches(9), Inches(0.7)
                )
                tf = title_box.text_frame
                tf.text = slide_data.title
                tf.paragraphs[0].font.size = Pt(26)
                tf.paragraphs[0].font.bold = True

                bullet_box = s.shapes.add_textbox(
                    Inches(0.5), Inches(1.1), Inches(4.5), Inches(4.5)
                )
                btf = bullet_box.text_frame
                btf.word_wrap = True
                bullets = slide_data.bullets or []
                if bullets:
                    btf.text = "• " + bullets[0]
                    for b in bullets[1:]:
                        p = btf.add_paragraph()
                        p.text = "• " + b
                        p.font.size = Pt(14)
                    btf.paragraphs[0].font.size = Pt(14)

                if (
                    slide_data.chart_data
                    and slide_data.chart_data.chart_type in CHART_TYPE_MAP
                ):
                    cd = slide_data.chart_data
                    chart_data = CategoryChartData()
                    chart_data.categories = [str(x) for x in (cd.x_values or [])]
                    chart_data.add_series(
                        cd.series_name or "Series", cd.y_values or []
                    )
                    s.shapes.add_chart(
                        CHART_TYPE_MAP[cd.chart_type],
                        Inches(5.0),
                        Inches(1.1),
                        Inches(4.5),
                        Inches(3.8),
                        chart_data,
                    )

                if slide_data.code_example:
                    code_box = s.shapes.add_textbox(
                        Inches(0.5), Inches(5.4), Inches(9), Inches(1.6)
                    )
                    ctf = code_box.text_frame
                    ctf.word_wrap = True
                    ctf.text = slide_data.code_example.code[:2000]
                    for para in ctf.paragraphs:
                        para.font.name = "Consolas"
                        para.font.size = Pt(10)

                note = slide_data.speaker_notes or ""
                if si == 0 and getattr(cls, "class_transcript_intro", ""):
                    note = cls.class_transcript_intro + "\n\n---\n\n" + note
                if si == len(cls.slides) - 1 and getattr(
                    cls, "class_transcript_close", ""
                ):
                    note = note + "\n\n---\n\n" + cls.class_transcript_close
                if slide_data.code_example:
                    note += (
                        "\n\n[CODE DEMO]\n"
                        + (slide_data.code_example.explanation or "")
                        + "\n\n"
                        + (slide_data.code_example.code or "")
                    )
                    if slide_data.code_example.expected_output:
                        note += (
                            "\n\n[EXPECTED OUTPUT]\n"
                            + slide_data.code_example.expected_output
                        )
                s.notes_slide.notes_text_frame.text = note[:20000]

            if cls.quiz:
                quiz_lines = []
                for i, q in enumerate(cls.quiz, 1):
                    quiz_lines.append(f"{i}. {q.question}")
                    for j, opt in enumerate(q.options):
                        mark = "*" if j == q.correct_index else " "
                        quiz_lines.append(f"   [{mark}] {opt}")
                    if q.explanation:
                        quiz_lines.append(f"   Why: {q.explanation}")
                _add_bullets_slide(
                    prs, f"Quiz — Class {cls.class_number}", quiz_lines
                )

            for hi, h in enumerate(cls.homework or [], 1):
                _add_bullets_slide(
                    prs,
                    f"HW{hi}: {h.title}",
                    [
                        h.description,
                        f"Time: {h.estimated_minutes} min",
                        "Build process:",
                        h.build_process[:1500],
                    ],
                )
                _add_code_notes_slide(
                    prs,
                    f"HW{hi} Instructor Solution",
                    h.solution_code,
                    notes=h.solution_walkthrough
                    + "\n\n"
                    + (h.sample_output or ""),
                )

            _add_bullets_slide(prs, "Key Takeaways", cls.key_takeaways)

    # Capstone
    cap = course.capstone_project
    _add_title_slide(prs, f"Capstone: {cap.title}", "Instructor exemplar included")
    _add_bullets_slide(prs, "Capstone Overview", [cap.overview])
    _add_bullets_slide(prs, "Capstone Objectives", cap.objectives)
    _add_bullets_slide(prs, "Capstone Requirements", cap.requirements)
    if cap.rubrics:
        _add_bullets_slide(prs, "Capstone Rubric", cap.rubrics)
    _add_bullets_slide(prs, "Capstone Build Process", [cap.build_process])
    _add_bullets_slide(prs, "Solution Architecture", [cap.solution_architecture])
    _add_code_notes_slide(
        prs,
        "Capstone Instructor Exemplar",
        cap.solution_code,
        notes=cap.solution_walkthrough + "\n\n" + (cap.sample_output or ""),
    )

    prs.save(output_path)
    return output_path