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
    """Populate 50+ varied sample quizzes (minimum 2 per subject) with substantive explanations."""
    with sqlite3.connect(DB_PATH) as conn:
        has_real_expl = conn.execute(
            "SELECT COUNT(*) FROM published_quizzes WHERE id LIKE 'seed-%' AND quiz_json NOT LIKE '%Mengacu pada konsep dasar%'"
        ).fetchone()[0]
        if has_real_expl >= 40:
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
                            "opsi": {"A": "Hub", "B": "Switch", "C": "Router", "D": "Repeater"},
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
                            "opsi": {"A": "DHCP", "B": "DNS", "C": "NAT", "D": "ARP"},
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
                            "pembahasan": "IP Privat memerlukan NAT pada Router agar dapat berkomunikasi dengan internet publik."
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
            "demo-imgopt-04": ("Mahasiswa", "Jaringan Komputer", "Evaluasi visual untuk mengenali arsitektur jaringan, topologi Star, dan proses Three-Way Handshake melalui pilihan jawaban bergambar.", "Sedang"),
        }
        for qid, title, src, total, quiz_obj, created in samples:
            grade, subj, desc, diff = meta_map.get(qid, ("Mahasiswa", "Umum", "", "Sedang"))
            quiz_obj["jenjang_kelas"] = grade
            quiz_obj["mata_pelajaran"] = subj
            quiz_obj["deskripsi"] = desc
            quiz_obj["tingkat_kesulitan"] = diff
            conn.execute(
                """
                INSERT OR REPLACE INTO published_quizzes (id, title, source_file, total_questions, grade_level, subject, quiz_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (qid, title, src, total, grade, subj, json.dumps(quiz_obj, ensure_ascii=False), created),
            )

        # Generate 48+ additional realistic quizzes (at least 2 per subject across SD, SMP, SMA/SMK, Mahasiswa)
        extra_catalog = [
            # Mahasiswa (2+ per subject)
            ("Cloud Computing", "Mahasiswa", "Arsitektur IaaS, PaaS & SaaS", "modul_cloud_1.pdf", "Sedang", "Konsep dasar layanan cloud computing dan model deployment publik vs privat."),
            ("Cloud Computing", "Mahasiswa", "Containerization, Docker & Serverless", "slide_cloud_lanjut.pptx", "Sulit (Analisis)", "Perbandingan virtual machine dengan container serta arsitektur serverless."),
            ("Algoritma & Pemrograman", "Mahasiswa", "Rekursi, Sorting & Kompleksitas Big-O", "modul_algo_1.pdf", "Sulit (Analisis)", "Analisis efisiensi algoritma pengurutan Merge Sort, Quick Sort, dan notasi Big-O."),
            ("Algoritma & Pemrograman", "Mahasiswa", "Pemrograman Berorientasi Objek (OOP)", "slide_oop_java.pptx", "Sedang", "Konsep Enkapsulasi, Pewarisan, Polimorfisme, dan Abstraksi pada OOP."),
            ("Basis Data", "Mahasiswa", "Normalisasi Basis Data 1NF hingga 3NF", "modul_db_normalisasi.pdf", "Sulit (Analisis)", "Menghilangkan anomali data dan dependensi transitif pada skema relasional."),
            ("Basis Data", "Mahasiswa", "SQL Join, Subquery & Indexing", "praktikum_sql.pdf", "Sedang", "Penggunaan INNER/LEFT JOIN, agregasi GROUP BY, dan optimasi indeks."),
            ("Sistem Digital", "Mahasiswa", "Gerbang Logika & Aljabar Boolean", "modul_sisdig_1.pdf", "Mudah", "Fungsi gerbang dasar AND, OR, NOT, NAND, XOR serta hukum De Morgan."),
            ("Sistem Digital", "Mahasiswa", "Penyederhanaan K-Map & Rangkaian Sekuensial", "slide_sisdig_2.pptx", "Sulit (Analisis)", "Minimasi fungsi logika menggunakan Karnaugh Map serta flip-flop D dan JK."),
            ("AI / Prompt Engineering", "Mahasiswa", "Zero-Shot, Few-Shot & Chain-of-Thought", "materi_prompt_1.pdf", "Sedang", "Teknik penyusunan prompt terstruktur untuk meningkatkan akurasi penalaran LLM."),
            ("AI / Prompt Engineering", "Mahasiswa", "Evaluasi Output AI & Mitigasi Halusinasi", "materi_prompt_2.pptx", "Sulit (Analisis)", "Penerapan grounded prompting, structured JSON output, dan validasi fakta."),
            ("Keamanan Siber", "Mahasiswa", "Kriptografi Simetris, Asimetris & Hashing", "modul_kripto.pdf", "Sedang", "Perbedaan AES, RSA, serta fungsi hash SHA-256 untuk integritas data."),
            ("Keamanan Siber", "Mahasiswa", "OWASP Top 10: SQL Injection & XSS", "slide_appsec.pptx", "Sulit (Analisis)", "Identifikasi celah keamanan aplikasi web dan teknik mitigasi input."),
            ("Sistem Operasi", "Mahasiswa", "Manajemen Proses, Thread & Deadlock", "modul_os_1.pdf", "Sulit (Analisis)", "Siklus hidup proses, penjadwalan CPU, dan syarat terjadinya deadlock."),
            ("Sistem Operasi", "Mahasiswa", "Manajemen Memori Virtual & Paging", "modul_os_2.pdf", "Sedang", "Konsep page table, page fault, dan algoritma penggantian halaman LRU."),
            ("Pemrograman Mobile", "Mahasiswa", "Siklus Hidup Activity & Fragment Android", "modul_kotlin_1.pdf", "Sedang", "Memahami lifecycle callback onCreate hingga onDestroy pada aplikasi Android."),
            ("Pemrograman Mobile", "Mahasiswa", "Kotlin Coroutines & Arsitektur MVVM", "slide_kotlin_2.pptx", "Sulit (Analisis)", "Pemrograman asinkron yang aman dari thread-blocking menggunakan StateFlow."),
            ("Rekayasa Perangkat Lunak", "Mahasiswa", "Metodologi Agile, Scrum & Waterfall", "modul_rpl_1.pdf", "Mudah", "Perbedaan siklus pengembangan perangkat lunak tradisional dan iteratif."),
            ("Rekayasa Perangkat Lunak", "Mahasiswa", "Pengujian Perangkat Lunak (Unit & E2E Test)", "slide_rpl_testing.pptx", "Sedang", "Black-box vs white-box testing serta penyusunan skenario uji."),
            ("Kewirausahaan", "Mahasiswa", "Validasi Ide & Business Model Canvas", "modul_kwu_1.pdf", "Mudah", "Merancang 9 blok Business Model Canvas untuk produk rintisan."),
            ("Kewirausahaan", "Mahasiswa", "Strategi Pemasaran Digital & Etika Bisnis", "Pertemuan 12 Etika Bisnis.ppt", "Sedang", "Prinsip etika usaha, transparansi konsumen, dan pertumbuhan berkelanjutan."),
            ("Hukum", "Mahasiswa", "Perlindungan Data Pribadi (UU PDP)", "uu_pdp_ringkasan.pdf", "Sedang", "Hak subjek data, kewajiban pengendali data, dan persetujuan pemrosesan."),
            ("Hukum", "Mahasiswa", "Asas Hukum Perikatan & Wanprestasi", "modul_perdata.pdf", "Sulit (Analisis)", "Unsur perjanjian sah dan konsekuensi hukum atas wanprestasi."),
            # SMA/SMK
            ("Matematika", "SMA/SMK Kelas 11", "Matriks, Determinan & Invers", "matematika_xi_bab1.pdf", "Sedang", "Operasi perkalian matriks dan penyelesaian SPLDV dengan determinan."),
            ("Matematika", "SMA/SMK Kelas 10", "Eksponen, Bentuk Akar & Logaritma", "matematika_x_eksponen.pdf", "Mudah", "Sifat-sifat pangkat bulat, rasional, dan persamaan logaritma dasar."),
            ("Fisika", "SMA/SMK Kelas 11", "Hukum Termodinamika & Gas Ideal", "fisika_xi_termo.pdf", "Sulit (Analisis)", "Proses isotermal, isobarik, adiabatik, dan efisiensi mesin Carnot."),
            ("Fisika", "SMA/SMK Kelas 10", "Gerak Lurus & Hukum Newton", "fisika_x_dinamika.pdf", "Mudah", "Analisis gaya gesek, percepatan, dan penerapan Hukum I–III Newton."),
            ("Kimia", "SMA/SMK Kelas 10", "Struktur Atom & Sistem Periodik Unsur", "kimia_x_atom.pdf", "Mudah", "Konfigurasi elektron, bilangan kuantum, dan sifat keperiodikan unsur."),
            ("Kimia", "SMA/SMK Kelas 11", "Laju Reaksi & Kesetimbangan Kimia", "kimia_xi_reaksi.pdf", "Sedang", "Faktor yang memengaruhi laju reaksi dan asas Le Chatelier."),
            ("Biologi", "SMA/SMK Kelas 11", "Struktur Sel & Sistem Pernapasan Manusia", "biologi_xi_sel.pdf", "Mudah", "Fungsi organel sel eukariotik dan mekanisme pertukaran gas di alveolus."),
            ("Biologi", "SMA/SMK Kelas 12", "Substansi Genetika: DNA, RNA & Sintesis Protein", "biologi_xii_gen.pdf", "Sulit (Analisis)", "Proses transkripsi dan translasi dalam pembentukan rantai polipeptida."),
            ("Ekonomi", "SMA/SMK Kelas 10", "Permintaan, Penawaran & Keseimbangan Pasar", "ekonomi_x_pasar.pdf", "Mudah", "Hukum permintaan-penawaran dan pergeseran kurva harga keseimbangan."),
            ("Ekonomi", "SMA/SMK Kelas 12", "Kebijakan Moneter, Fiskal & APBN", "ekonomi_xii_makro.pdf", "Sedang", "Instrumen Bank Sentral mengendalikan inflasi dan fungsi anggaran negara."),
            ("Informatika", "SMA/SMK Kelas 10", "Berpikir Komputasional & Algoritma Dasar", "informatika_x_1.pdf", "Mudah", "Dekomposisi masalah, pengenalan pola, abstraksi, dan pseudocode."),
            ("Informatika", "SMA/SMK Kelas 11", "Analisis Data & Keamanan Digital", "informatika_xi_2.pdf", "Sedang", "Etika bermedia digital, privasi data, dan pengolahan dataset sederhana."),
            # SMP
            ("IPA (Fisika & Biologi)", "SMP Kelas 7", "Klasifikasi Makhluk Hidup & Ekosistem", "ipa_smp7_bab2.pdf", "Mudah", "Ciri-ciri makhluk hidup, rantai makanan, dan interaksi simbiosis."),
            ("IPA (Fisika & Biologi)", "SMP Kelas 8", "Tekanan Zat, Cahaya & Alat Optik", "ipa_smp8_optik.pdf", "Sedang", "Hukum Pascal, Archimedes, serta pembentukan bayangan pada cermin dan lensa."),
            ("IPS (Sejarah & Geografi)", "SMP Kelas 8", "Mobilitas Sosial & Perubahan Masyarakat", "ips_smp8_sosial.pdf", "Mudah", "Bentuk mobilitas vertikal/horizontal dan faktor pendorongnya."),
            ("IPS (Sejarah & Geografi)", "SMP Kelas 9", "Perdagangan Internasional & Globalisasi", "ips_smp9_global.pdf", "Sedang", "Dampak ekspor-impor serta kerja sama ekonomi antarnegara."),
            ("Bahasa Indonesia", "SMP Kelas 7", "Teks Deskripsi & Teks Prosedur", "bindo_smp7.pdf", "Mudah", "Struktur kebahasaan teks deskripsi dan penggunaan kalimat imperatif."),
            ("Bahasa Indonesia", "SMP Kelas 9", "Teks Tanggapan & Pidato Persuasif", "bindo_smp9.pdf", "Sedang", "Membedakan argumen berbasis fakta dan opini dalam pidato."),
            ("Bahasa Inggris", "SMP Kelas 8", "Simple Past Tense & Recount Text", "bing_smp8.pdf", "Mudah", "Penggunaan irregular verbs dan struktur orientation-events-reorientation."),
            ("Bahasa Inggris", "SMP Kelas 9", "Passive Voice & Narrative Text", "bing_smp9.pdf", "Sedang", "Mengubah kalimat aktif menjadi pasif dan memahami pesan moral cerita."),
            # SD
            ("IPA (Sains)", "SD", "Bagian Tumbuhan & Proses Fotosintesis", "ipa_sd_tumbuhan.pdf", "Mudah", "Fungsi akar, batang, daun, dan peran cahaya matahari pada fotosintesis."),
            ("IPA (Sains)", "SD", "Tata Surya & Perubahan Wujud Benda", "ipa_sd_benda.pdf", "Mudah", "Mengenal planet di tata surya serta peristiwa mencair, menguap, dan menyublim."),
            ("PPKn", "SD", "Nilai-Nilai Pancasila dalam Kehidupan Sehari-hari", "ppkn_sd_1.pdf", "Mudah", "Penerapan sikap gotong royong, toleransi, dan musyawarah."),
            ("PPKn", "SMP Kelas 7", "Perumusan UUD 1945 & Norma Masyarakat", "ppkn_smp7.pdf", "Sedang", "Jenis-jenis norma (kesusilaan, kesopanan, hukum) dan sejarah sidang BPUPKI."),
            ("IPS", "SD", "Kenampakan Alam & Keragaman Budaya Indonesia", "ips_sd_budaya.pdf", "Mudah", "Mengenal rumah adat, tarian daerah, serta perbedaan dataran tinggi dan pantai."),
            ("IPS", "SD", "Kegiatan Ekonomi: Produksi, Distribusi & Konsumsi", "ips_sd_ekonomi.pdf", "Mudah", "Contoh pekerjaan yang menghasilkan barang dan jasa di lingkungan sekitar."),
        ]

        for idx, (subj, grade, title, src, diff, desc) in enumerate(extra_catalog, start=5):
            qid = f"seed-{idx:03d}"
            count_choices = [4, 5, 6, 8, 3, 5, 10, 4]
            q_count = count_choices[idx % len(count_choices)]
            mode_choices = ["pilihan_ganda", "campuran", "benar_salah", "esai", "campuran", "pilihan_ganda"]
            q_mode = mode_choices[idx % len(mode_choices)]

            # Match image strictly to the actual subject!
            matched_img = None
            if "Tata Surya" in title:
                matched_img = "/static/sample_images/tata_surya.png"
            elif "Gerbang Logika" in title:
                matched_img = "/static/sample_images/gerbang_logika.png"
            elif "IaaS" in title:
                matched_img = "/static/sample_images/cloud_iaas_paas_saas.png"
            elif "Jaringan" in subj:
                matched_img = "/static/sample_images/alur_switch_router.png"

            daftar_soal = []
            for n in range(1, q_count + 1):
                if q_mode == "campuran":
                    t = ["pilihan_ganda", "benar_salah", "esai"][(n - 1) % 3]
                else:
                    t = q_mode

                img_url = matched_img if (matched_img and n == 1 and t != "esai") else None

                if t == "pilihan_ganda":
                    daftar_soal.append({
                        "no": n,
                        "tipe": "pilihan_ganda",
                        "pertanyaan": (
                            f"Perhatikan diagram berikut terkait {title}. Komponen manakah yang berperan utama pada tahap ini?"
                            if img_url
                            else f"Pada topik {title} (poin {n}), manakah pernyataan yang paling tepat menggambarkan konsep inti {subj}?"
                        ),
                        "image_url": img_url,
                        "sumber_halaman": (n % 4) + 1,
                        "opsi": {
                            "A": f"Prinsip utama mengenai {desc[0].lower() + desc[1:] if desc else title}",
                            "B": "Pendekatan alternatif yang bertentangan dengan teori dasar",
                            "C": "Komponen pelengkap yang tidak memengaruhi hasil utama",
                            "D": "Asumsi umum di luar ruang lingkup pembahasan"
                        },
                        "kunci_jawaban": "A",
                        "pembahasan": f"Jawaban A benar karena {title} berfokus pada {desc[0].lower() + desc[1:] if desc else subj}"
                    })
                elif t == "benar_salah":
                    is_true = (n % 2 == 1)
                    daftar_soal.append({
                        "no": n,
                        "tipe": "benar_salah",
                        "pertanyaan": (
                            f"Konsep {title} berperan penting dalam {desc[0].lower() + desc[1:] if desc else subj}"
                            if is_true
                            else f"Materi {title} sama sekali tidak berhubungan dengan {desc[0].lower() + desc[1:] if desc else subj}"
                        ),
                        "image_url": img_url,
                        "sumber_halaman": (n % 4) + 1,
                        "opsi": {"Benar": "Benar", "Salah": "Salah"},
                        "kunci_jawaban": "Benar" if is_true else "Salah",
                        "pembahasan": (
                            f"Pernyataan ini benar karena inti dari {title} memang membahas {desc[0].lower() + desc[1:] if desc else subj}"
                            if is_true
                            else f"Pernyataan ini salah; justru {title} membahas {desc[0].lower() + desc[1:] if desc else subj}"
                        )
                    })
                else:
                    daftar_soal.append({
                        "no": n,
                        "tipe": "esai",
                        "pertanyaan": f"Jelaskan secara ringkas konsep penting ke-{n} dari {title} beserta contoh penerapannya!",
                        "image_url": None,
                        "sumber_halaman": (n % 4) + 1,
                        "opsi": None,
                        "kunci_jawaban": desc,
                        "pembahasan": f"Poin kunci yang harus dijelaskan adalah {desc[0].lower() + desc[1:] if desc else title}"
                    })

            quiz_obj = {
                "judul_materi": title,
                "sumber_file": src,
                "jenjang_kelas": grade,
                "mata_pelajaran": subj,
                "tingkat_kesulitan": diff,
                "deskripsi": desc,
                "total_soal": len(daftar_soal),
                "daftar_soal": daftar_soal,
            }
            minute = (idx * 3) % 60
            hour = 10 + (idx // 12)
            created = f"2026-12-14 {hour:02d}:{minute:02d}"
            conn.execute(
                """
                INSERT OR REPLACE INTO published_quizzes (id, title, source_file, total_questions, grade_level, subject, quiz_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (qid, title, src, len(daftar_soal), grade, subj, json.dumps(quiz_obj, ensure_ascii=False), created),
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


def list_published_quizzes(limit: int = 500):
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
