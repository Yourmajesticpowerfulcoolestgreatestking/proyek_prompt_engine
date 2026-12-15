import os
import io
import re
import shutil
import subprocess
import tempfile
import uuid
import hashlib
import zipfile
import pymupdf
from PIL import Image
from pptx import Presentation
import docx

MIN_IMAGE_WIDTH = 80
MIN_IMAGE_HEIGHT = 80
MIN_IMAGE_BYTES = 200


def _is_boilerplate_page(text: str) -> bool:
    """Detect non-material pages like Table of Contents (Daftar Isi), References, or Cover."""
    if not text or not text.strip():
        return False
    lower = text.strip().lower()
    lines = [ln.strip() for ln in lower.splitlines() if ln.strip()]
    if not lines:
        return False

    first_block = " ".join(lines[:3])
    toc_headers = ("daftar isi", "table of contents", "daftar gambar", "daftar tabel", "kata pengantar", "daftar pustaka", "references", "bibliography")
    if any(h in first_block for h in toc_headers):
        return True

    # Detect TOC dot-leaders or many lines ending in page numbers (e.g., "Bab 1 .... 5")
    toc_line_count = sum(1 for ln in lines if re.search(r"(\.{3,}|…)\s*\d+$", ln) or re.search(r"\s+\d{1,3}$", ln))
    if len(lines) >= 4 and (toc_line_count / len(lines)) >= 0.5:
        return True

    return False


def _save_valid_image(img_bytes: bytes, output_dir: str, filename_prefix: str, base_url: str, seen_hashes: set):
    """Validate image dimensions, size, and uniqueness (MD5), then save as PNG/JPEG."""
    if len(img_bytes) < MIN_IMAGE_BYTES:
        return None

    img_hash = hashlib.md5(img_bytes).hexdigest()
    if img_hash in seen_hashes:
        return None

    try:
        with Image.open(io.BytesIO(img_bytes)) as img:
            width, height = img.size
            if width < MIN_IMAGE_WIDTH or height < MIN_IMAGE_HEIGHT:
                return None

            ext = "png"
            if img.mode in ("RGB", "L") and (img.format == "JPEG"):
                ext = "jpg"
            elif img.mode == "CMYK":
                img = img.convert("RGB")
                ext = "jpg"
            elif img.mode not in ("RGB", "RGBA", "L"):
                img = img.convert("RGBA")

            filename = f"{filename_prefix}.{ext}"
            filepath = os.path.join(output_dir, filename)

            if ext == "jpg":
                img.save(filepath, format="JPEG", quality=88)
                mime_type = "image/jpeg"
            else:
                img.save(filepath, format="PNG")
                mime_type = "image/png"

            seen_hashes.add(img_hash)
            return {
                "filename": filename,
                "filepath": filepath,
                "url": f"{base_url.rstrip('/')}/{filename}",
                "mime_type": mime_type,
                "width": width,
                "height": height,
            }
    except Exception:
        return None


