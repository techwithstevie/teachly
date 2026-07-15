"""
Exports a Lecture object into a downloadable, editable .pptx file
using native PowerPoint charts (not images) where possible.
"""
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE
from pptx.enum.text import PP_ALIGN
from schema import Lecture

CHART_TYPE_MAP = {
    "line": XL_CHART_TYPE.LINE_MARKERS,
    "bar": XL_CHART_TYPE.COLUMN_CLUSTERED,
    "scatter": XL_CHART_TYPE.XY_SCATTER,
}


def export_to_pptx(lecture: Lecture, output_path: str = "lecture.pptx"):
    prs = Presentation()
    title_slide_layout = prs.slide_layouts[0]
    content_layout = prs.slide_layouts[1]
    blank_layout = prs.slide_layouts[6]

    # Title slide
    slide = prs.slides.add_slide(title_slide_layout)
    slide.shapes.title.text = lecture.title
    slide.placeholders[1].text = f"Audience: {lecture.audience_level.capitalize()}"

    # Learning objectives slide
    obj_slide = prs.slides.add_slide(content_layout)
    obj_slide.shapes.title.text = "Learning Objectives"
    body = obj_slide.placeholders[1].text_frame
    body.text = lecture.learning_objectives[0] if lecture.learning_objectives else ""
    for obj in lecture.learning_objectives[1:]:
        p = body.add_paragraph()
        p.text = obj

    for slide_data in lecture.slides:
        s = prs.slides.add_slide(blank_layout)

        # Title
        title_box = s.shapes.add_textbox(Inches(0.5), Inches(0.3), Inches(9), Inches(0.8))
        tf = title_box.text_frame
        tf.text = slide_data.title
        tf.paragraphs[0].font.size = Pt(28)
        tf.paragraphs[0].font.bold = True

        top = Inches(1.2)

        # Bullets
        if slide_data.bullets:
            bullet_box = s.shapes.add_textbox(Inches(0.5), top, Inches(4.3), Inches(4.5))
            btf = bullet_box.text_frame
            btf.word_wrap = True
            btf.text = "• " + slide_data.bullets[0]
            for b in slide_data.bullets[1:]:
                p = btf.add_paragraph()
                p.text = "• " + b
                p.font.size = Pt(16)
            btf.paragraphs[0].font.size = Pt(16)

        # Native chart
        if slide_data.chart_data and slide_data.chart_data.chart_type in CHART_TYPE_MAP:
            cd = slide_data.chart_data
            chart_data = CategoryChartData()
            chart_data.categories = [str(x) for x in cd.x_values]
            chart_data.add_series(cd.series_name or "Series 1", cd.y_values)
            s.shapes.add_chart(
                CHART_TYPE_MAP[cd.chart_type],
                Inches(5.0), top, Inches(4.5), Inches(4.0),
                chart_data,
            )

        # Code example as monospace textbox
        if slide_data.code_example:
            code_box = s.shapes.add_textbox(Inches(0.5), Inches(5.8), Inches(9), Inches(1.3))
            ctf = code_box.text_frame
            ctf.word_wrap = True
            ctf.text = slide_data.code_example.code
            for para in ctf.paragraphs:
                para.font.name = "Consolas"
                para.font.size = Pt(12)

        # Speaker notes
        notes = s.notes_slide
        notes.notes_text_frame.text = slide_data.speaker_notes

    prs.save(output_path)
    return output_path
