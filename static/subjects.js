const GRADE_LEVELS = [
  "SD",
  "SMP Kelas 7",
  "SMP Kelas 8",
  "SMP Kelas 9",
  "SMA/SMK Kelas 10",
  "SMA/SMK Kelas 11",
  "SMA/SMK Kelas 12",
  "Mahasiswa",
  "Umum"
];

const SUBJECTS_BY_GRADE = {
  "SD": [
    "Umum",
    "Matematika",
    "IPA (Sains)",
    "IPS",
    "Bahasa Indonesia",
    "Bahasa Inggris",
    "PPKn",
    "Pendidikan Agama",
    "Seni Budaya",
    "PJOK",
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
    "Prakarya",
    "Pendidikan Agama",
    "PJOK"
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
    "Prakarya",
    "Pendidikan Agama",
    "PJOK"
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
    "Prakarya",
    "Pendidikan Agama",
    "PJOK"
  ],
  "SMA/SMK Kelas 10": [
    "Umum",
    "Matematika",
    "Matematika Lanjut",
    "Fisika",
    "Kimia",
    "Biologi",
    "Ekonomi",
    "Geografi",
    "Sejarah",
    "Sosiologi",
    "Antropologi",
    "Bahasa Indonesia",
    "Bahasa Inggris",
    "Bahasa Jepang / Asing",
    "PPKn",
    "Informatika",
    "Seni Budaya",
    "Prakarya & Kewirausahaan"
  ],
  "SMA/SMK Kelas 11": [
    "Umum",
    "Matematika",
    "Matematika Lanjut",
    "Fisika",
    "Kimia",
    "Biologi",
    "Ekonomi",
    "Akuntansi",
    "Geografi",
    "Sejarah",
    "Sosiologi",
    "Antropologi",
    "Bahasa Indonesia",
    "Bahasa Inggris",
    "Bahasa Jepang / Asing",
    "PPKn",
    "Informatika",
    "Seni Budaya",
    "Kewirausahaan"
  ],
  "SMA/SMK Kelas 12": [
    "Umum",
    "Matematika",
    "Matematika Lanjut",
    "Fisika",
    "Kimia",
    "Biologi",
    "Ekonomi",
    "Akuntansi",
    "Geografi",
    "Sejarah",
    "Sosiologi",
    "Antropologi",
    "Bahasa Indonesia",
    "Bahasa Inggris",
    "Bahasa Jepang / Asing",
    "PPKn",
    "Informatika",
    "Seni Budaya",
    "Kewirausahaan"
  ],
  "Mahasiswa": [
    "Umum",
    "Algoritma & Pemrograman",
    "Struktur Data",
    "Jaringan Komputer",
    "Cloud Computing",
    "Sistem Digital",
    "Basis Data",
    "AI / Prompt Engineering",
    "Machine Learning",
    "Rekayasa Perangkat Lunak",
    "Keamanan Siber",
    "Sistem Operasi",
    "Pemrograman Mobile",
    "Pemrograman Web",
    "Interaksi Manusia & Komputer",
    "Statistika & Probabilitas",
    "Kalkulus & Aljabar Linear",
    "Matematika Diskrit",
    "Ekonomi & Bisnis",
    "Kewirausahaan",
    "Manajemen",
    "Akuntansi Keuangan",
    "Hukum",
    "Psikologi",
    "Ilmu Komunikasi",
    "Kedokteran / Kesehatan",
    "Farmasi",
    "Teknik Sipil",
    "Teknik Elektro",
    "Teknik Industri",
    "Arsitektur"
  ],
  "Umum": [
    "Umum",
    "Matematika",
    "Sains & Teknologi",
    "Teknologi Informasi",
    "Bisnis & Keuangan",
    "Kewirausahaan",
    "Bahasa & Sastra",
    "Pengetahuan Umum"
  ]
};

function getSubjectsForGrade(grade) {
  if (!grade || grade === "all" || grade.toLowerCase() === "semua") {
    const allSet = new Set();
    Object.values(SUBJECTS_BY_GRADE).forEach(arr => arr.forEach(s => allSet.add(s)));
    return Array.from(allSet);
  }
  return SUBJECTS_BY_GRADE[grade] || SUBJECTS_BY_GRADE["Umum"];
}

function populateSubjectDatalist(datalistEl, grade, includeAllOption = false) {
  const list = getSubjectsForGrade(grade);
  datalistEl.innerHTML = "";
  if (includeAllOption) {
    const optAll = document.createElement("option");
    optAll.value = "Semua Pelajaran";
    datalistEl.appendChild(optAll);
  }
  list.forEach(subj => {
    const opt = document.createElement("option");
    opt.value = subj;
    datalistEl.appendChild(opt);
  });
}

function populateGradeDatalist(datalistEl, includeAllOption = false) {
  datalistEl.innerHTML = "";
  if (includeAllOption) {
    const optAll = document.createElement("option");
    optAll.value = "Semua Jenjang / Kelas";
    datalistEl.appendChild(optAll);
  }
  GRADE_LEVELS.forEach(g => {
    const opt = document.createElement("option");
    opt.value = g;
    datalistEl.appendChild(opt);
  });
}

function attachComboBox(inputEl, toggleBtn, menuEl, getItemsFn, onSelectFn) {
  const wrap = inputEl.closest(".combo-wrap") || inputEl.parentElement;

  function renderItems(filterText = "") {
    const items = getItemsFn() || [];
    const q = filterText.trim().toLowerCase();
    const filtered = q ? items.filter(it => it.toLowerCase().includes(q)) : items;
    const listToShow = filtered.length > 0 ? filtered : items;

    menuEl.innerHTML = "";
    listToShow.forEach(item => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "combo-item";
      btn.textContent = item;
      btn.addEventListener("mousedown", (e) => {
        e.preventDefault();
        e.stopPropagation();
        inputEl.value = item;
        menuEl.classList.add("hidden");
        if (onSelectFn) onSelectFn(item);
      });
      menuEl.appendChild(btn);
    });
  }

  toggleBtn.addEventListener("mousedown", (e) => {
    e.preventDefault();
    e.stopPropagation();
    const wasHidden = menuEl.classList.contains("hidden");
    document.querySelectorAll(".combo-menu").forEach(m => m.classList.add("hidden"));
    if (wasHidden) {
      renderItems("");
      menuEl.classList.remove("hidden");
    }
  });

  inputEl.addEventListener("input", () => {
    renderItems(inputEl.value);
    menuEl.classList.remove("hidden");
    if (onSelectFn) onSelectFn(inputEl.value);
  });

  if (wrap) {
    wrap.addEventListener("click", (e) => e.stopPropagation());
  }
}

document.addEventListener("click", () => {
  document.querySelectorAll(".combo-menu").forEach(m => m.classList.add("hidden"));
});
