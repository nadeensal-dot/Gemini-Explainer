import json
from flask import Flask, jsonify, request
from pathlib import Path
from uuid import uuid4, UUID
from datetime import datetime, timezone

app = Flask(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent

UPLOADS_DIR = BASE_DIR / "uploads"
OUTPUTS_DIR = BASE_DIR / "outputs"

UPLOADS_DIR.mkdir(exist_ok=True)
OUTPUTS_DIR.mkdir(exist_ok=True)


@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "message": "Gemini Explainer API is running"
    })


@app.route("/upload", methods=["POST"])
def upload():
    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400

    file = request.files["file"]
    filename = file.filename

    if not filename:
        return jsonify({"error": "No file selected"}), 400

    if any(char in filename for char in '/\\:*?"<>|'):
        return jsonify({"error": "Invalid filename"}), 400

    if not filename.lower().endswith(".pptx"):
        return jsonify({"error": "Only PPTX files are allowed"}), 400

    uid = str(uuid4())

    timestamp = datetime.now(timezone.utc).strftime(
        "%Y%m%dT%H%M%SZ"
    )

    new_filename = f"{uid}_{timestamp}_{filename}"

    file_path = UPLOADS_DIR / new_filename
    temp_path = file_path.with_suffix(".part")

    file.save(temp_path)
    temp_path.replace(file_path)

    return jsonify({"uid": uid}), 201


@app.route("/status", methods=["GET"])
def status():
    uid = request.args.get("uid")

    if not uid:
        return jsonify({"error": "UID is required"}), 400

    try:
        uid = str(UUID(uid))
    except ValueError:
        return jsonify({"error": "Invalid UID"}), 400

    files = list(UPLOADS_DIR.glob(f"{uid}_*.pptx"))

    if not files:
        return jsonify({"status": "not found"}), 404

    upload_path = files[0]

    _, timestamp, filename = upload_path.name.split("_", 2)

    upload_time = datetime.strptime(
        timestamp, "%Y%m%dT%H%M%SZ"
    ).replace(tzinfo=timezone.utc)

    output_path = OUTPUTS_DIR / f"{upload_path.stem}.json"

    result = {
        "status": "pending",
        "filename": filename,
        "timestamp": upload_time.isoformat(),
        "explanation": None
    }

    if output_path.exists():
        with open(output_path, "r", encoding="utf-8") as file:
            result["explanation"] = json.load(file)

        result["status"] = "done"

    return jsonify(result)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