def extract_from_pdf(file_bytes: bytes, output_dir: str, base_url: str, seen_hashes: set = None):
    """Extract text and deduplicated images per page from a PDF file.
    Automatically renders scanned pages (low/no digital text) for AI Vision reading.
    """
    pages = []
    images = []
    seen_xrefs = set()
    if seen_hashes is None:
        seen_hashes = set()

    doc = pymupdf.open(stream=file_bytes, filetype="pdf")
    for page_idx in range(len(doc)):
        page = doc[page_idx]
        page_num = page_idx + 1
        text = page.get_text("text").strip()
        is_scanned = len(text) < 25

        page_info = {
            "page": page_num,
            "text": text,
            "is_scanned": is_scanned,
            "is_boilerplate": _is_boilerplate_page(text),
            "scan_image_path": None,
            "scan_image_url": None,
        }

        page_embedded_count = 0
        for img_idx, img_info in enumerate(page.get_images(full=True), start=1):
            xref = img_info[0]
            if xref in seen_xrefs:
                continue
            seen_xrefs.add(xref)

            try:
                base_image = doc.extract_image(xref)
                img_bytes = base_image.get("image", b"")
                meta = _save_valid_image(
                    img_bytes,
                    output_dir,
                    f"hal_{page_num}_gbr_{img_idx}",
                    base_url,
                    seen_hashes,
                )
                if meta:
                    meta["page"] = page_num
                    meta["id"] = f"IMG_{len(images) + 1}"
                    images.append(meta)
                    page_embedded_count += 1
            except Exception:
                continue

        # If page is a scanned PDF page, render the page image for AI Vision
        if is_scanned:
            try:
                pix = page.get_pixmap(dpi=150)
                scan_filename = f"hal_{page_num}_scan.png"
                scan_filepath = os.path.join(output_dir, scan_filename)
                pix.save(scan_filepath)
                scan_url = f"{base_url.rstrip('/')}/{scan_filename}"
                page_info["scan_image_path"] = scan_filepath
                page_info["scan_image_url"] = scan_url

                # If no separate sub-images were found on this scanned page, expose the scan page as an image option too
                if page_embedded_count == 0:
                    images.append({
                        "filename": scan_filename,
                        "filepath": scan_filepath,
                        "url": scan_url,
                        "mime_type": "image/png",
                        "width": pix.width,
                        "height": pix.height,
                        "page": page_num,
                        "id": f"IMG_{len(images) + 1}",
                    })
            except Exception:
                pass

        pages.append(page_info)

    doc.close()
    return pages, images


def _process_pptx_shape(shape, slide_idx, texts, images, output_dir, base_url, seen_hashes, img_counter_ref):
    """Recursively extract text, tables, and images (including grouped shapes & placeholders) from a PPTX shape."""
    if shape.has_text_frame:
        txt = shape.text_frame.text.strip()
        if txt:
            texts.append(txt)
    if shape.has_table:
        for row in shape.table.rows:
            row_txt = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
            if row_txt:
                texts.append(row_txt)
    if hasattr(shape, "image"):
        try:
            img_counter_ref[0] += 1
            img_bytes = shape.image.blob
            meta = _save_valid_image(
                img_bytes,
                output_dir,
                f"slide_{slide_idx}_gbr_{img_counter_ref[0]}",
                base_url,
                seen_hashes,
            )
            if meta:
                meta["page"] = slide_idx
                meta["id"] = f"IMG_{len(images) + 1}"
                images.append(meta)
        except Exception:
            pass
    if shape.shape_type == 6 and hasattr(shape, "shapes"):  # GROUP shape
        for sub_shape in shape.shapes:
            _process_pptx_shape(sub_shape, slide_idx, texts, images, output_dir, base_url, seen_hashes, img_counter_ref)


def extract_from_pptx(file_bytes: bytes, output_dir: str, base_url: str, seen_hashes: set = None):
    """Extract text, speaker notes, and deduplicated images per slide from a PPTX file."""
    pages = []
    images = []
    if seen_hashes is None:
        seen_hashes = set()

    prs = Presentation(io.BytesIO(file_bytes))
    for slide_idx, slide in enumerate(prs.slides, start=1):
        texts = []
        img_counter_ref = [0]

        for shape in slide.shapes:
            _process_pptx_shape(shape, slide_idx, texts, images, output_dir, base_url, seen_hashes, img_counter_ref)

        if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
            notes = slide.notes_slide.notes_text_frame.text.strip()
            if notes:
                texts.append(f"[Catatan Slide] {notes}")

        joined = "\n".join(texts)
        pages.append({
            "page": slide_idx,
            "text": joined,
            "is_boilerplate": _is_boilerplate_page(joined),
        })

    return pages, images


