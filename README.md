# EduQuiz-Doc

Aplikasi web pembuat kuis otomatis berbasis **Prompt Engineering & AI Vision** dari dokumen materi kuliah (**PDF**, **PDF Scan**, **PPTX**, **DOCX**, **Gambar**, **ZIP**, atau **1 Folder Materi**).

## Fitur Utama
- **Multi-Format & PDF Scan:** Membaca PDF teks, PDF hasil scan (via AI Vision), PowerPoint (`.pptx`), Word (`.docx`), gambar langsung, ZIP, maupun batch 1 folder.
- **Ekstraksi Gambar ke URL:** Mengambil diagram/ilustrasi dari materi (dengan deduplikasi MD5) dan menyematkannya sebagai URL pada soal maupun opsi jawaban (A–D).
- **Tipe Soal Lengkap:** Pilihan Ganda, Benar/Salah, Esai Singkat, dan Campuran.
- **Validasi Otomatis:** Anti-duplikat soal/opsi, verifikasi URL gambar, normalisasi kunci jawaban, serta filter halaman non-materi (Daftar Isi/Sampul).
- **Publish & Ekspor Multi-Format:** Publikasi link kuis interaktif untuk umum (`/quiz/<id>` & `/kuis-publik`), serta unduh **HTML Interaktif (.html)**, **Word (.docx)**, **PDF (.pdf)**, **CSV**, dan **JSON**.

## Cara Menjalankan Lokal
```bash
pip install -r requirements.txt
# Buat file .env berisi: GEMINI_API_KEY=your_api_key_here
python app.py
```

## Deploy (Render / Railway)
- Start command: `gunicorn app:app --bind 0.0.0.0:$PORT --timeout 120` (sudah tersedia di `Procfile`).
- Tambahkan Environment Variable `GEMINI_API_KEY` pada dashboard hosting.
