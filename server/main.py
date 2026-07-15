"""
Flask API tying together generator, chart_renderer, and pptx_export.
Uses Ollama Cloud (gpt-oss:120b-cloud) via an authenticated client.
Run with: uv run main.py
"""
import os
import uuid
import json
from flask import Flask, request, jsonify, send_from_directory, send_file
from flask_cors import CORS

from generator import generate_lecture
from chart_renderer import render_chart
from pptx_export import export_to_pptx
from schema import Lecture

app = Flask(__name__)
CORS(app)

LECTURES_DIR = "generated_lectures"
os.makedirs(LECTURES_DIR, exist_ok=True)


@app.route("/lecture/generate", methods=["POST"])
def generate():
    data = request.get_json()
    topic = data.get("topic")
    audience_level = data.get("audience_level", "intermediate")
    num_slides = data.get("num_slides", 8)
    model = data.get("model", "gpt-oss:120b-cloud")

    if not topic:
        return jsonify({"error": "topic is required"}), 400

    try:
        lecture = generate_lecture(topic, audience_level, num_slides, model)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

    lecture_dict = lecture.model_dump()
    lecture_id = str(uuid.uuid4())

    for i, slide in enumerate(lecture_dict["slides"]):
        if slide.get("chart_data"):
            filename = f"{lecture_id}_slide{i}.png"
            render_chart(lecture.slides[i].chart_data, filename)
            slide["chart_image_url"] = f"/charts/{filename}"

    lecture_dict["id"] = lecture_id

    with open(os.path.join(LECTURES_DIR, f"{lecture_id}.json"), "w") as f:
        json.dump(lecture_dict, f)

    return jsonify(lecture_dict)


@app.route("/lecture/<lecture_id>", methods=["GET"])
def get_lecture(lecture_id):
    path = os.path.join(LECTURES_DIR, f"{lecture_id}.json")
    if not os.path.exists(path):
        return jsonify({"error": "not found"}), 404
    return send_file(path, mimetype="application/json")


@app.route("/lecture/export", methods=["POST"])
def export():
    data = request.get_json()
    lecture_id = data.get("lecture_id")
    path = os.path.join(LECTURES_DIR, f"{lecture_id}.json")
    if not os.path.exists(path):
        return jsonify({"error": "not found"}), 404

    with open(path) as f:
        lecture_dict = json.load(f)
    lecture_dict.pop("id", None)
    for slide in lecture_dict["slides"]:
        slide.pop("chart_image_url", None)

    lecture = Lecture.model_validate(lecture_dict)
    output_path = os.path.join(LECTURES_DIR, f"{lecture_id}.pptx")
    export_to_pptx(lecture, output_path)

    return send_file(output_path, as_attachment=True, download_name="lecture.pptx")


@app.route("/charts/<filename>")
def get_chart(filename):
    return send_from_directory("generated_charts", filename)


@app.route("/health")
def health():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    app.run(debug=True, port=5001)