def extract_from_docx(file_bytes: bytes, output_dir: str, base_url: str, seen_hashes: set = None):
    """Extract text and deduplicated embedded images from a DOCX file."""
    document = docx.Document(io.BytesIO(file_bytes))
    paragraphs = [p.text.strip() for p in document.paragraphs if p.text.strip()]

    for table in document.tables:
        for row in table.rows:
            row_txt = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
            if row_txt:
                paragraphs.append(row_txt)

    pages = []
    chunk_size = 25
    for idx in range(0, max(1, len(paragraphs)), chunk_size):
        chunk = paragraphs[idx : idx + chunk_size]
        joined = "\n".join(chunk)
        pages.append({
            "page": (idx // chunk_size) + 1,
            "text": joined,
            "is_boilerplate": _is_boilerplate_page(joined),
        })

    images = []
    if seen_hashes is None:
        seen_hashes = set()
    img_counter = 0
    for rel in document.part.rels.values():
        if "image" in rel.target_ref:
            try:
                img_counter += 1
                img_bytes = rel.target_part.blob
                meta = _save_valid_image(
                    img_bytes,
                    output_dir,
                    f"doc_gbr_{img_counter}",
                    base_url,
                    seen_hashes,
                )
                if meta:
                    meta["page"] = 1
                    meta["id"] = f"IMG_{len(images) + 1}"
                    images.append(meta)
            except Exception:
                continue

    return pages, images


import zipfile


def extract_from_image(filename: str, file_bytes: bytes, output_dir: str, base_url: str, seen_hashes: set):
    """Handle direct image files (.png, .jpg, .jpeg) inside a folder or zip."""
    safe_name = os.path.splitext(os.path.basename(filename))[0]
    safe_name = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in safe_name)[:40]
    meta = _save_valid_image(file_bytes, output_dir, f"img_{safe_name}", base_url, seen_hashes)
    pages = [{"page": 1, "text": "", "is_scanned": True, "scan_image_path": meta["filepath"] if meta else None, "scan_image_url": meta["url"] if meta else None}]
    images = []
    if meta:
        meta["page"] = 1
        meta["id"] = "IMG_1"
        images.append(meta)
    return pages, images


def extract_from_ppt(file_bytes: bytes, output_dir: str, base_url: str, seen_hashes: set = None):
    """Convert legacy .ppt (97-2003) to .pptx via PowerPoint COM (Windows) or LibreOffice, then extract."""
    if seen_hashes is None:
        seen_hashes = set()

    tmp_dir = tempfile.mkdtemp(prefix="eduquiz_ppt_")
    try:
        ppt_path = os.path.join(tmp_dir, "input.ppt")
        pptx_path = os.path.join(tmp_dir, "converted.pptx")
        with open(ppt_path, "wb") as f:
            f.write(file_bytes)

        converted = False
        # 1. Try Microsoft PowerPoint COM on Windows
        try:
            import pythoncom
            import win32com.client

            pythoncom.CoInitialize()
            pp = None
            pres = None
            try:
                pp = win32com.client.DispatchEx("PowerPoint.Application")
                pres = pp.Presentations.Open(ppt_path, WithWindow=False)
                pres.SaveAs(pptx_path, 24)  # 24 = ppSaveAsOpenXMLPresentation
                converted = os.path.exists(pptx_path)
            finally:
                if pres is not None:
                    try:
                        pres.Close()
                    except Exception:
                        pass
                if pp is not None:
                    try:
                        pp.Quit()
                    except Exception:
                        pass
                pythoncom.CoUninitialize()
        except Exception:
            converted = False

        # 2. Fallback: LibreOffice headless (if installed)
        if not converted:
            try:
                subprocess.run(
                    ["soffice", "--headless", "--convert-to", "pptx", "--outdir", tmp_dir, ppt_path],
                    check=True,
                    capture_output=True,
                    timeout=45,
                )
                lo_out = os.path.join(tmp_dir, "input.pptx")
                if os.path.exists(lo_out):
                    pptx_path = lo_out
                    converted = True
            except Exception:
                converted = False

        if not converted or not os.path.exists(pptx_path):
            raise ValueError(
                "Gagal membaca file .ppt lama. Pastikan Microsoft PowerPoint terpasang atau simpan ulang menjadi .pptx / .pdf."
            )

        with open(pptx_path, "rb") as f:
            pptx_bytes = f.read()
        return extract_from_pptx(pptx_bytes, output_dir, base_url, seen_hashes)
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def _extract_single(filename: str, file_bytes: bytes, output_dir: str, base_url: str, seen_hashes: set):
    ext = os.path.splitext(filename)[1].lower()
    if ext == ".pdf":
        return extract_from_pdf(file_bytes, output_dir, base_url, seen_hashes)
    if ext == ".pptx":
        return extract_from_pptx(file_bytes, output_dir, base_url, seen_hashes)
    if ext == ".ppt":
        return extract_from_ppt(file_bytes, output_dir, base_url, seen_hashes)
    if ext == ".docx":
        return extract_from_docx(file_bytes, output_dir, base_url, seen_hashes)
    if ext in (".png", ".jpg", ".jpeg"):
        return extract_from_image(filename, file_bytes, output_dir, base_url, seen_hashes)
    return None, None


