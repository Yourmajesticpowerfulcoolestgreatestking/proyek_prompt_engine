import json
import os
import sqlite3
import uuid
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "eduquiz.db")


def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS published_quizzes (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                source_file TEXT NOT NULL,
                total_questions INTEGER NOT NULL,
                grade_level TEXT NOT NULL DEFAULT 'Mahasiswa',
                subject TEXT NOT NULL DEFAULT 'Umum',
                quiz_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        # Safe migration for existing DBs
        cols = {row[1] for row in conn.execute("PRAGMA table_info(published_quizzes)").fetchall()}
        if "grade_level" not in cols:
            conn.execute("ALTER TABLE published_quizzes ADD COLUMN grade_level TEXT NOT NULL DEFAULT 'Mahasiswa'")
        if "subject" not in cols:
            conn.execute("ALTER TABLE published_quizzes ADD COLUMN subject TEXT NOT NULL DEFAULT 'Umum'")
        conn.commit()
    seed_sample_quizzes()


def seed_sample_quizzes():
    """Populate initial sample quizzes with varied settings if the database is empty."""
    with sqlite3.connect(DB_PATH) as conn:
        count = conn.execute("SELECT COUNT(*) FROM published_quizzes").fetchone()[0]
        if count > 0:
            return

        samples = [
            (
                "demo-net-01",
                "Arsitektur & Topologi Jaringan Komputer",
                "contoh_materi_jaringan_komputer.pdf",
                4,
                {
                    "judul_materi": "Arsitektur & Topologi Jaringan Komputer",
                    "sumber_file": "contoh_materi_jaringan_komputer.pdf",
                    "total_soal": 4,
                    "daftar_soal": [
                        {
                            "no": 1,
                            "tipe": "pilihan_ganda",
                            "pertanyaan": "Perhatikan diagram topologi jaringan di bawah ini. Jika kabel antara PC 1 dan perangkat pusat terputus, apa yang terjadi pada jaringan tersebut?",
                            "image_url": "/static/sample_images/topologi_star.png",
                            "sumber_halaman": 1,
                            "opsi": {
                                "A": "Seluruh komputer di jaringan ikut mati total",
                                "B": "Hanya PC 1 yang terputus, sedangkan PC 2, PC 3, dan PC 4 tetap berkomunikasi normal",
                                "C": "PC 1 otomatis terhubung ke PC 2 secara langsung",
                                "D": "Switch akan menghapus alamat IP seluruh perangkat"
                            },
                            "kunci_jawaban": "B",
                            "pembahasan": "Pada topologi Star, setiap klien terhubung ke Switch pusat secara terpisah sehingga putusnya satu kabel hanya memengaruhi satu node."
                        },
                        {
                            "no": 2,
                            "tipe": "pilihan_ganda",
                            "pertanyaan": "Berdasarkan alur komunikasi pada gambar berikut, perangkat manakah yang bekerja di Layer 3 (Network Layer) untuk menghubungkan LAN ke Internet?",
                            "image_url": "/static/sample_images/alur_switch_router.png",
                            "sumber_halaman": 2,
                            "opsi": {
                                "A": "Hub",
                                "B": "Switch",
                                "C": "Router",
                                "D": "Repeater"
                            },
                            "kunci_jawaban": "C",
                            "pembahasan": "Router bekerja di Layer 3 menggunakan IP Address untuk merutekan paket antar jaringan yang berbeda."
                        },
                        {
                            "no": 3,
                            "tipe": "pilihan_ganda",
                            "pertanyaan": "Apa fungsi utama Switch pada jaringan lokal (LAN)?",
                            "image_url": None,
                            "sumber_halaman": 2,
                            "opsi": {
                                "A": "Menyiarkan sinyal ke seluruh port tanpa memeriksa alamat",
                                "B": "Meneruskan frame data ke port tujuan spesifik berdasarkan MAC Address",
                                "C": "Menerjemahkan nama domain menjadi alamat IP",
                                "D": "Mengenkripsi seluruh lalu lintas internet"
                            },
                            "kunci_jawaban": "B",
                            "pembahasan": "Switch bekerja pada Layer 2 dan meneruskan frame berdasarkan MAC Address tujuan."
                        },
                        {
                            "no": 4,
                            "tipe": "pilihan_ganda",
                            "pertanyaan": "Cakupan jaringan yang menghubungkan beberapa gedung dalam satu kawasan kampus atau kantor disebut...",
                            "image_url": None,
                            "sumber_halaman": 1,
                            "opsi": {
                                "A": "LAN (Local Area Network)",
                                "B": "WAN (Wide Area Network)",
                                "C": "PAN (Personal Area Network)",
                                "D": "VPN (Virtual Private Network)"
                            },
                            "kunci_jawaban": "A",
                            "pembahasan": "LAN mencakup area geografis terbatas seperti satu ruangan, gedung, atau kompleks kampus."
                        }
                    ]
                },
                "2026-12-14 09:00",
            ),
            (
                "demo-tcp-02",
                "Protokol Transport: TCP vs UDP",
                "modul_transport_layer.pdf",
                3,
                {
                    "judul_materi": "Protokol Transport: TCP vs UDP",
                    "sumber_file": "modul_transport_layer.pdf",
                    "total_soal": 3,
                    "daftar_soal": [
                        {
                            "no": 1,
                            "tipe": "benar_salah",
                            "pertanyaan": "Berdasarkan diagram di bawah ini, protokol TCP membangun koneksi melalui tiga tahap pertukaran pesan (SYN, SYN-ACK, ACK) sebelum data dikirim.",
                            "image_url": "/static/sample_images/tcp_handshake.png",
                            "sumber_halaman": 3,
                            "opsi": {"Benar": "Benar", "Salah": "Salah"},
                            "kunci_jawaban": "Benar",
                            "pembahasan": "Proses tersebut disebut TCP Three-Way Handshake untuk menjamin koneksi reliable."
                        },
                        {
                            "no": 2,
                            "tipe": "benar_salah",
                            "pertanyaan": "Protokol UDP melakukan proses Three-Way Handshake terlebih dahulu sebelum mengirimkan paket suara atau video.",
                            "image_url": None,
                            "sumber_halaman": 3,
                            "opsi": {"Benar": "Benar", "Salah": "Salah"},
                            "kunci_jawaban": "Salah",
                            "pembahasan": "UDP bersifat connectionless sehingga langsung mengirim paket tanpa handshake demi latensi rendah."
                        },
                        {
                            "no": 3,
                            "tipe": "benar_salah",
                            "pertanyaan": "TCP lebih cocok digunakan untuk transfer file dan pengiriman email dibandingkan UDP karena menjamin keutuhan dan urutan data.",
                            "image_url": None,
                            "sumber_halaman": 3,
                            "opsi": {"Benar": "Benar", "Salah": "Salah"},
                            "kunci_jawaban": "Benar",
                            "pembahasan": "TCP menjamin seluruh segmen data sampai secara utuh dan berurutan."
                        }
                    ]
                },
                "2026-12-14 09:15",
            ),
            (
                "demo-mix-03",
                "Pengalamatan IPv4, NAT & Sistem DNS",
                "slide_pertemuan_4.pptx",
                3,
                {
                    "judul_materi": "Pengalamatan IPv4, NAT & Sistem DNS",
                    "sumber_file": "slide_pertemuan_4.pptx",
                    "total_soal": 3,
                    "daftar_soal": [
                        {
                            "no": 1,
                            "tipe": "pilihan_ganda",
                            "pertanyaan": "Manakah layanan yang bertugas menerjemahkan nama domain seperti www.kampus.ac.id menjadi alamat IP numerik?",
                            "image_url": None,
                            "sumber_halaman": 4,
                            "opsi": {
                                "A": "DHCP",
                                "B": "DNS",
                                "C": "NAT",
                                "D": "ARP"
                            },
                            "kunci_jawaban": "B",
                            "pembahasan": "DNS (Domain Name System) memetakan nama domain ke alamat IP."
                        },
                        {
                            "no": 2,
                            "tipe": "benar_salah",
                            "pertanyaan": "Alamat IP Privat seperti 192.168.1.10 dapat mengakses internet publik secara langsung tanpa melalui mekanisme NAT pada Router.",
                            "image_url": None,
                            "sumber_halaman": 4,
                            "opsi": {"Benar": "Benar", "Salah": "Salah"},
                            "kunci_jawaban": "Salah",
                            "pembahasan": "IP Privat memerlukan NAT (Network Address Translation) pada Router agar dapat berkomunikasi dengan internet publik."
                        },
                        {
                            "no": 3,
                            "tipe": "esai",
                            "pertanyaan": "Jelaskan secara singkat perbedaan antara Network ID dan Host ID pada alamat IPv4!",
                            "image_url": None,
                            "sumber_halaman": 4,
                            "opsi": None,
                            "kunci_jawaban": "Network ID mengidentifikasi alamat jaringan tempat perangkat berada, sedangkan Host ID mengidentifikasi perangkat spesifik di dalam jaringan tersebut.",
                            "pembahasan": "Pembagian Network ID dan Host ID ditentukan oleh Subnet Mask."
                        }
                    ]
                },
                "2026-12-14 09:30",
            ),
            (
                "demo-imgopt-04",
                "Identifikasi Diagram Perangkat Jaringan",
                "rangkuman_diagram_lan.pdf",
                2,
                {
                    "judul_materi": "Identifikasi Diagram Perangkat Jaringan",
                    "sumber_file": "rangkuman_diagram_lan.pdf",
                    "total_soal": 2,
                    "daftar_soal": [
                        {
                            "no": 1,
                            "tipe": "pilihan_ganda",
                            "pertanyaan": "Manakah diagram yang menunjukkan proses pembentukan sesi koneksi TCP (Three-Way Handshake)?",
                            "image_url": None,
                            "sumber_halaman": 3,
                            "opsi": {
                                "A": {"teks": "Diagram A", "image_url": "/static/sample_images/topologi_star.png"},
                                "B": {"teks": "Diagram B", "image_url": "/static/sample_images/alur_switch_router.png"},
                                "C": {"teks": "Diagram C", "image_url": "/static/sample_images/tcp_handshake.png"},
                                "D": {"teks": "Diagram D", "image_url": "/static/sample_images/topologi_star.png"}
                            },
                            "kunci_jawaban": "C",
                            "pembahasan": "Diagram C memperlihatkan pertukaran SYN, SYN-ACK, dan ACK antara Client dan Server."
                        },
                        {
                            "no": 2,
                            "tipe": "pilihan_ganda",
                            "pertanyaan": "Manakah gambar yang menunjukkan alur paket dari jaringan lokal melewati Switch dan Router menuju Internet?",
                            "image_url": None,
                            "sumber_halaman": 2,
                            "opsi": {
                                "A": {"teks": "Diagram A", "image_url": "/static/sample_images/alur_switch_router.png"},
                                "B": {"teks": "Diagram B", "image_url": "/static/sample_images/tcp_handshake.png"},
                                "C": {"teks": "Diagram C", "image_url": "/static/sample_images/topologi_star.png"},
                                "D": {"teks": "Diagram D", "image_url": "/static/sample_images/tcp_handshake.png"}
                            },
                            "kunci_jawaban": "A",
                            "pembahasan": "Diagram A menggambarkan rute paket LAN -> Switch -> Router -> Internet."
                        }
                    ]
                },
                "2026-12-14 09:45",
            ),
        ]

        meta_map = {
            "demo-net-01": ("Mahasiswa", "Jaringan Komputer", "Menguji pemahaman mengenai topologi jaringan dasar (Star), fungsi Switch pada Layer 2, dan peran Router pada Layer 3 Model OSI.", "Sedang"),
            "demo-tcp-02": ("Mahasiswa", "Jaringan Komputer", "Latihan konsep protokol Transport Layer yang membandingkan keandalan koneksi TCP (Three-Way Handshake) dan kecepatan UDP.", "Mudah"),
            "demo-mix-03": ("Mahasiswa", "Jaringan Komputer", "Kuis campuran seputar pengalamatan IPv4, pembagian Network/Host ID, fungsi NAT pada Router, dan resolusi nama domain DNS.", "Sulit (Analisis)"),
            "demo-imgopt-04": ("Mahasiswa", "Cloud Computing", "Evaluasi visual untuk mengenali arsitektur jaringan dan alur komunikasi paket melalui pilihan jawaban bergambar.", "Sedang"),
        }
        for qid, title, src, total, quiz_obj, created in samples:
            grade, subj, desc, diff = meta_map.get(qid, ("Mahasiswa", "Umum", "", "Sedang"))
            quiz_obj["jenjang_kelas"] = grade
            quiz_obj["mata_pelajaran"] = subj
            quiz_obj["deskripsi"] = desc
            quiz_obj["tingkat_kesulitan"] = diff
            conn.execute(
                """
                INSERT INTO published_quizzes (id, title, source_file, total_questions, grade_level, subject, quiz_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (qid, title, src, total, grade, subj, json.dumps(quiz_obj, ensure_ascii=False), created),
            )
        conn.commit()


def save_published_quiz(quiz: dict) -> str:
    init_db()
    quiz_id = uuid.uuid4().hex[:8]
    title = quiz.get("judul_materi", "Kuis Tanpa Judul")
    source_file = quiz.get("sumber_file", "-")
    total_questions = len(quiz.get("daftar_soal", []))
    grade_level = quiz.get("jenjang_kelas") or "Umum"
    subject = quiz.get("mata_pelajaran") or "Umum"
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M")

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            INSERT INTO published_quizzes (id, title, source_file, total_questions, grade_level, subject, quiz_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (quiz_id, title, source_file, total_questions, grade_level, subject, json.dumps(quiz, ensure_ascii=False), created_at),
        )
        conn.commit()
    return quiz_id


def get_published_quiz(quiz_id: str):
    init_db()
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            "SELECT * FROM published_quizzes WHERE id = ?", (quiz_id,)
        ).fetchone()
        if not row:
            return None
        return {
            "id": row["id"],
            "title": row["title"],
            "source_file": row["source_file"],
            "total_questions": row["total_questions"],
            "quiz": json.loads(row["quiz_json"]),
            "created_at": row["created_at"],
        }


def list_published_quizzes(limit: int = 50):
    init_db()
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """
            SELECT id, title, source_file, total_questions, grade_level, subject, quiz_json, created_at
            FROM published_quizzes
            ORDER BY created_at DESC, rowid DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

        result = []
        for r in rows:
            quiz_data = json.loads(r["quiz_json"])
            soals = quiz_data.get("daftar_soal", [])
            types = sorted({s.get("tipe", "pilihan_ganda") for s in soals})
            has_images = any(
                bool(s.get("image_url"))
                or (isinstance(s.get("opsi"), dict) and any(isinstance(v, dict) and v.get("image_url") for v in s["opsi"].values()))
                for s in soals
            )
            if len(types) > 1:
                type_label = "Campuran"
            elif types == ["benar_salah"]:
                type_label = "Benar / Salah"
            elif types == ["esai"]:
                type_label = "Esai"
            else:
                type_label = "Pilihan Ganda"

            result.append({
                "id": r["id"],
                "title": r["title"],
                "source_file": r["source_file"],
                "total_questions": r["total_questions"],
                "grade_level": r["grade_level"] or quiz_data.get("jenjang_kelas", "Mahasiswa"),
                "subject": r["subject"] or quiz_data.get("mata_pelajaran", "Umum"),
                "created_at": r["created_at"],
                "type_label": type_label,
                "has_images": has_images,
            })
        return result


def delete_published_quiz(quiz_id: str) -> bool:
    init_db()
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute("DELETE FROM published_quizzes WHERE id = ?", (quiz_id,))
        conn.commit()
        return cur.rowcount > 0
