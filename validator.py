from difflib import SequenceMatcher
import random
import re


def _normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip().lower())


def _is_similar(a: str, b: str, threshold: float = 0.86) -> bool:
    na, nb = _normalize_text(a), _normalize_text(b)
    if not na or not nb:
        return False
    if na == nb:
        return True
    return SequenceMatcher(None, na, nb).ratio() >= threshold


def validate_and_clean_quiz(quiz_json: dict, extracted: dict, image_mode: str = "auto") -> tuple[dict, dict]:
    """
    Validate AI/Demo quiz output:
    1. Remove duplicate or near-duplicate questions.
    2. Verify every image_url (on question & options) exists in extracted images.
    3. Deduplicate options within multiple-choice questions.
    4. Validate answer keys and source page bounds.
    5. Renumber questions sequentially 1..N.
    """
    valid_urls = {img["url"] for img in extracted.get("images", [])}
    total_pages = max(1, extracted.get("total_pages", 1))

    if isinstance(quiz_json, list):
        quiz_json = {"daftar_soal": quiz_json}
    if not isinstance(quiz_json, dict):
        quiz_json = {}

    raw_questions = quiz_json.get("daftar_soal", [])
    cleaned_questions = []
    seen_questions = []

    report = {
        "duplicate_questions_removed": 0,
        "invalid_image_urls_fixed": 0,
        "duplicate_options_fixed": 0,
        "answer_keys_fixed": 0,
    }

    for q in raw_questions:
        if not isinstance(q, dict):
            continue

        pertanyaan = str(q.get("pertanyaan", "")).strip()
        if not pertanyaan:
            continue

        # 1. Anti-duplicate question check
        if any(_is_similar(pertanyaan, prev) for prev in seen_questions):
            report["duplicate_questions_removed"] += 1
            continue
        seen_questions.append(pertanyaan)

        tipe = str(q.get("tipe", "pilihan_ganda")).strip().lower()
        if tipe not in ("pilihan_ganda", "benar_salah", "esai"):
            tipe = "pilihan_ganda"

        # 2. Verify question image_url against actual extracted URLs
        img_url = q.get("image_url")
        if img_url is not None:
            if not isinstance(img_url, str) or img_url not in valid_urls:
                img_url = None
                report["invalid_image_urls_fixed"] += 1

        # 3. Validate page citation
        try:
            page_num = int(q.get("sumber_halaman", 1))
            page_num = max(1, min(total_pages, page_num))
        except (TypeError, ValueError):
            page_num = 1

        # 4. Validate options & answer key by question type
        opsi = q.get("opsi")
        kunci = str(q.get("kunci_jawaban", "")).strip()

        if tipe == "pilihan_ganda":
            if not isinstance(opsi, dict) or not opsi:
                opsi = {
                    "A": "Pilihan A",
                    "B": "Pilihan B",
                    "C": "Pilihan C",
                    "D": "Pilihan D",
                }
            cleaned_opsi = {}
            seen_opt_texts = set()
            for key, val in opsi.items():
                if isinstance(val, dict):
                    opt_text = str(val.get("teks", "")).strip() or f"Pilihan {key}"
                    opt_img = val.get("image_url")
                    if opt_img is not None and opt_img not in valid_urls:
                        opt_img = None
                        report["invalid_image_urls_fixed"] += 1
                    cleaned_opsi[key] = {"teks": opt_text, "image_url": opt_img}
                else:
                    opt_text = str(val).strip()
                    norm_opt = _normalize_text(opt_text)
                    if norm_opt in seen_opt_texts and norm_opt:
                        opt_text = f"{opt_text} (Opsi {key})"
                        report["duplicate_options_fixed"] += 1
                    seen_opt_texts.add(norm_opt)
                    cleaned_opsi[key] = opt_text

            opsi = cleaned_opsi
            kunci_norm = kunci.strip().upper().rstrip(".")
            if kunci_norm in opsi:
                kunci = kunci_norm
            elif kunci not in opsi:
                kunci = next(iter(opsi.keys()), "A")
                report["answer_keys_fixed"] += 1

        elif tipe == "benar_salah":
            opsi = {"Benar": "Benar", "Salah": "Salah"}
            if kunci.lower() in ("benar", "true", "b"):
                kunci = "Benar"
            elif kunci.lower() in ("salah", "false", "s"):
                kunci = "Salah"
            else:
                kunci = "Benar"
                report["answer_keys_fixed"] += 1

        else:  # esai
            opsi = None
            if not kunci:
                kunci = "Lihat poin pembahasan materi terkait."
                report["answer_keys_fixed"] += 1

        pembahasan = str(q.get("pembahasan", "")).strip() or f"Mengacu pada materi halaman {page_num}."

        cleaned_questions.append({
            "no": len(cleaned_questions) + 1,
            "tipe": tipe,
            "pertanyaan": pertanyaan,
            "image_url": img_url,
            "sumber_halaman": page_num,
            "opsi": opsi,
            "kunci_jawaban": kunci,
            "pembahasan": pembahasan,
        })

    # Enforce mixed image/text balance when image_mode == "auto" and total >= 3
    if image_mode == "auto" and len(cleaned_questions) >= 3:
        max_img_allowed = max(1, round(len(cleaned_questions) * 0.55))
        img_indices = [idx for idx, item in enumerate(cleaned_questions) if item.get("image_url")]
        if len(img_indices) > max_img_allowed:
            for idx in img_indices[max_img_allowed:]:
                cleaned_questions[idx]["image_url"] = None

    # Shuffle order so image questions, essay, true/false, and multiple choice are evenly mixed
    if len(cleaned_questions) > 1:
        random.shuffle(cleaned_questions)
        for idx, item in enumerate(cleaned_questions, start=1):
            item["no"] = idx

    cleaned_quiz = {
        "judul_materi": str(quiz_json.get("judul_materi", extracted.get("filename", "Kuis Materi"))).strip(),
        "sumber_file": extracted.get("filename", quiz_json.get("sumber_file", "")),
        "total_soal": len(cleaned_questions),
        "daftar_soal": cleaned_questions,
    }
    return cleaned_quiz, report
