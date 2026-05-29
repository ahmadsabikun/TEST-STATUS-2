from flask import Flask, request, render_template, send_file, jsonify
import os
from werkzeug.utils import secure_filename
from processor.base_status import process_file

app = Flask(__name__)

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "uploads")
OUTPUT_FOLDER = os.path.join(os.path.dirname(__file__), "outputs")

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/upload", methods=["POST"])
def upload():
    if "file" not in request.files:
        return jsonify({"success": False, "error": "Tidak ada file"}), 400

    file = request.files["file"]
    filename = secure_filename(file.filename)
    path = os.path.join(UPLOAD_FOLDER, filename)
    file.save(path)

    # ✅ FIX 1: return filename supaya JS bisa kirim ke /process
    return jsonify({"success": True, "filename": filename})

@app.route("/process", methods=["POST"])
def process():
    # ✅ FIX 2: baca filename dari request body
    data = request.get_json()
    if not data or "filename" not in data:
        return jsonify({"success": False, "error": "Filename tidak ditemukan"}), 400

    filename = secure_filename(data["filename"])
    input_path = os.path.join(UPLOAD_FOLDER, filename)

    if not os.path.exists(input_path):
        return jsonify({"success": False, "error": "File tidak ditemukan"}), 404

    # ✅ FIX 3: kirim input_path ke fungsi
    process_file(input_path)

    return jsonify({"success": True})

@app.route("/download")
def download():
    # ✅ FIX 4: nama file disamakan dengan OUTPUT_FILE di base_status.py
    output_path = os.path.join(OUTPUT_FOLDER, "BASE_STATUS_HASIL.xlsx")

    if not os.path.exists(output_path):
        return jsonify({"success": False, "error": "File belum diproses"}), 404

    return send_file(output_path, as_attachment=True)

if __name__ == "__main__":
    app.run(debug=True)