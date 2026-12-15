const dropzone = document.getElementById("dropzone");
const fileInput = document.getElementById("fileInput");
const folderInput = document.getElementById("folderInput");
const pickFolderBtn = document.getElementById("pickFolderBtn");
const fileNameLabel = document.getElementById("fileNameLabel");

const numQuestionsSelect = document.getElementById("numQuestions");
const difficultySelect = document.getElementById("difficulty");
const questionTypeSelect = document.getElementById("questionType");
const gradeLevelSelect = document.getElementById("gradeLevel");
const subjectSelect = document.getElementById("subjectSelect");
const customSubjectGroup = document.getElementById("customSubjectGroup");
const customSubjectInput = document.getElementById("customSubject");

const enableImagesToggle = document.getElementById("enableImagesToggle");
const imageMasterHint = document.getElementById("imageMasterHint");
const imageSettingsBody = document.getElementById("imageSettingsBody");
const imageModeSelect = document.getElementById("imageMode");
const imageCompositionBadge = document.getElementById("imageCompositionBadge");
const customImageCountGroup = document.getElementById("customImageCountGroup");
const imageCountSlider = document.getElementById("imageCount");
const imageRangeCaption = document.getElementById("imageRangeCaption");
const imagePlacementGroup = document.getElementById("imagePlacementGroup");
const imagePlacementInput = document.getElementById("imagePlacement");
const imagePlacementHint = document.getElementById("imagePlacementHint");
const placementButtons = document.querySelectorAll("#placementButtons .seg-btn");
const imageFocusGroup = document.getElementById("imageFocusGroup");
const imageFocusSelect = document.getElementById("imageFocus");
const imageFocusHint = document.getElementById("imageFocusHint");

const generateBtn = document.getElementById("generateBtn");
const errorBox = document.getElementById("errorBox");

const emptyState = document.getElementById("emptyState");
const loadingState = document.getElementById("loadingState");
const quizContainer = document.getElementById("quizContainer");
const quizTitle = document.getElementById("quizTitle");
const quizMeta = document.getElementById("quizMeta");
const scoreBadge = document.getElementById("scoreBadge");
const toggleAllKeysBtn = document.getElementById("toggleAllKeysBtn");
const quizList = document.getElementById("quizList");

// Export Dropdown & Publish
const exportToggleBtn = document.getElementById("exportToggleBtn");
const exportMenu = document.getElementById("exportMenu");
const publishQuizBtn = document.getElementById("publishQuizBtn");
const publishBanner = document.getElementById("publishBanner");
const publishUrlText = document.getElementById("publishUrlText");
const copyPublishUrlBtn = document.getElementById("copyPublishUrlBtn");
const openPublishUrlBtn = document.getElementById("openPublishUrlBtn");

// Publish Modal Elements
const publishModalBackdrop = document.getElementById("publishModalBackdrop");
const closePublishModalBtn = document.getElementById("closePublishModalBtn");
const cancelPublishModalBtn = document.getElementById("cancelPublishModalBtn");
const confirmPublishBtn = document.getElementById("confirmPublishBtn");
const pubTitleInput = document.getElementById("pubTitleInput");
const pubDescInput = document.getElementById("pubDescInput");
const pubGradeDisplay = document.getElementById("pubGradeDisplay");
const pubSubjectDisplay = document.getElementById("pubSubjectDisplay");

// Drawer Elements
const menuToggleBtn = document.getElementById("menuToggleBtn");
const closeDrawerBtn = document.getElementById("closeDrawerBtn");
const drawerBackdrop = document.getElementById("drawerBackdrop");
const sideDrawer = document.getElementById("sideDrawer");
const jsonOutput = document.getElementById("jsonOutput");
const imagesGrid = document.getElementById("imagesGrid");
const imgCount = document.getElementById("imgCount");

let selectedFiles = [];
let latestQuizData = null;
let userAnswers = {};
let allKeysVisible = false;

// Drawer Open / Close
function openDrawer() {
  drawerBackdrop.classList.remove("hidden");
  sideDrawer.classList.remove("hidden");
  sideDrawer.setAttribute("aria-hidden", "false");
}

