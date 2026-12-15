import json
import io
import os
from flask import Flask, jsonify, redirect, render_template, request, send_file
from werkzeug.middleware.proxy_fix import ProxyFix
from extractor import extract_batch
from validator import validate_and_clean_quiz
from exporter import export_to_docx, export_to_pdf, export_to_csv, embed_local_images_base64
from storage import init_db, save_published_quiz, get_published_quiz, list_published_quizzes, delete_published_quiz
from llm_client import (
    check_essay_semantic,
    generate_demo_quiz,
    generate_with_gemini,
    generate_with_openai_compatible,
)

app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024  # Max 50 MB upload


@app.errorhandler(413)
def handle_file_too_large(_e):
    return jsonify({"error": "Ukuran file atau folder terlalu besar (maksimal 50 MB)."}), 413


@app.errorhandler(500)
def handle_internal_error(_e):
    if request.path.startswith("/api/"):
        return jsonify({"error": "Terjadi kesalahan di server saat memproses materi. Silakan coba lagi."}), 500
    return "Terjadi kesalahan pada server.", 500

EXTRACTED_IMAGES_DIR = os.path.join(app.root_path, "static", "extracted_images")
os.makedirs(EXTRACTED_IMAGES_DIR, exist_ok=True)
init_db()


def _load_env_key():
    """Read GEMINI_API_KEY from environment or optional .env file."""
    if os.environ.get("GEMINI_API_KEY"):
        return os.environ["GEMINI_API_KEY"].strip()
    env_path = os.path.join(app.root_path, ".env")
    if os.path.exists(env_path):
        try:
            with open(env_path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line.startswith("GEMINI_API_KEY="):
                        return line.split("=", 1)[1].strip().strip('"').strip("'")
        except Exception:
            pass
    return ""


@app.route("/")
def home():
    quizzes = list_published_quizzes()
    return render_template("archive.html", quizzes=quizzes)


@app.route("/buat-kuis")
def create_quiz_page():
    return render_template("index.html")


@app.route("/kuis-publik")
def public_archive():
    return redirect("/")


@app.route("/api/generate", methods=["POST"])
def api_generate():
    uploaded_files = request.files.getlist("files")
    if not uploaded_files and "file" in request.files:
        uploaded_files = [request.files["file"]]

    uploaded_files = [f for f in uploaded_files if f and f.filename]
    if not uploaded_files:
        return jsonify({"error": "Silakan pilih file atau folder materi terlebih dahulu."}), 400

    provider = request.form.get("provider", "gemini").strip().lower()
    api_key = request.form.get("api_key", "").strip() or _load_env_key()
    model = request.form.get("model", "gemini-3.5-flash-lite").strip()
    base_url = request.form.get("base_url", "https://api.openai.com/v1").strip()

    try:
        num_questions = max(1, min(20, int(request.form.get("num_questions", 5))))
    except ValueError:
        num_questions = 5

    difficulty = request.form.get("difficulty", "campuran").strip().lower()
    question_type = request.form.get("question_type", "pilihan_ganda").strip().lower()
    grade_level = request.form.get("grade_level", "Mahasiswa").strip() or "Mahasiswa"
    subject = request.form.get("subject", "Umum").strip() or "Umum"
    custom_title = request.form.get("quiz_title", "").strip()
    custom_desc = request.form.get("quiz_description", "").strip()
    image_mode = request.form.get("image_mode", "auto").strip().lower()
    image_focus = request.form.get("image_focus", "campuran").strip().lower()
    image_placement = request.form.get("image_placement", "on_question").strip().lower()

    try:
        image_count = max(0, min(num_questions, int(request.form.get("image_count", 2))))
    except ValueError:
        image_count = 2

    try:
        items = [(f.filename, f.read()) for f in uploaded_files]
        extracted = extract_batch(
            items=items,
            static_root=EXTRACTED_IMAGES_DIR,
            host_url=request.host_url,
        )
    except ValueError as ve:
        return jsonify({"error": str(ve)}), 400
    except Exception as exc:
        return jsonify({"error": f"Gagal membaca dokumen: {exc}"}), 500

    has_text = any(p["text"].strip() for p in extracted["pages"])
    if not has_text and not extracted["images"]:
        return jsonify({"error": "Dokumen kosong atau tidak memiliki teks/gambar yang dapat dibaca."}), 400

    try:
        if provider == "demo" or not api_key:
            raw_quiz = generate_demo_quiz(
                extracted=extracted,
                num_questions=num_questions,
                question_type=question_type,
                image_mode=image_mode,
                image_count=image_count,
                image_focus=image_focus,
                image_placement=image_placement,
            )
            used_mode = "demo"
        elif provider == "gemini":
            raw_quiz = generate_with_gemini(
                api_key=api_key,
                model=model or "gemini-3.5-flash-lite",
                extracted=extracted,
                num_questions=num_questions,
                difficulty=difficulty,
                question_type=question_type,
                image_mode=image_mode,
                image_count=image_count,
                image_focus=image_focus,
                image_placement=image_placement,
                grade_level=grade_level,
                subject=subject,
            )
            used_mode = "gemini"
        elif provider == "openai":
            raw_quiz = generate_with_openai_compatible(
                api_key=api_key,
                base_url=base_url,
                model=model or "gpt-4o-mini",
                extracted=extracted,
                num_questions=num_questions,
                difficulty=difficulty,
                question_type=question_type,
                image_mode=image_mode,
                image_count=image_count,
                image_focus=image_focus,
                image_placement=image_placement,
                grade_level=grade_level,
                subject=subject,
            )
            used_mode = "openai"
        else:
            return jsonify({"error": f"Provider '{provider}' tidak dikenal."}), 400
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502

    quiz_json, quality_report = validate_and_clean_quiz(raw_quiz, extracted, image_mode=image_mode)
    if custom_title:
        quiz_json["judul_materi"] = custom_title
    if custom_desc:
        quiz_json["deskripsi"] = custom_desc
    quiz_json["jenjang_kelas"] = grade_level
    quiz_json["mata_pelajaran"] = subject
    diff_labels = {"mudah": "Mudah", "campuran": "Sedang", "hots": "Sulit (Analisis)"}
    quiz_json["tingkat_kesulitan"] = diff_labels.get(difficulty, "Sedang")

    # Auto-publish every generated quiz so it always appears on the Home Page
    published_id = save_published_quiz(quiz_json)
    published_rel_url = f"/quiz/{published_id}"
    published_full_url = f"{request.host_url.rstrip('/')}{published_rel_url}"

    public_images = [
        {
            "id": img["id"],
            "page": img["page"],
            "url": img["url"],
            "width": img["width"],
            "height": img["height"],
        }
        for img in extracted["images"]
    ]

    return jsonify({
        "status": "ok",
        "mode": used_mode,
        "published": {
            "id": published_id,
            "url": published_rel_url,
            "full_url": published_full_url,
        },
        "meta": {
            "filename": extracted["filename"],
            "total_pages": extracted["total_pages"],
            "total_images_extracted": len(public_images),
            "extracted_images": public_images,
            "quality_checks": quality_report,
        },
        "quiz": quiz_json,
    })


@app.route("/quiz/<quiz_id>")
def public_quiz(quiz_id):
    record = get_published_quiz(quiz_id)
    if not record:
        return "Kuis tidak ditemukan.", 404
    quiz_payload = dict(record["quiz"])
    quiz_payload["created_at"] = record["created_at"]
    return render_template(
        "quiz_public.html",
        quiz=quiz_payload,
        quiz_json_raw=json.dumps(quiz_payload, ensure_ascii=False),
    )


@app.route("/api/publish", methods=["POST"])
def api_publish():
    payload = request.get_json(silent=True) or {}
    quiz = payload.get("quiz")
    if not isinstance(quiz, dict) or not quiz.get("daftar_soal"):
        return jsonify({"error": "Data kuis tidak valid untuk dipublikasikan."}), 400

    quiz_id = save_published_quiz(quiz)
    rel_url = f"/quiz/{quiz_id}"
    full_url = f"{request.host_url.rstrip('/')}{rel_url}"
    return jsonify({"status": "ok", "id": quiz_id, "url": rel_url, "full_url": full_url})


@app.route("/api/published/<quiz_id>", methods=["DELETE"])
def api_delete_published(quiz_id):
    deleted = delete_published_quiz(quiz_id)
    if not deleted:
        return jsonify({"error": "Kuis tidak ditemukan."}), 404
    return jsonify({"status": "ok"})


@app.route("/api/check-essay", methods=["POST"])
def api_check_essay():
    payload = request.get_json(silent=True) or {}
    question = str(payload.get("pertanyaan", "")).strip()
    reference_key = str(payload.get("kunci_jawaban", "")).strip()
    user_answer = str(payload.get("jawaban_user", "")).strip()
    api_key = _load_env_key()
    result = check_essay_semantic(question, reference_key, user_answer, api_key=api_key)
    return jsonify(result)


@app.route("/api/export/<fmt>", methods=["POST"])
def api_export(fmt):
    payload = request.get_json(silent=True) or {}
    quiz = payload.get("quiz")
    if not isinstance(quiz, dict) or not quiz.get("daftar_soal"):
        return jsonify({"error": "Data kuis tidak ditemukan untuk diekspor."}), 400

    base_name = (quiz.get("sumber_file") or "kuis").rsplit(".", 1)[0]
    fmt = fmt.lower().strip()

    if fmt == "html":
        standalone_quiz = embed_local_images_base64(quiz, EXTRACTED_IMAGES_DIR)
        html_str = render_template(
            "quiz_public.html",
            quiz=standalone_quiz,
            quiz_json_raw=json.dumps(standalone_quiz, ensure_ascii=False),
        )
        buf = io.BytesIO(html_str.encode("utf-8"))
        buf.seek(0)
        return send_file(
            buf,
            as_attachment=True,
            download_name=f"kuis_{base_name}.html",
            mimetype="text/html",
        )
    if fmt == "docx":
        buf = export_to_docx(quiz, EXTRACTED_IMAGES_DIR)
        return send_file(
            buf,
            as_attachment=True,
            download_name=f"soal_{base_name}.docx",
            mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
    if fmt == "pdf":
        buf = export_to_pdf(quiz, EXTRACTED_IMAGES_DIR)
        return send_file(
            buf,
            as_attachment=True,
            download_name=f"soal_{base_name}.pdf",
            mimetype="application/pdf",
        )
    if fmt == "csv":
        buf = export_to_csv(quiz)
        return send_file(
            buf,
            as_attachment=True,
            download_name=f"soal_{base_name}.csv",
            mimetype="text/csv",
        )

    return jsonify({"error": f"Format ekspor '{fmt}' tidak didukung."}), 400


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    app.run(host="0.0.0.0", port=port, debug=debug)
