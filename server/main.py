"""
Flask API for full college-style course generation.
Run: uv run main.py  → http://127.0.0.1:5001
"""
import os
import uuid
import json
import queue
import threading
from flask import (
    Flask,
    request,
    jsonify,
    send_from_directory,
    send_file,
    Response,
    stream_with_context,
)
from flask_cors import CORS

from generator import generate_course
from chart_renderer import render_chart
from pptx_export import export_course_to_pptx
from schema import Course

app = Flask(__name__)
CORS(app)

COURSES_DIR = "generated_courses"
CHARTS_DIR = "generated_charts"
os.makedirs(COURSES_DIR, exist_ok=True)
os.makedirs(CHARTS_DIR, exist_ok=True)


def _render_course_charts(course: Course, course_id: str) -> dict:
    data = course.model_dump()
    data["id"] = course_id
    for mi, module in enumerate(data["modules"]):
        for ci, cls in enumerate(module["classes"]):
            for si, slide in enumerate(cls["slides"]):
                if slide.get("chart_data"):
                    filename = f"{course_id}_m{mi}_c{ci}_s{si}.png"
                    chart = course.modules[mi].classes[ci].slides[si].chart_data
                    render_chart(chart, filename)
                    slide["chart_image_url"] = f"/charts/{filename}"
    return data


def _parse_generate_body(body: dict):
    topic = body.get("topic")
    audience_level = body.get("audience_level", "intermediate")
    num_modules = max(1, min(int(body.get("num_modules", 4)), 8))
    classes_per_module = max(1, min(int(body.get("classes_per_module", 3)), 5))
    weeks = int(body.get("weeks", 12))
    model = body.get("model", "gpt-oss:120b-cloud")
    target_slides = max(8, min(int(body.get("target_slides_per_class", 12)), 18))
    return topic, audience_level, num_modules, classes_per_module, weeks, model, target_slides


@app.route("/course/generate", methods=["POST"])
def generate():
    body = request.get_json() or {}
    topic, audience_level, num_modules, classes_per_module, weeks, model, target_slides = (
        _parse_generate_body(body)
    )
    if not topic:
        return jsonify({"error": "topic is required"}), 400

    try:
        course = generate_course(
            topic=topic,
            audience_level=audience_level,
            num_modules=num_modules,
            classes_per_module=classes_per_module,
            weeks=weeks,
            model=model,
            target_slides_per_class=target_slides,
        )
    except Exception as e:
        return jsonify({"error": str(e)}), 500

    course_id = str(uuid.uuid4())
    course_dict = _render_course_charts(course, course_id)

    path = os.path.join(COURSES_DIR, f"{course_id}.json")
    with open(path, "w") as f:
        json.dump(course_dict, f)

    return jsonify(course_dict)


@app.route("/course/generate/stream", methods=["POST"])
def generate_stream():
    body = request.get_json() or {}
    topic, audience_level, num_modules, classes_per_module, weeks, model, target_slides = (
        _parse_generate_body(body)
    )
    if not topic:
        return jsonify({"error": "topic is required"}), 400

    def event_stream():
        msg_q: queue.Queue = queue.Queue()

        def progress(msg: str):
            msg_q.put(("progress", msg))

        def worker():
            try:
                course = generate_course(
                    topic=topic,
                    audience_level=audience_level,
                    num_modules=num_modules,
                    classes_per_module=classes_per_module,
                    weeks=weeks,
                    model=model,
                    target_slides_per_class=target_slides,
                    progress_callback=progress,
                )
                course_id = str(uuid.uuid4())
                course_dict = _render_course_charts(course, course_id)
                path = os.path.join(COURSES_DIR, f"{course_id}.json")
                with open(path, "w") as f:
                    json.dump(course_dict, f)
                msg_q.put(("complete", course_dict))
            except Exception as e:
                msg_q.put(("error", str(e)))
            finally:
                msg_q.put(("done", None))

        threading.Thread(target=worker, daemon=True).start()

        yield f"data: {json.dumps({'type': 'progress', 'message': 'Starting course generation...'})}\n\n"

        while True:
            try:
                kind, payload = msg_q.get(timeout=600)
            except queue.Empty:
                yield f"data: {json.dumps({'type': 'error', 'message': 'Timed out waiting for generation'})}\n\n"
                break

            if kind == "done":
                break
            if kind == "progress":
                yield f"data: {json.dumps({'type': 'progress', 'message': payload})}\n\n"
            elif kind == "complete":
                yield f"data: {json.dumps({'type': 'complete', 'course': payload})}\n\n"
            elif kind == "error":
                yield f"data: {json.dumps({'type': 'error', 'message': payload})}\n\n"

    return Response(
        stream_with_context(event_stream()),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )


@app.route("/course/<course_id>", methods=["GET"])
def get_course(course_id):
    path = os.path.join(COURSES_DIR, f"{course_id}.json")
    if not os.path.exists(path):
        return jsonify({"error": "not found"}), 404
    return send_file(path, mimetype="application/json")


@app.route("/course/export", methods=["POST"])
def export():
    body = request.get_json() or {}
    course_id = body.get("course_id")
    path = os.path.join(COURSES_DIR, f"{course_id}.json")
    if not os.path.exists(path):
        return jsonify({"error": "not found"}), 404

    with open(path) as f:
        course_dict = json.load(f)

    for module in course_dict.get("modules", []):
        for cls in module.get("classes", []):
            for slide in cls.get("slides", []):
                slide.pop("chart_image_url", None)
    course_dict.pop("id", None)

    course = Course.model_validate(course_dict)
    out = os.path.join(COURSES_DIR, f"{course_id}.pptx")
    export_course_to_pptx(course, out)
    return send_file(out, as_attachment=True, download_name="course.pptx")


@app.route("/charts/<filename>")
def get_chart(filename):
    return send_from_directory(CHARTS_DIR, filename)


@app.route("/health")
def health():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    app.run(debug=True, port=5001)