function closeDrawer() {
  drawerBackdrop.classList.add("hidden");
  sideDrawer.classList.add("hidden");
  sideDrawer.setAttribute("aria-hidden", "true");
}

menuToggleBtn.addEventListener("click", openDrawer);
closeDrawerBtn.addEventListener("click", closeDrawer);
drawerBackdrop.addEventListener("click", closeDrawer);

// Drawer Tabs
document.querySelectorAll(".drawer-tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    document.querySelectorAll(".drawer-tab").forEach((t) => t.classList.remove("active"));
    tab.classList.add("active");
    const targetId = tab.dataset.panel;
    document.querySelectorAll(".drawer-panel").forEach((p) => {
      if (p.id === targetId) p.classList.remove("hidden");
      else p.classList.add("hidden");
    });
  });
});

// Export Dropdown Toggle
exportToggleBtn.addEventListener("click", (e) => {
  e.stopPropagation();
  exportMenu.classList.toggle("hidden");
});
document.addEventListener("click", () => exportMenu.classList.add("hidden"));

exportMenu.querySelectorAll("button").forEach((btn) => {
  btn.addEventListener("click", async () => {
    exportMenu.classList.add("hidden");
    if (!latestQuizData) return;
    const fmt = btn.dataset.fmt;
    try {
      const res = await fetch(`/api/export/${fmt}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ quiz: latestQuizData.quiz }),
      });
      if (!res.ok) throw new Error("Gagal mengekspor soal.");
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      const baseName = (latestQuizData.quiz.sumber_file || "kuis").replace(/\.[^.]+$/, "");
      a.download = `soal_${baseName}.${fmt}`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      showError(err.message);
    }
  });
});

const focusHints = {
  campuran: "Contoh: Menanyakan nama komponen maupun cara kerja diagram.",
  identifikasi: "Contoh: \"Apa nama perangkat pada bagian tengah gambar?\"",
  analisis: "Contoh: \"Apa yang terjadi setelah tahap SYN pada diagram?\"",
};

const placementHints = {
  on_question: "Pertanyaan menampilkan 1 gambar, pilihan A–D berupa teks.",
  on_options: "Pertanyaan berupa teks, pilihan A–D menampilkan gambar (butuh ≥ 2 gambar di materi).",
  mixed: "Sebagian soal menaruh gambar di pertanyaan, sebagian lagi di pilihan A–D.",
};

function syncImageControls() {
  const enabled = enableImagesToggle.checked;
  const mode = imageModeSelect.value;
  const qType = questionTypeSelect.value;
  const maxQ = parseInt(numQuestionsSelect.value, 10) || 5;

  if (!enabled) {
    imageSettingsBody.classList.add("hidden");
    imageMasterHint.textContent = "Nonaktif: Semua soal yang dibuat hanya berupa teks tanpa gambar.";
    return;
  }

  imageSettingsBody.classList.remove("hidden");
  imageMasterHint.textContent = "Aktif: Soal akan mengambil gambar dari materi jika tersedia.";

  imageCountSlider.max = maxQ;
  if (parseInt(imageCountSlider.value, 10) > maxQ) {
    imageCountSlider.value = maxQ;
  }

  const imgVal = parseInt(imageCountSlider.value, 10) || 1;
  const textVal = Math.max(0, maxQ - imgVal);
  const pct = Math.round((imgVal / maxQ) * 100);

  if (mode === "custom") {
    customImageCountGroup.classList.remove("hidden");
    imageCompositionBadge.textContent = `${pct}% Gambar`;
    imageRangeCaption.textContent = `${imgVal} soal gambar + ${textVal} soal teks`;
  } else if (mode === "only_images") {
    customImageCountGroup.classList.add("hidden");
    imageCompositionBadge.textContent = "100% Gambar";
  } else {
    customImageCountGroup.classList.add("hidden");
    imageCompositionBadge.textContent = "Otomatis";
  }

  if (qType === "pilihan_ganda" || qType === "campuran") {
    imagePlacementGroup.classList.remove("hidden");
  } else {
    imagePlacementGroup.classList.add("hidden");
  }

  imageFocusHint.textContent = focusHints[imageFocusSelect.value] || "";
  imagePlacementHint.textContent = placementHints[imagePlacementInput.value] || "";
}

placementButtons.forEach((btn) => {
  btn.addEventListener("click", () => {
    placementButtons.forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    imagePlacementInput.value = btn.dataset.val;
    syncImageControls();
  });
});

enableImagesToggle.addEventListener("change", syncImageControls);
imageModeSelect.addEventListener("change", syncImageControls);
numQuestionsSelect.addEventListener("change", syncImageControls);
questionTypeSelect.addEventListener("change", syncImageControls);
imageFocusSelect.addEventListener("change", syncImageControls);
imageCountSlider.addEventListener("input", syncImageControls);
syncImageControls();

function syncSubjectsByGrade() {
  const grade = gradeLevelSelect.value;
  populateSubjectSelect(subjectSelect, grade, {
    includeCustomOption: true,
    defaultValue: grade === "Mahasiswa" ? "Jaringan Komputer" : "Umum",
  });
  if (subjectSelect.value === "Lainnya") {
    customSubjectGroup.classList.remove("hidden");
  } else {
    customSubjectGroup.classList.add("hidden");
  }
}

gradeLevelSelect.addEventListener("change", syncSubjectsByGrade);
syncSubjectsByGrade();

subjectSelect.addEventListener("change", () => {
  if (subjectSelect.value === "Lainnya") {
    customSubjectGroup.classList.remove("hidden");
  } else {
    customSubjectGroup.classList.add("hidden");
  }
});

// Drag & Drop File or Folder
const ALLOWED_EXTS = [".pdf", ".pptx", ".docx", ".zip", ".png", ".jpg", ".jpeg"];

function isSupportedFile(file) {
  const name = (file.name || "").trim().toLowerCase();
  return ALLOWED_EXTS.some((ext) => name.endsWith(ext));
}

// Prevent browser from opening dropped file if dropped slightly outside dropzone
window.addEventListener("dragover", (e) => e.preventDefault());
window.addEventListener("drop", (e) => e.preventDefault());

dropzone.addEventListener("click", () => {
  fileInput.value = "";
  fileInput.click();
});
pickFolderBtn.addEventListener("click", () => {
  folderInput.value = "";
  folderInput.click();
});

dropzone.addEventListener("dragover", (e) => {
  e.preventDefault();
  dropzone.classList.add("dragover");
});
dropzone.addEventListener("dragleave", () => dropzone.classList.remove("dragover"));
dropzone.addEventListener("drop", (e) => {
  e.preventDefault();
  dropzone.classList.remove("dragover");
  if (e.dataTransfer.files.length > 0) setFiles(Array.from(e.dataTransfer.files));
});
fileInput.addEventListener("change", () => {
  if (fileInput.files.length > 0) setFiles(Array.from(fileInput.files));
});
folderInput.addEventListener("change", () => {
  if (folderInput.files.length > 0) setFiles(Array.from(folderInput.files), true);
});

function setFiles(files, isFolder = false) {
  const valid = files.filter(isSupportedFile);
  if (valid.length === 0) {
    showError("Tidak ada file materi yang didukung (PDF, PPTX, DOCX, Gambar, atau ZIP).");
    return;
  }
  selectedFiles = valid;
  if (isFolder || valid.length > 1) {
    const folderName = (valid[0].webkitRelativePath || "").split("/")[0] || "Folder Terpilih";
    fileNameLabel.textContent = `${folderName} (${valid.length} file materi)`;
  } else {
    fileNameLabel.textContent = `${valid[0].name} (${(valid[0].size / 1024).toFixed(1)} KB)`;
  }
  errorBox.classList.add("hidden");
}

function showError(msg) {
  errorBox.textContent = msg;
  errorBox.classList.remove("hidden");
}

// Generate Quiz
generateBtn.addEventListener("click", async () => {
  if (!selectedFiles || selectedFiles.length === 0) {
    showError("Silakan pilih file atau folder materi terlebih dahulu.");
    return;
  }

  errorBox.classList.add("hidden");

  const chosenSubject = subjectSelect.value === "Lainnya"
    ? (customSubjectInput.value.trim() || "Umum")
    : subjectSelect.value;

  const formData = new FormData();
  selectedFiles.forEach((f) => formData.append("files", f));
  formData.append("num_questions", numQuestionsSelect.value);
  formData.append("difficulty", difficultySelect.value);
  formData.append("question_type", questionTypeSelect.value);
  formData.append("grade_level", gradeLevelSelect.value);
  formData.append("subject", chosenSubject);
  formData.append("image_mode", enableImagesToggle.checked ? imageModeSelect.value : "text_only");
  formData.append("image_count", imageCountSlider.value);
  formData.append("image_placement", imagePlacementInput.value);
  formData.append("image_focus", imageFocusSelect.value);

  generateBtn.disabled = true;
  emptyState.classList.add("hidden");
  quizContainer.classList.add("hidden");
  loadingState.classList.remove("hidden");

  try {
    const res = await fetch("/api/generate", {
      method: "POST",
      body: formData,
    });
    const data = await res.json();

    if (!res.ok || data.error) {
      throw new Error(data.error || "Terjadi kesalahan saat membuat kuis.");
    }

    latestQuizData = data;
    renderAll(data);
  } catch (err) {
    showError(err.message);
    emptyState.classList.remove("hidden");
  } finally {
    loadingState.classList.add("hidden");
    generateBtn.disabled = false;
  }
});

function updateScore() {
  if (!latestQuizData) return;
  const gradable = latestQuizData.quiz.daftar_soal.filter((s) => s.tipe !== "esai");
  if (gradable.length === 0) {
    scoreBadge.classList.add("hidden");
    return;
  }
  scoreBadge.classList.remove("hidden");

  let correctCount = 0;
  gradable.forEach((s) => {
    if (userAnswers[s.no] === s.kunci_jawaban) correctCount++;
  });
  const percent = Math.round((correctCount / gradable.length) * 100);
  scoreBadge.textContent = `Skor: ${percent}%`;
}

function revealCardKey(card, soal, show) {
  const keyBox = card.querySelector(".explanation-box");
  const toggleBtn = card.querySelector(".key-toggle-btn");
  const optionButtons = card.querySelectorAll(".option-btn");

  if (show) {
    optionButtons.forEach((btn) => {
      const iconSpan = btn.querySelector(".option-status-icon");
      btn.classList.remove("correct", "wrong");
      if (btn.dataset.key === soal.kunci_jawaban) {
        btn.classList.add("correct");
        if (iconSpan) iconSpan.textContent = "✓";
      } else {
        btn.classList.add("wrong");
        if (iconSpan) iconSpan.textContent = "✕";
      }
    });
    keyBox.classList.remove("hidden");
    if (toggleBtn) toggleBtn.textContent = "Sembunyikan Kunci";
  } else {
    optionButtons.forEach((btn) => {
      const iconSpan = btn.querySelector(".option-status-icon");
      btn.classList.remove("correct", "wrong");
      if (iconSpan) iconSpan.textContent = "";
    });
    keyBox.classList.add("hidden");
    if (toggleBtn) toggleBtn.textContent = "Lihat Kunci Jawaban";
  }
}

function renderAll(data) {
  const { meta, quiz } = data;
  userAnswers = {};
  allKeysVisible = false;
  toggleAllKeysBtn.textContent = "Tampilkan Semua Kunci";

  quizTitle.textContent = quiz.judul_materi || meta.filename;
  const gradeTxt = quiz.jenjang_kelas || "Umum";
  const subjTxt = quiz.mata_pelajaran || "Umum";
  quizMeta.textContent = `${quiz.daftar_soal.length} Soal • ${gradeTxt} • ${subjTxt} • Sumber: ${meta.filename}`;
  publishBanner.classList.add("hidden");
  publishQuizBtn.disabled = false;
  publishQuizBtn.textContent = "Publish untuk Umum";
  updateScore();

  quizList.innerHTML = "";
  quiz.daftar_soal.forEach((soal) => {
    const card = document.createElement("div");
    card.className = "quiz-card";
    card.dataset.no = soal.no;

    const imageHtml = soal.image_url
      ? `<div class="quiz-image-wrap">
           <img src="${soal.image_url}" alt="Gambar Soal ${soal.no}" />
         </div>`
      : "";

    let answerAreaHtml = "";
    if (soal.tipe !== "esai") {
      const entries = Object.entries(soal.opsi || {});
      const hasImageOptions = entries.some(([, v]) => typeof v === "object" && v !== null && v.image_url);
      const listClass = hasImageOptions ? "options-list options-image-grid" : "options-list";

      const itemsHtml = entries
        .map(([key, val]) => {
          if (typeof val === "object" && val !== null) {
            return `<button class="option-btn option-img-card" data-key="${key}">
              <div style="display:flex;justify-content:space-between;align-items:center;width:100%;">
                <div class="option-content">
                  <span class="option-key">${key}.</span>
                  <span>${val.teks || ""}</span>
                </div>
                <span class="option-status-icon"></span>
              </div>
              ${val.image_url ? `<img src="${val.image_url}" alt="Opsi ${key}" />` : ""}
            </button>`;
          }
          return `<button class="option-btn" data-key="${key}">
            <div class="option-content">
              <span class="option-key">${key}.</span>
              <span>${val}</span>
            </div>
            <span class="option-status-icon"></span>
          </button>`;
        })
        .join("");

      answerAreaHtml = `<div class="${listClass}">${itemsHtml}</div>`;
    }

    const tipeLabel = soal.tipe === "benar_salah" ? "Benar / Salah" : soal.tipe === "esai" ? "Esai" : "Pilihan Ganda";

    card.innerHTML = `
      <div class="quiz-card-top">
        <span class="quiz-num">Soal ${soal.no} • ${tipeLabel}</span>
        <span class="quiz-page">Halaman ${soal.sumber_halaman || "-"}</span>
      </div>
      <div class="quiz-question">${soal.pertanyaan}</div>
      ${imageHtml}
      ${answerAreaHtml}
      <div class="card-footer-actions">
        <button type="button" class="key-toggle-btn">Lihat Kunci Jawaban</button>
      </div>
      <div class="explanation-box hidden">
        <strong>Kunci Jawaban:</strong> ${soal.kunci_jawaban}
      </div>
    `;

    const toggleBtn = card.querySelector(".key-toggle-btn");
    const keyBox = card.querySelector(".explanation-box");

    toggleBtn.addEventListener("click", () => {
      const isHidden = keyBox.classList.contains("hidden");
      revealCardKey(card, soal, isHidden);
    });

    const optionButtons = card.querySelectorAll(".option-btn");
    optionButtons.forEach((btn) => {
      btn.addEventListener("click", () => {
        userAnswers[soal.no] = btn.dataset.key;
        updateScore();
        revealCardKey(card, soal, true);
      });
    });

    quizList.appendChild(card);
  });

  quizContainer.classList.remove("hidden");

  // Populate Drawer: JSON & Images
  jsonOutput.textContent = JSON.stringify(quiz, null, 2);
  imgCount.textContent = meta.extracted_images.length;

  imagesGrid.innerHTML = "";
  if (meta.extracted_images.length === 0) {
    imagesGrid.innerHTML = `<p class="muted-note">Tidak ada gambar yang ditemukan di materi ini.</p>`;
  } else {
    meta.extracted_images.forEach((img) => {
      const item = document.createElement("div");
      item.className = "img-card";
      item.innerHTML = `
        <img src="${img.url}" alt="${img.id}" />
        <div class="img-card-body">
          <div><strong>${img.id}</strong> (Halaman ${img.page}) &bull; ${img.width}x${img.height}px</div>
          <div style="margin-top:4px"><a href="${img.url}" target="_blank">${img.url}</a></div>
        </div>
      `;
      imagesGrid.appendChild(item);
    });
  }
}

toggleAllKeysBtn.addEventListener("click", () => {
  if (!latestQuizData) return;
  allKeysVisible = !allKeysVisible;
  toggleAllKeysBtn.textContent = allKeysVisible ? "Sembunyikan Semua Kunci" : "Tampilkan Semua Kunci";
  latestQuizData.quiz.daftar_soal.forEach((soal) => {
    const card = quizList.querySelector(`.quiz-card[data-no="${soal.no}"]`);
    if (card) revealCardKey(card, soal, allKeysVisible);
  });
});

// Open Publish Modal with pre-filled details
publishQuizBtn.addEventListener("click", () => {
  if (!latestQuizData) return;
  const q = latestQuizData.quiz;
  pubTitleInput.value = q.judul_materi || "Kuis Materi";
  pubDescInput.value = q.deskripsi || `Kuis latihan dari materi ${q.sumber_file || "pembelajaran"}.`;
  pubGradeDisplay.value = q.jenjang_kelas || "Umum";
  pubSubjectDisplay.value = q.mata_pelajaran || "Umum";
  publishModalBackdrop.classList.remove("hidden");
});

function closePublishModal() {
  publishModalBackdrop.classList.add("hidden");
}
closePublishModalBtn.addEventListener("click", closePublishModal);
cancelPublishModalBtn.addEventListener("click", closePublishModal);
publishModalBackdrop.addEventListener("click", (e) => {
  if (e.target === publishModalBackdrop) closePublishModal();
});

confirmPublishBtn.addEventListener("click", async () => {
  if (!latestQuizData) return;
  latestQuizData.quiz.judul_materi = pubTitleInput.value.trim() || latestQuizData.quiz.judul_materi;
  latestQuizData.quiz.deskripsi = pubDescInput.value.trim();

  confirmPublishBtn.disabled = true;
  confirmPublishBtn.textContent = "Mempublikasikan...";
  try {
    const res = await fetch("/api/publish", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ quiz: latestQuizData.quiz }),
    });
    const data = await res.json();
    if (!res.ok || data.error) throw new Error(data.error || "Gagal mempublikasikan kuis.");
    quizTitle.textContent = latestQuizData.quiz.judul_materi;
    publishUrlText.textContent = data.full_url;
    openPublishUrlBtn.href = data.url;
    publishBanner.classList.remove("hidden");
    publishQuizBtn.disabled = true;
    publishQuizBtn.textContent = "Sudah Dipublish ✓";
    closePublishModal();
  } catch (err) {
    showError(err.message);
  } finally {
    confirmPublishBtn.disabled = false;
    confirmPublishBtn.textContent = "Publish Sekarang";
  }
});

copyPublishUrlBtn.addEventListener("click", async () => {
  const url = publishUrlText.textContent.trim();
  if (!url) return;
  await navigator.clipboard.writeText(url);
  copyPublishUrlBtn.textContent = "Tersalin!";
  setTimeout(() => (copyPublishUrlBtn.textContent = "Salin Link"), 1500);
});

// Copy & Download JSON inside Drawer
document.getElementById("copyJsonBtn").addEventListener("click", async () => {
  if (!latestQuizData) return;
  await navigator.clipboard.writeText(JSON.stringify(latestQuizData.quiz, null, 2));
  const btn = document.getElementById("copyJsonBtn");
  btn.textContent = "Tersalin!";
  setTimeout(() => (btn.textContent = "Salin JSON"), 1500);
});

document.getElementById("downloadJsonBtn").addEventListener("click", () => {
  if (!latestQuizData) return;
  const quiz = latestQuizData.quiz;
  const blob = new Blob([JSON.stringify(quiz, null, 2)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `kuis_${(quiz.sumber_file || "materi").replace(/\.[^.]+$/, "")}.json`;
  a.click();
  URL.revokeObjectURL(url);
});
