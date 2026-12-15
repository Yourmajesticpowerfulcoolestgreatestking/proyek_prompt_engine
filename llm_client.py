import base64
import json
import re
import time
import requests


def _build_prompt(
    extracted: dict,
    num_questions: int,
    difficulty: str,
    question_type: str,
    image_mode: str,
    image_count: int,
    image_focus: str,
    image_placement: str,
    grade_level: str = "Mahasiswa",
    subject: str = "Umum",
) -> str:
    """Build strict Prompt Engineering instructions for JSON quiz generation."""
    pages_text = []
    for p in extracted["pages"]:
        if p.get("is_boilerplate"):
            continue
        if p["text"].strip():
            snippet = p["text"][:3000]
            pages_text.append(f"[Halaman/Slide {p['page']}]\n{snippet}")
        elif p.get("is_scanned"):
            pages_text.append(f"[Halaman {p['page']} - HALAMAN SCAN: Baca teks & diagram dari gambar halaman scan yang dilampirkan]")

    combined_text = "\n\n".join(pages_text)[:28000]

    images_info_lines = []
    for img in extracted["images"][:10]:
        images_info_lines.append(
            f"- {img['id']} (Halaman/Slide {img['page']}): URL = {img['url']}"
        )
    images_section = "\n".join(images_info_lines) if images_info_lines else "(Tidak ada gambar)"

    has_images = len(extracted["images"]) > 0
    if image_mode == "text_only" or not has_images:
        image_rule = "Semua soal berbasis teks. Isi field `image_url` dengan `null` untuk setiap soal."
    elif image_mode == "only_images":
        image_rule = (
            f"WAJIB membuat seluruh {num_questions} soal (sebanyak mungkin sesuai gambar tersedia) merujuk ke gambar dari daftar di bawah. "
            "Isi `image_url` dengan URL PERSIS dari daftar gambar."
        )
    elif image_mode == "custom":
        target = min(num_questions, max(0, image_count))
        image_rule = (
            f"WAJIB membuat TEPAT {target} soal yang menggunakan gambar dari daftar di bawah, "
            f"dan sisanya ({num_questions - target} soal) berbasis teks dengan `image_url`: `null`."
        )
    else:  # auto
        half_min = max(1, num_questions // 3)
        half_max = max(1, (num_questions * 2) // 3)
        if num_questions >= 2:
            image_rule = (
                f"WAJIB membuat CAMPURAN SEIMBANG antara soal teks dan soal bergambar: "
                f"buat sekitar {half_min} sampai {half_max} soal yang memakai gambar (`image_url` diisi URL persis dari daftar), "
                f"dan SISANYA WAJIB berupa soal teks murni dengan `image_url`: `null`. "
                f"DILARANG menjadikan semua soal bergambar."
            )
        else:
            image_rule = "Gunakan gambar dari daftar di bawah jika relevan, atau isi `image_url`: `null`."

    placement_rule = ""
    if has_images and image_mode != "text_only":
        if image_placement == "on_options" and len(extracted["images"]) >= 2:
            placement_rule = (
                "Untuk soal pilihan ganda bergambar, jadikan PILIHAN JAWABAN (A, B, C, D) berupa objek gambar: "
                "`{\"teks\": \"Label singkat\", \"image_url\": \"URL gambar persis\"}` (dan `image_url` pertanyaan utama diisi `null`)."
            )
        elif image_placement == "mixed" and len(extracted["images"]) >= 2:
            placement_rule = (
                "Kombinasikan penempatan gambar: ada soal yang gambarnya di PERTANYAAN (`image_url` di soal), "
                "dan ada soal pilihan ganda yang PILIHAN JAWABANNYA berupa gambar (`{\"teks\": \"...\", \"image_url\": \"...\"}`)."
            )
        else:
            placement_rule = "Letakkan `image_url` pada pertanyaan utama, sedangkan opsi A-D berupa teks biasa."

    pg_cnt = max(1, num_questions // 3)
    bs_cnt = max(1, num_questions // 3)
    es_cnt = max(1, num_questions - pg_cnt - bs_cnt)
    qtype_rule = {
        "pilihan_ganda": "Semua soal bertipe `pilihan_ganda` dengan 4 opsi (A, B, C, D) yang unik dan tidak duplikat.",
        "benar_salah": "Semua soal bertipe `benar_salah` dengan opsi `{\"Benar\": \"Benar\", \"Salah\": \"Salah\"}` dan `kunci_jawaban` bernilai `\"Benar\"` atau `\"Salah\"`.",
        "esai": "Semua soal bertipe `esai` (uraian singkat) dengan `opsi`: `null` dan `kunci_jawaban` berisi poin-poin jawaban benar.",
        "campuran": (
            f"WAJIB membagi tipe soal secara MERATA dan SEIMBANG: sekitar {pg_cnt} soal `pilihan_ganda`, "
            f"{bs_cnt} soal `benar_salah`, dan {es_cnt} soal `esai`! Dilarang didominasi oleh satu tipe saja. "
            f"Acak urutan kemunculannya agar tidak mengelompok."
        ),
    }.get(question_type, "Semua soal bertipe `pilihan_ganda`.")

    image_focus_desc = {
        "analisis": "Untuk soal bergambar, buat pertanyaan analisis alur proses atau hubungan antar komponen.",
        "identifikasi": "Untuk soal bergambar, fokus pada identifikasi bagian, nama komponen, atau label gambar.",
        "campuran": "Untuk soal bergambar, kombinasikan identifikasi bagian dan analisis proses.",
    }.get(image_focus, "")

    difficulty_desc = {
        "hots": "Level HOTS (Bloom C4/C5: analisis, studi kasus). Opsi pengecoh harus masuk akal.",
        "campuran": "Campuran seimbang antara pemahaman konsep (C2-C3) dan analisis HOTS (C4-C5).",
        "mudah": "Level pemahaman dasar dan definisi konsep (Bloom C1-C2) yang jelas.",
    }.get(difficulty, "Campuran seimbang.")

    return f"""Anda adalah EduQuiz-Doc, pembuat evaluasi akademik yang HANYA boleh membuat soal dari materi yang diberikan.

TUGAS UTAMA:
Buatlah tepat {num_questions} soal UNIK (tidak boleh ada pertanyaan atau opsi yang mirip/duplikat) dari materi "{extracted['filename']}".
Target Peserta: {grade_level} | Mata Pelajaran / Kategori: {subject}. Sesuaikan gaya bahasa dan kedalaman istilah dengan jenjang {grade_level}.

ATURAN KETAT:
1. DILARANG mengarang fakta di luar isi materi dokumen yang diberikan.
2. WAJIB menghasilkan TEPAT {num_questions} soal yang masing-masing membahas konsep/subtopik BERBEDA.
3. DILARANG menyebut nomor halaman/slide di dalam teks `pertanyaan` (seperti "Berdasarkan halaman 4..."). Pertanyaan harus berdiri sendiri secara konsep; nomor halaman cukup ditaruh di `sumber_halaman`.
4. ABAIKAN bagian non-materi seperti halaman sampul, kata pengantar, daftar isi, atau daftar pustaka—JANGAN pernah membuat soal atau mengambil gambar (`image_url`) dari gambar yang isinya Daftar Isi / Sampul!
5. KESESUAIAN GAMBAR: Jika soal memakai `image_url`, isi pertanyaan dan opsi jawaban WAJIB nyambung langsung dengan apa yang terlihat pada gambar tersebut! Jangan memasangkan gambar secara acak.
6. Tipe Soal: {qtype_rule}
7. Tingkat kesulitan: {difficulty_desc}
8. Aturan Gambar: {image_rule} {placement_rule} {image_focus_desc}
9. Setiap soal WAJIB memiliki `sumber_halaman` dan `pembahasan` yang menjelaskan konsep/alasan mengapa jawaban tersebut benar secara edukatif (DILARANG menulis pembahasan kosong/generik seperti "Sesuai materi halaman X").
10. Output HARUS berupa JSON VALID murni tanpa teks lain di luar JSON.

SKEMA JSON WAJIB:
{{
  "judul_materi": "Judul singkat topik materi",
  "sumber_file": "{extracted['filename']}",
  "total_soal": {num_questions},
  "daftar_soal": [
    {{
      "no": 1,
      "tipe": "pilihan_ganda",
      "pertanyaan": "Teks pertanyaan...",
      "image_url": "URL gambar persis atau null",
      "sumber_halaman": 1,
      "opsi": {{
        "A": "Teks opsi A (atau objek {{\"teks\": \"...\", \"image_url\": \"...\"}})",
        "B": "Teks opsi B",
        "C": "Teks opsi C",
        "D": "Teks opsi D"
      }},
      "kunci_jawaban": "A",
      "pembahasan": "Penjelasan alasan jawaban benar."
    }}
  ]
}}

DAFTAR GAMBAR TERSEDIA:
{images_section}

ISI MATERI DOKUMEN:
{combined_text}
"""


def _extract_json_from_text(raw_text: str) -> dict:
    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", cleaned)
    if fence_match:
        cleaned = fence_match.group(1).strip()
    return json.loads(cleaned)


def generate_with_gemini(
    api_key: str,
    model: str,
    extracted: dict,
    num_questions: int,
    difficulty: str,
    question_type: str,
    image_mode: str,
    image_count: int,
    image_focus: str,
    image_placement: str,
    grade_level: str = "Mahasiswa",
    subject: str = "Umum",
) -> dict:
    prompt_text = _build_prompt(
        extracted, num_questions, difficulty, question_type,
        image_mode, image_count, image_focus, image_placement,
        grade_level, subject,
    )
    parts = [{"text": prompt_text}]

    # Always attach scanned PDF pages so AI Vision can read them
    for p in extracted["pages"]:
        if p.get("is_scanned") and p.get("scan_image_path"):
            try:
                with open(p["scan_image_path"], "rb") as f:
                    b64 = base64.b64encode(f.read()).decode("utf-8")
                parts.append({"text": f"Halaman {p['page']} (PDF Scan - baca teks dan gambar di halaman ini):"})
                parts.append({"inline_data": {"mime_type": "image/png", "data": b64}})
            except Exception:
                continue

    for p in extracted["pages"]:
        if p.get("is_scanned") and p.get("scan_image_path"):
            try:
                with open(p["scan_image_path"], "rb") as f:
                    b64 = base64.b64encode(f.read()).decode("utf-8")
                content_items.append({"type": "text", "text": f"Halaman {p['page']} (PDF Scan - baca teks dan gambar di halaman ini):"})
                content_items.append({"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}})
            except Exception:
                continue

    if image_mode != "text_only" and extracted["images"]:
        for img in extracted["images"][:10]:
            try:
                with open(img["filepath"], "rb") as f:
                    b64 = base64.b64encode(f.read()).decode("utf-8")
                parts.append({"text": f"Gambar {img['id']} (Halaman {img['page']}, URL: {img['url']}):"})
                parts.append({"inline_data": {"mime_type": img["mime_type"], "data": b64}})
            except Exception:
                continue

    payload = {
        "contents": [{"parts": parts}],
        "generationConfig": {"temperature": 0.3, "responseMimeType": "application/json"},
    }

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    last_status = None
    max_attempts = 3

    for attempt in range(max_attempts):
        try:
            resp = requests.post(url, json=payload, timeout=90)
        except requests.RequestException as exc:
            last_status = "network"
            if attempt < max_attempts - 1:
                time.sleep(1.5)
                continue
            raise RuntimeError("Koneksi ke layanan AI terputus. Silakan coba lagi.") from exc

        if resp.status_code == 200:
            data = resp.json()
            try:
                raw_text = data["candidates"][0]["content"]["parts"][0]["text"]
            except (KeyError, IndexError) as exc:
                raise RuntimeError("AI tidak dapat memproses materi ini. Silakan coba lagi.") from exc
            return _extract_json_from_text(raw_text)

        last_status = resp.status_code
        if resp.status_code in (429, 500, 503, 504) and attempt < max_attempts - 1:
            time.sleep(2 * (attempt + 1))
            continue
        break

    if last_status in (503, 504):
        raise RuntimeError("Layanan AI sedang sibuk. Silakan coba lagi sebentar lagi.")
    if last_status == 429:
        raise RuntimeError("Batas penggunaan AI sementara tercapai. Tunggu sebentar lalu coba lagi.")
    if last_status in (401, 403):
        raise RuntimeError("Akses ke layanan AI ditolak. Periksa API Key di server.")
    raise RuntimeError("Terjadi gangguan saat menghubungi layanan AI. Silakan coba lagi.")


def generate_with_openai_compatible(
    api_key: str,
    base_url: str,
    model: str,
    extracted: dict,
    num_questions: int,
    difficulty: str,
    question_type: str,
    image_mode: str,
    image_count: int,
    image_focus: str,
    image_placement: str,
    grade_level: str = "Mahasiswa",
    subject: str = "Umum",
) -> dict:
    prompt_text = _build_prompt(
        extracted, num_questions, difficulty, question_type,
        image_mode, image_count, image_focus, image_placement,
        grade_level, subject,
    )
    content_items = [{"type": "text", "text": prompt_text}]

    for p in extracted["pages"]:
        if p.get("is_scanned") and p.get("scan_image_path"):
            try:
                with open(p["scan_image_path"], "rb") as f:
                    b64 = base64.b64encode(f.read()).decode("utf-8")
                content_items.append({"type": "text", "text": f"Halaman {p['page']} (PDF Scan - baca teks dan gambar di halaman ini):"})
                content_items.append({"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}})
            except Exception:
                continue

    if image_mode != "text_only" and extracted["images"]:
        for img in extracted["images"][:6]:
            try:
                with open(img["filepath"], "rb") as f:
                    b64 = base64.b64encode(f.read()).decode("utf-8")
                content_items.append({"type": "text", "text": f"Gambar {img['id']} (Halaman {img['page']}, URL: {img['url']}):"})
                content_items.append({"type": "image_url", "image_url": {"url": f"data:{img['mime_type']};base64,{b64}"}})
            except Exception:
                continue

    endpoint = f"{base_url.rstrip('/')}/chat/completions"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {
        "model": model,
        "temperature": 0.3,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": "Anda adalah pembuat kuis akademik yang hanya mengeluarkan JSON valid."},
            {"role": "user", "content": content_items},
        ],
    }

    resp = requests.post(endpoint, headers=headers, json=payload, timeout=90)
    if resp.status_code != 200:
        raise RuntimeError(f"API Error ({resp.status_code}): {resp.text[:300]}")

    data = resp.json()
    raw_text = data["choices"][0]["message"]["content"]
    return _extract_json_from_text(raw_text)


def _extract_meaningful_sentences(pages: list) -> list[tuple[int, str]]:
    """Extract distinct, complete sentences from non-boilerplate pages for demo mode."""
    facts = []
    for p in pages:
        if p.get("is_boilerplate"):
            continue
        raw = re.sub(r"\[File:.*?\]\s*", "", p.get("text", ""))
        # Join wrapped lines within paragraphs, keep double newlines as paragraph breaks
        paragraphs = re.split(r"\n\s*\n+", raw)
        for para in paragraphs:
            joined = re.sub(r"\s+", " ", para).strip()
            chunks = re.split(r"(?<=[.!?])\s+", joined)
            for ch in chunks:
                clean = ch.strip(" -•\t")
                if len(clean) >= 45 and not clean.isupper() and not clean.lower().startswith("bab "):
                    facts.append((p["page"], clean))
    return facts


def generate_demo_quiz(
    extracted: dict,
    num_questions: int,
    question_type: str = "pilihan_ganda",
    image_mode: str = "auto",
    image_count: int = 2,
    image_focus: str = "campuran",
    image_placement: str = "on_question",
) -> dict:
    """Generate offline preview quiz using actual extracted sentences and image URLs."""
    daftar_soal = []
    images = extracted["images"]
    content_pages = [p for p in extracted["pages"] if not p.get("is_boilerplate") and p["text"].strip()]
    if not content_pages:
        content_pages = [p for p in extracted["pages"] if not p.get("is_boilerplate")] or extracted["pages"]

    facts = _extract_meaningful_sentences(content_pages)

    if image_mode == "text_only" or not images:
        target_img_questions = 0
    elif image_mode == "only_images":
        target_img_questions = min(num_questions, len(images))
    elif image_mode == "custom":
        target_img_questions = min(num_questions, max(0, image_count), len(images))
    else:
        target_img_questions = min(len(images), max(1, num_questions // 2))

    focus_stems = {
        "analisis": [
            "Berdasarkan alur atau hubungan antar komponen pada gambar di bawah, kesimpulan mana yang paling tepat?",
            "Jika terjadi gangguan pada bagian utama dalam diagram di bawah, dampak apa yang paling mungkin terjadi?",
            "Mengapa urutan proses pada diagram berikut disusun demikian?",
        ],
        "identifikasi": [
            "Perhatikan komponen pada gambar di bawah ini. Manakah fungsi yang paling tepat?",
            "Bagian manakah pada diagram berikut yang berperan sebagai penghubung utama?",
            "Berdasarkan label pada gambar berikut, pernyataan manakah yang benar?",
        ],
        "campuran": [
            "Perhatikan gambar materi di bawah ini. Pernyataan manakah yang paling tepat?",
            "Berdasarkan diagram berikut, bagaimana mekanisme kerja sistem yang ditunjukkan?",
            "Apa peran komponen utama yang terlihat pada ilustrasi berikut?",
        ],
    }.get(image_focus, ["Perhatikan gambar berikut. Manakah pernyataan yang paling tepat?"])

    mixed_cycle = ["pilihan_ganda", "benar_salah", "esai"]

    for i in range(1, num_questions + 1):
        tipe = mixed_cycle[(i - 1) % len(mixed_cycle)] if question_type == "campuran" else question_type
        use_img = i <= target_img_questions
        img = images[(i - 1) % len(images)] if (use_img and images) else None

        fact_page, fact_text = facts[(i - 1) % len(facts)] if facts else (content_pages[0]["page"], "Konsep utama yang dijelaskan dalam materi ini.")
        page_num = img["page"] if img else fact_page

        # Extract a concise topic keyword/phrase from the sentence
        words = fact_text.split()
        short_fact = " ".join(words[:16]) + ("..." if len(words) > 16 else "")

        if tipe == "pilihan_ganda":
            use_img_options = (
                use_img
                and len(images) >= 2
                and (image_placement == "on_options" or (image_placement == "mixed" and i % 2 == 0))
            )
            if use_img_options:
                keys = ["A", "B", "C", "D"]
                opsi = {}
                for idx, k in enumerate(keys):
                    opt_img = images[idx % len(images)]
                    opsi[k] = {
                        "teks": f"Ilustrasi {idx + 1}",
                        "image_url": opt_img["url"],
                    }
                daftar_soal.append({
                    "no": i,
                    "tipe": "pilihan_ganda",
                    "pertanyaan": f"Manakah diagram yang tepat menggambarkan konsep: \"{short_fact}\"?",
                    "image_url": None,
                    "sumber_halaman": images[0]["page"],
                    "opsi": opsi,
                    "kunci_jawaban": "A",
                    "pembahasan": f"Diagram pada pilihan A sesuai dengan penjelasan materi pada halaman {images[0]['page']}.",
                })
            elif img:
                stem = focus_stems[(i - 1) % len(focus_stems)]
                daftar_soal.append({
                    "no": i,
                    "tipe": "pilihan_ganda",
                    "pertanyaan": stem,
                    "image_url": img["url"],
                    "sumber_halaman": img["page"],
                    "opsi": {
                        "A": f"Sesuai dengan prinsip: {short_fact}",
                        "B": "Komponen bekerja secara terisolasi tanpa pertukaran data",
                        "C": "Mekanisme tersebut hanya berlaku sebagai cadangan pasif",
                        "D": "Alur sistem berjalan berlawanan dengan urutan yang digambarkan",
                    },
                    "kunci_jawaban": "A",
                    "pembahasan": f"Merujuk pada diagram dan penjelasan di halaman {img['page']}.",
                })
            else:
                daftar_soal.append({
                    "no": i,
                    "tipe": "pilihan_ganda",
                    "pertanyaan": f"Manakah pernyataan yang paling akurat mengenai topik berikut: \"{short_fact}\"?",
                    "image_url": None,
                    "sumber_halaman": page_num,
                    "opsi": {
                        "A": fact_text,
                        "B": "Pernyataan tersebut tidak berpengaruh terhadap cara kerja sistem",
                        "C": "Mekanisme tersebut hanya berlaku pada kondisi darurat",
                        "D": "Konsep tersebut bertentangan dengan arsitektur utama materi",
                    },
                    "kunci_jawaban": "A",
                    "pembahasan": f"Sesuai dengan materi yang dibahas pada halaman {page_num}.",
                })

        elif tipe == "benar_salah":
            daftar_soal.append({
                "no": i,
                "tipe": "benar_salah",
                "pertanyaan": f"Tentukan apakah pernyataan berikut Benar atau Salah: \"{fact_text}\"",
                "image_url": img["url"] if img else None,
                "sumber_halaman": page_num,
                "opsi": {"Benar": "Benar", "Salah": "Salah"},
                "kunci_jawaban": "Benar",
                "pembahasan": f"Pernyataan tersebut tercantum secara langsung pada materi halaman {page_num}.",
            })

        else:  # esai
            daftar_soal.append({
                "no": i,
                "tipe": "esai",
                "pertanyaan": f"Jelaskan maksud dan fungsi dari konsep berikut berdasarkan materi: \"{short_fact}\"",
                "image_url": img["url"] if img else None,
                "sumber_halaman": page_num,
                "opsi": None,
                "kunci_jawaban": fact_text,
                "pembahasan": f"Pembahasan lengkap dapat dilihat pada materi halaman {page_num}.",
            })

    return {
        "judul_materi": extracted["filename"].rsplit(".", 1)[0].replace("_", " ").title(),
        "sumber_file": extracted["filename"],
        "total_soal": len(daftar_soal),
        "daftar_soal": daftar_soal,
    }


def check_essay_semantic(question: str, reference_key: str, user_answer: str, api_key: str = "", model: str = "gemini-3.5-flash-lite") -> dict:
    """
    Evaluate an essay answer by meaning/core concept (not exact word match).
    Uses Gemini AI when api_key is available, with a smart keyword-overlap fallback.
    """
    ans_clean = (user_answer or "").strip()
    if not ans_clean:
        return {"sesuai": False, "skor": 0, "umpan_balik": "Jawaban masih kosong."}

    if api_key:
        prompt = f"""Bandingkan jawaban siswa dengan kunci jawaban berdasarkan MAKNA dan INTI KONSEPnya (tidak harus sama persis kata-katanya; jika intinya sama atau mirip walaupun kalimat berbeda, anggap BENAR/SESUAI).

Pertanyaan: {question}
Kunci Jawaban Acuan: {reference_key}
Jawaban Siswa: {ans_clean}

Keluarlah HANYA dalam JSON valid:
{{
  "sesuai": true atau false,
  "skor": angka 0-100,
  "umpan_balik": "Penjelasan singkat 1 kalimat dalam bahasa Indonesia"
}}"""
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.1, "responseMimeType": "application/json"},
        }
        try:
            resp = requests.post(url, json=payload, timeout=20)
            if resp.status_code == 200:
                raw = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
                res = _extract_json_from_text(raw)
                return {
                    "sesuai": bool(res.get("sesuai", False)),
                    "skor": int(res.get("skor", 0)),
                    "umpan_balik": str(res.get("umpan_balik", "")).strip() or "Sudah diperiksa oleh AI.",
                }
        except Exception:
            pass

    # Fallback: semantic keyword & fuzzy similarity check
    stopwords = {"yang", "dan", "di", "ke", "dari", "untuk", "dengan", "pada", "adalah", "yaitu", "atau", "sebagai", "dalam", "agar", "dapat", "ini", "itu", "oleh"}
    ref_tokens = {w for w in re.findall(r"[a-z0-9]+", reference_key.lower()) if len(w) > 2 and w not in stopwords}
    ans_tokens = {w for w in re.findall(r"[a-z0-9]+", ans_clean.lower()) if len(w) > 2 and w not in stopwords}

    if not ref_tokens:
        return {"sesuai": True, "skor": 80, "umpan_balik": "Jawaban tercatat."}

    overlap = len(ref_tokens & ans_tokens) / len(ref_tokens)
    score = min(100, int(round(overlap * 130)))
    is_ok = score >= 50 or overlap >= 0.4
    feedback = (
        "Inti jawaban sudah sesuai dengan konsep kunci."
        if is_ok
        else "Inti jawaban belum mencakup poin utama kunci jawaban."
    )
    return {"sesuai": is_ok, "skor": score, "umpan_balik": feedback}
