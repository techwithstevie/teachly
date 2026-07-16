"""
Export a full Course to a multi-section PowerPoint.
Slide notes contain full teaching transcripts.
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
    slide.shapes.title.text = title
    body = slide.placeholders[1].text_frame
    if not lines:
        body.text = ""
        return
    body.text = str(lines[0])
    for line in lines[1:]:
        p = body.add_paragraph()
        p.text = str(line)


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
                        Inches(0.5), Inches(5.6), Inches(9), Inches(1.5)
                    )
                    ctf = code_box.text_frame
                    ctf.word_wrap = True
                    ctf.text = slide_data.code_example.code
                    for para in ctf.paragraphs:
                        para.font.name = "Consolas"
                        para.font.size = Pt(11)

                note = slide_data.speaker_notes or ""
                if si == 0 and getattr(cls, "class_transcript_intro", ""):
                    note = cls.class_transcript_intro + "\n\n---\n\n" + note
                if si == len(cls.slides) - 1 and getattr(
                    cls, "class_transcript_close", ""
                ):
                    note = note + "\n\n---\n\n" + cls.class_transcript_close
                s.notes_slide.notes_text_frame.text = note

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

            if cls.homework:
                hw_lines = [
                    f"{h.title} ({h.estimated_minutes} min): {h.description}"
                    for h in cls.homework
                ]
                _add_bullets_slide(
                    prs, f"Homework — Class {cls.class_number}", hw_lines
                )

            _add_bullets_slide(prs, "Key Takeaways", cls.key_takeaways)

    _add_bullets_slide(prs, "Capstone Project", [course.capstone_project])
    prs.save(output_path)
    return output_path