def extract_document(filename: str, file_bytes: bytes, static_root: str, host_url: str):
    """
    Extract text and images from a single file (PDF, PPTX, DOCX, Image, or ZIP).
    """
    return extract_batch([(filename, file_bytes)], static_root, host_url)


def extract_batch(items: list[tuple[str, bytes]], static_root: str, host_url: str):
    """
    Extract text and deduplicated images from multiple files (e.g., folder upload or ZIP archive).
    """
    session_id = uuid.uuid4().hex[:10]
    output_dir = os.path.join(static_root, session_id)
    os.makedirs(output_dir, exist_ok=True)
    base_url = f"{host_url.rstrip('/')}/static/extracted_images/{session_id}"

    # Expand any .zip archives inside items
    expanded_items = []
    for fname, fbytes in items:
        ext = os.path.splitext(fname)[1].lower()
        if ext == ".zip":
            try:
                with zipfile.ZipFile(io.BytesIO(fbytes)) as zf:
                    for info in zf.infolist():
                        if info.is_dir():
                            continue
                        inner_name = os.path.basename(info.filename)
                        if not inner_name or inner_name.startswith("."):
                            continue
                        inner_ext = os.path.splitext(inner_name)[1].lower()
                        if inner_ext in (".pdf", ".pptx", ".ppt", ".docx", ".png", ".jpg", ".jpeg"):
                            expanded_items.append((inner_name, zf.read(info.filename)))
            except Exception as exc:
                raise ValueError(f"Gagal membuka file ZIP '{fname}': {exc}") from exc
        else:
            expanded_items.append((os.path.basename(fname), fbytes))

    all_pages = []
    all_images = []
    seen_hashes = set()
    processed_files = []
    page_offset = 0

    for fname, fbytes in expanded_items:
        pages, images = _extract_single(fname, fbytes, output_dir, base_url, seen_hashes)
        if pages is None:
            continue
        processed_files.append(fname)

        for p in pages:
            p_copy = dict(p)
            p_copy["source_file"] = fname
            p_copy["page"] = page_offset + p["page"]
            if p_copy.get("text"):
                p_copy["text"] = f"[File: {fname}]\n{p_copy['text']}"
            all_pages.append(p_copy)

        # Exclude images from boilerplate pages (like TOC/cover) if possible
        boilerplate_pages = {p["page"] for p in pages if p.get("is_boilerplate")}
        for img in images:
            if img["page"] in boilerplate_pages:
                continue
            img_copy = dict(img)
            img_copy["source_file"] = fname
            img_copy["page"] = page_offset + img["page"]
            img_copy["id"] = f"IMG_{len(all_images) + 1}"
            all_images.append(img_copy)

        page_offset += len(pages)

    if not processed_files:
        raise ValueError("Tidak ada file materi yang didukung (gunakan PDF, PPTX, DOCX, Gambar, atau ZIP/Folder).")

    display_name = processed_files[0] if len(processed_files) == 1 else f"Folder ({len(processed_files)} file materi)"
    return {
        "session_id": session_id,
        "filename": display_name,
        "files": processed_files,
        "total_pages": len(all_pages),
        "pages": all_pages,
        "images": all_images,
    }
