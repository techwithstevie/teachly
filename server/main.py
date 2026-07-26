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
    Response,
    stream_with_context,
)
from flask_cors import CORS

from generator import generate_course
from schema import Course
from database import save_course, get_course, list_courses, delete_course

app = Flask(__name__)
CORS(app)

COURSES_DIR = "generated_courses"
os.makedirs(COURSES_DIR, exist_ok=True)


def _render_course_data(course: Course, course_id: str) -> dict:
    data = course.model_dump()
    data["id"] = course_id
    return data


def _parse_generate_body(body: dict):
    topic = body.get("topic")
    audience_level = body.get("audience_level", "intermediate")
    size = body.get("size", "medium")
    if size not in ("small", "medium", "large"):
        size = "medium"
    weeks = int(body.get("weeks", 12))
    model = body.get("model", "gpt-oss:120b-cloud")
    return topic, audience_level, size, weeks, model


@app.route("/course/generate", methods=["POST"])
def generate():
    body = request.get_json() or {}
    topic, audience_level, size, weeks, model = _parse_generate_body(body)
    if not topic:
        return jsonify({"error": "topic is required"}), 400

    try:
        course = generate_course(
            topic=topic,
            audience_level=audience_level,
            size=size,
            weeks=weeks,
            model=model,
        )
    except Exception as e:
        return jsonify({"error": str(e)}), 500

    course_id = str(uuid.uuid4())
    course_dict = _render_course_data(course, course_id)

    save_course(course_id, course_dict)

    return jsonify(course_dict)


@app.route("/course/generate/stream", methods=["POST"])
def generate_stream():
    body = request.get_json() or {}
    topic, audience_level, size, weeks, model = _parse_generate_body(body)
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
                    size=size,
                    weeks=weeks,
                    model=model,
                    progress_callback=progress,
                )
                course_id = str(uuid.uuid4())
                course_dict = _render_course_data(course, course_id)
                save_course(course_id, course_dict)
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
def get_course_endpoint(course_id):
    course_data = get_course(course_id)
    if not course_data:
        return jsonify({"error": "not found"}), 404
    return jsonify(course_data)


@app.route("/courses", methods=["GET"])
def list_courses_endpoint():
    courses = list_courses()
    return jsonify(courses)

@app.route("/course/<course_id>", methods=["DELETE"])
def delete_course_endpoint(course_id):
    """Delete a stored course."""
    if delete_course(course_id):
        return jsonify({"status": "deleted"}), 200
    else:
        return jsonify({"error": "not found"}), 404


@app.route("/health")
def health():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    app.run(debug=True, port=5001)