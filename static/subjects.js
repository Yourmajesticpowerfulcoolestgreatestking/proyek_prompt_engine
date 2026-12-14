const SUBJECTS_BY_GRADE = {
  "SD": [
    "Umum",
    "Matematika",
    "IPA (Sains)",
    "IPS",
    "Bahasa Indonesia",
    "Bahasa Inggris",
    "PPKn",
    "Seni Budaya",
    "Informatika Dasar"
  ],
  "SMP Kelas 7": [
    "Umum",
    "Matematika",
    "IPA (Fisika & Biologi)",
    "IPS (Sejarah & Geografi)",
    "Bahasa Indonesia",
    "Bahasa Inggris",
    "PPKn",
    "Informatika",
    "Seni Budaya",
    "Prakarya"
  ],
  "SMP Kelas 8": [
    "Umum",
    "Matematika",
    "IPA (Fisika & Biologi)",
    "IPS (Sejarah & Geografi)",
    "Bahasa Indonesia",
    "Bahasa Inggris",
    "PPKn",
    "Informatika",
    "Seni Budaya",
    "Prakarya"
  ],
  "SMP Kelas 9": [
    "Umum",
    "Matematika",
    "IPA (Fisika & Biologi)",
    "IPS (Sejarah & Geografi)",
    "Bahasa Indonesia",
    "Bahasa Inggris",
    "PPKn",
    "Informatika",
    "Seni Budaya",
    "Prakarya"
  ],
  "SMA/SMK Kelas 10": [
    "Umum",
    "Matematika",
    "Fisika",
    "Kimia",
    "Biologi",
    "Ekonomi",
    "Geografi",
    "Sejarah",
    "Sosiologi",
    "Bahasa Indonesia",
    "Bahasa Inggris",
    "Informatika / Pemrograman",
    "Jaringan Dasar (TKJ)",
    "Sistem Digital"
  ],
  "SMA/SMK Kelas 11": [
    "Umum",
    "Matematika",
    "Fisika",
    "Kimia",
    "Biologi",
    "Ekonomi",
    "Akuntansi",
    "Geografi",
    "Sejarah",
    "Sosiologi",
    "Bahasa Indonesia",
    "Bahasa Inggris",
    "Informatika / Pemrograman",
    "Jaringan Komputer",
    "Sistem Digital",
    "Basis Data"
  ],
  "SMA/SMK Kelas 12": [
    "Umum",
    "Matematika",
    "Fisika",
    "Kimia",
    "Biologi",
    "Ekonomi",
    "Akuntansi",
    "Geografi",
    "Sejarah",
    "Sosiologi",
    "Bahasa Indonesia",
    "Bahasa Inggris",
    "Informatika / Pemrograman",
    "Jaringan Komputer",
    "Sistem Digital",
    "Basis Data"
  ],
  "Mahasiswa": [
    "Umum",
    "Algoritma & Pemrograman",
    "Jaringan Komputer",
    "Cloud Computing",
    "Sistem Digital",
    "Basis Data",
    "AI / Prompt Engineering",
    "Rekayasa Perangkat Lunak",
    "Keamanan Siber",
    "Sistem Operasi",
    "Statistika & Kalkulus",
    "Ekonomi & Bisnis",
    "Manajemen",
    "Hukum",
    "Psikologi",
    "Kedokteran / Kesehatan",
    "Teknik Sipil / Mesin"
  ],
  "Umum": [
    "Umum",
    "Matematika",
    "Sains & Teknologi",
    "Teknologi Informasi",
    "Bisnis & Keuangan",
    "Bahasa",
    "Pengetahuan Umum"
  ]
};

function populateSubjectSelect(selectEl, grade, options = {}) {
  const { includeAllOption = false, includeCustomOption = false, defaultValue = null } = options;
  let list = [];
  if (grade === "all") {
    const allSet = new Set();
    Object.values(SUBJECTS_BY_GRADE).forEach(arr => arr.forEach(s => allSet.add(s)));
    list = Array.from(allSet);
  } else {
    list = SUBJECTS_BY_GRADE[grade] || SUBJECTS_BY_GRADE["Umum"];
  }

  const prev = selectEl.value;
  selectEl.innerHTML = "";

  if (includeAllOption) {
    const optAll = document.createElement("option");
    optAll.value = "all";
    optAll.textContent = "Semua Pelajaran";
    selectEl.appendChild(optAll);
  }

  list.forEach(subj => {
    const opt = document.createElement("option");
    opt.value = subj;
    opt.textContent = subj;
    selectEl.appendChild(opt);
  });

  if (includeCustomOption) {
    const optCustom = document.createElement("option");
    optCustom.value = "Lainnya";
    optCustom.textContent = "Lainnya (Ketik Sendiri)";
    selectEl.appendChild(optCustom);
  }

  if (defaultValue && Array.from(selectEl.options).some(o => o.value === defaultValue)) {
    selectEl.value = defaultValue;
  } else if (Array.from(selectEl.options).some(o => o.value === prev)) {
    selectEl.value = prev;
  }
}
