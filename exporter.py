import base64
import copy
import csv
import io
import mimetypes
import os
from urllib.parse import urlparse
import docx
from docx.shared import Inches, Pt, RGBColor
import pymupdf


def _resolve_local_image(image_url: str, extracted_images_dir: str):
    """Map an extracted or sample image URL back to its local file path under static/."""
    if not image_url:
        return None
    try:
        path = urlparse(image_url).path
        static_root = os.path.dirname(os.path.normpath(extracted_images_dir))
        for marker, base_dir in (
            ("/static/extracted_images/", extracted_images_dir),
            ("/static/sample_images/", os.path.join(static_root, "sample_images")),
        ):
            if marker in path:
                rel = path.split(marker, 1)[1].replace("/", os.sep)
                full_path = os.path.normpath(os.path.join(base_dir, rel))
                if full_path.startswith(os.path.normpath(base_dir)) and os.path.exists(full_path):
                    return full_path
    except Exception:
        pass
    return None


def export_to_docx(quiz: dict, extracted_images_dir: str) -> io.BytesIO:
    """Export quiz JSON to a formatted Word (.docx) exam document with embedded images and answer key."""
    doc = docx.Document()
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)

    title = doc.add_heading(quiz.get("judul_materi", "Naskah Soal Kuis"), level=1)
    title.runs[0].font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)

    meta = doc.add_paragraph(
        f"Sumber Materi: {quiz.get('sumber_file', '-')}  |  Jumlah Soal: {quiz.get('total_soal', len(quiz.get('daftar_soal', [])))}"
    )
    meta.runs[0].font.size = Pt(9.5)
    meta.runs[0].font.color.rgb = RGBColor(0x64, 0x74, 0x8B)

    doc.add_paragraph("─" * 55)

    for soal in quiz.get("daftar_soal", []):
        p_q = doc.add_paragraph()
        p_q.paragraph_format.space_before = Pt(8)
        p_q.paragraph_format.space_after = Pt(4)
        r_no = p_q.add_run(f"{soal.get('no')}. ")
        r_no.bold = True
        p_q.add_run(soal.get("pertanyaan", ""))

        img_path = _resolve_local_image(soal.get("image_url"), extracted_images_dir)
        if img_path:
            p_img = doc.add_paragraph()
            p_img.add_run().add_picture(img_path, width=Inches(4.2))

        tipe = soal.get("tipe", "pilihan_ganda")
        opsi = soal.get("opsi")
        if tipe in ("pilihan_ganda", "benar_salah") and isinstance(opsi, dict):
            for key, val in opsi.items():
                p_opt = doc.add_paragraph()
                p_opt.paragraph_format.left_indent = Inches(0.3)
                p_opt.paragraph_format.space_before = Pt(0)
                p_opt.paragraph_format.space_after = Pt(2)
                p_opt.paragraph_format.line_spacing = 1.1
                if isinstance(val, dict):
                    p_opt.add_run(f"{key}. {val.get('teks', '')}")
                    opt_img = _resolve_local_image(val.get("image_url"), extracted_images_dir)
                    if opt_img:
                        p_opt_img = doc.add_paragraph()
                        p_opt_img.paragraph_format.left_indent = Inches(0.55)
                        p_opt_img.paragraph_format.space_before = Pt(0)
                        p_opt_img.paragraph_format.space_after = Pt(3)
                        p_opt_img.add_run().add_picture(opt_img, width=Inches(2.4))
                else:
                    line_txt = f"{val}" if (tipe == "benar_salah" or str(key) == str(val)) else f"{key}. {val}"
                    p_opt.add_run(line_txt)
        elif tipe == "esai":
            p_ans_line = doc.add_paragraph("Jawaban: ____________________________________________________________")
            p_ans_line.paragraph_format.left_indent = Inches(0.3)

    # Answer Key Section on a new page
    doc.add_page_break()
    doc.add_heading("Kunci Jawaban & Pembahasan", level=2)
    for soal in quiz.get("daftar_soal", []):
        p_k = doc.add_paragraph()
        p_k.paragraph_format.space_after = Pt(4)
        r_k = p_k.add_run(f"No. {soal.get('no')} — Kunci: {soal.get('kunci_jawaban')} (Hal. {soal.get('sumber_halaman', '-')})\n")
        r_k.bold = True
        p_k.add_run(soal.get("pembahasan", ""))

    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf


def export_to_pdf(quiz: dict, extracted_images_dir: str) -> io.BytesIO:
    """Export quiz JSON to a printable PDF exam sheet with embedded images and answer key."""
    doc = pymupdf.open()
    page = doc.new_page()
    margin = 50
    max_w = page.rect.width - 2 * margin
    y = 55

    def ensure_space(needed_h):
        nonlocal page, y
        if y + needed_h > page.rect.height - 50:
            page = doc.new_page()
            y = 50

    def draw_wrapped(text, fontsize=10.5, x=margin, bold=False, color=(0.1, 0.14, 0.2), extra_gap=2):
        nonlocal page, y
        fontname = "hebo" if bold else "helv"
        # Estimate generous max height so insert_textbox succeeds, then use remaining height (rc) for exact y advance
        usable_w = (margin + max_w) - x
        chars_per_line = max(45, int(usable_w / (fontsize * 0.45)))
        lines_est = max(1, (len(text) // chars_per_line) + text.count("\n") + 2)
        box_h = lines_est * (fontsize * 1.45) + 12
        ensure_space(min(box_h, 80))
        rect = pymupdf.Rect(x, y, margin + max_w, y + box_h)
        rc = page.insert_textbox(rect, text, fontsize=fontsize, fontname=fontname, color=color)
        if rc < 0:
            box_h += abs(rc) + 16
            ensure_space(box_h)
            rect = pymupdf.Rect(x, y, margin + max_w, y + box_h)
            rc = page.insert_textbox(rect, text, fontsize=fontsize, fontname=fontname, color=color)
        used_h = max(fontsize * 1.2, box_h - max(0.0, rc))
        y += used_h + extra_gap

    draw_wrapped(quiz.get("judul_materi", "Naskah Soal Kuis"), fontsize=15, bold=True)
    draw_wrapped(
        f"Sumber: {quiz.get('sumber_file', '-')} | Total Soal: {quiz.get('total_soal', len(quiz.get('daftar_soal', [])))}",
        fontsize=9.5,
        color=(0.4, 0.45, 0.55),
    )
    y += 8

    for soal in quiz.get("daftar_soal", []):
        draw_wrapped(f"{soal.get('no')}. {soal.get('pertanyaan', '')}", fontsize=10.5, bold=True)

        img_path = _resolve_local_image(soal.get("image_url"), extracted_images_dir)
        if img_path:
            ensure_space(165)
            page.insert_image(pymupdf.Rect(margin + 15, y, margin + 275, y + 150), filename=img_path, keep_proportion=True)
            y += 160

        tipe = soal.get("tipe", "pilihan_ganda")
        opsi = soal.get("opsi")
        if tipe in ("pilihan_ganda", "benar_salah") and isinstance(opsi, dict):
            for key, val in opsi.items():
                if isinstance(val, dict):
                    draw_wrapped(f"{key}. {val.get('teks', '')}", fontsize=10, x=margin + 18)
                    opt_img = _resolve_local_image(val.get("image_url"), extracted_images_dir)
                    if opt_img:
                        ensure_space(105)
                        page.insert_image(pymupdf.Rect(margin + 36, y, margin + 196, y + 95), filename=opt_img, keep_proportion=True)
                        y += 102
                else:
                    line_txt = f"{val}" if (tipe == "benar_salah" or str(key) == str(val)) else f"{key}. {val}"
                    draw_wrapped(line_txt, fontsize=10, x=margin + 18, extra_gap=2)
        elif tipe == "esai":
            draw_wrapped("Jawaban: ........................................................................", fontsize=10, x=margin + 18)

        y += 8

    # Answer key page
    page = doc.new_page()
    y = 55
    draw_wrapped("KUNCI JAWABAN & PEMBAHASAN", fontsize=13, bold=True)
    y += 6
    for soal in quiz.get("daftar_soal", []):
        draw_wrapped(
            f"No. {soal.get('no')} - Kunci: {soal.get('kunci_jawaban')} (Hal. {soal.get('sumber_halaman', '-')})",
            fontsize=10,
            bold=True,
        )
        draw_wrapped(soal.get("pembahasan", ""), fontsize=9.5, x=margin + 12, color=(0.3, 0.35, 0.42))
        y += 4

    buf = io.BytesIO(doc.tobytes())
    doc.close()
    buf.seek(0)
    return buf


def export_to_csv(quiz: dict) -> io.BytesIO:
    """Export quiz JSON to UTF-8 BOM CSV compatible with Excel / Kahoot / Quizizz import."""
    text_buf = io.StringIO()
    writer = csv.writer(text_buf)
    writer.writerow([
        "No",
        "Tipe Soal",
        "Pertanyaan",
        "Opsi A",
        "Opsi B",
        "Opsi C",
        "Opsi D",
        "Kunci Jawaban",
        "URL Gambar Soal",
        "Sumber Halaman",
        "Pembahasan",
    ])

    for soal in quiz.get("daftar_soal", []):
        opsi = soal.get("opsi") or {}

        def fmt_opt(k):
            v = opsi.get(k, "")
            if isinstance(v, dict):
                return f"{v.get('teks', '')} ({v.get('image_url') or '-'})"
            return v

        writer.writerow([
            soal.get("no", ""),
            soal.get("tipe", ""),
            soal.get("pertanyaan", ""),
            fmt_opt("A") or fmt_opt("Benar"),
            fmt_opt("B") or fmt_opt("Salah"),
            fmt_opt("C"),
            fmt_opt("D"),
            soal.get("kunci_jawaban", ""),
            soal.get("image_url") or "",
            soal.get("sumber_halaman", ""),
            soal.get("pembahasan", ""),
        ])

    byte_buf = io.BytesIO(text_buf.getvalue().encode("utf-8-sig"))
    byte_buf.seek(0)
    return byte_buf


def embed_local_images_base64(quiz: dict, extracted_images_dir: str) -> dict:
    """Return a copy of quiz with local extracted image URLs converted to Base64 data URIs for standalone HTML export."""
    cloned = copy.deepcopy(quiz)

    def to_data_uri(url):
        path = _resolve_local_image(url, extracted_images_dir)
        if not path:
            return url
        mime, _ = mimetypes.guess_type(path)
        mime = mime or "image/png"
        try:
            with open(path, "rb") as f:
                b64 = base64.b64encode(f.read()).decode("utf-8")
            return f"data:{mime};base64,{b64}"
        except Exception:
            return url

    for soal in cloned.get("daftar_soal", []):
        if soal.get("image_url"):
            soal["image_url"] = to_data_uri(soal["image_url"])
        opsi = soal.get("opsi")
        if isinstance(opsi, dict):
            for k, v in opsi.items():
                if isinstance(v, dict) and v.get("image_url"):
                    v["image_url"] = to_data_uri(v["image_url"])

    return cloned
