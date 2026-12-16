// Hanya metadata untuk pencarian dan contoh. Prediksi selalu dari FastAPI.
const INTENTS = [
  {
    "id": "masalah_teknis",
    "samples": 130,
    "kategori": "Komplain & Dukungan Teknis",
    "contoh": "Portal mahasiswa error terus dan tidak bisa dibuka di browser"
  },
  {
    "id": "di_luar_topik",
    "samples": 130,
    "kategori": "Di Luar Topik",
    "contoh": "Resep nasi goreng enak apa ya?"
  },
  {
    "id": "komplain_layanan",
    "samples": 120,
    "kategori": "Komplain & Dukungan Teknis",
    "contoh": "Saya mau komplain pelayanan admin kampus yang sangat lambat"
  },
  {
    "id": "masalah_pembayaran",
    "samples": 117,
    "kategori": "Pembayaran",
    "contoh": "Saya sudah transfer uang kuliah tapi status pembayaran belum masuk"
  },
  {
    "id": "permohonan_surat",
    "samples": 109,
    "kategori": "Pelacakan & Permohonan",
    "contoh": "Bagaimana cara mengajukan surat keterangan aktif kuliah?"
  },
  {
    "id": "krs_enrollment",
    "samples": 100,
    "kategori": "Informasi Akademik & Layanan",
    "contoh": "Kapan periode pengisian KRS dan gimana kalau kelasnya penuh?"
  },
  {
    "id": "info_biaya_kuliah",
    "samples": 90,
    "kategori": "Pembayaran",
    "contoh": "Berapa rincian biaya kuliah semester ini dan cara cicilannya?"
  },
  {
    "id": "jadwal_akademik",
    "samples": 90,
    "kategori": "Informasi Akademik & Layanan",
    "contoh": "Di mana saya bisa melihat jadwal kuliah dan jadwal ujian UTS?"
  },
  {
    "id": "akun_login_password",
    "samples": 89,
    "kategori": "Manajemen Akun",
    "contoh": "Saya lupa password akun mahasiswa dan OTP tidak masuk"
  },
  {
    "id": "nilai_transkrip",
    "samples": 89,
    "kategori": "Informasi Akademik & Layanan",
    "contoh": "Kenapa nilai mata kuliah saya belum muncul di KHS dan transkrip?"
  },
  {
    "id": "fasilitas_kampus",
    "samples": 86,
    "kategori": "Informasi Akademik & Layanan",
    "contoh": "Jam operasional perpustakaan dan lab komputer kampus sampai jam berapa?"
  },
  {
    "id": "magang_karier",
    "samples": 80,
    "kategori": "Informasi Akademik & Layanan",
    "contoh": "Info program magang, job fair, dan konversi SKS magang"
  },
  {
    "id": "refund_dana",
    "samples": 79,
    "kategori": "Refund & Pengembalian",
    "contoh": "Bagaimana prosedur pengajuan refund kelebihan bayar uang kuliah?"
  },
  {
    "id": "status_dokumen",
    "samples": 79,
    "kategori": "Pelacakan & Permohonan",
    "contoh": "Saya mau cek status pengajuan surat saya yang sudah lewat estimasi"
  },
  {
    "id": "beasiswa",
    "samples": 78,
    "kategori": "Informasi Akademik & Layanan",
    "contoh": "Apa saja syarat pendaftaran beasiswa prestasi semester depan?"
  },
  {
    "id": "cuti_administrasi",
    "samples": 77,
    "kategori": "Informasi Akademik & Layanan",
    "contoh": "Bagaimana syarat mengajukan cuti akademik atau pindah prodi?"
  },
  {
    "id": "akun_ubah_data",
    "samples": 70,
    "kategori": "Manajemen Akun",
    "contoh": "Bagaimana cara mengubah nomor HP, alamat, atau koreksi nama di portal?"
  },
  {
    "id": "hubungi_staf",
    "samples": 66,
    "kategori": "Komplain & Dukungan Teknis",
    "contoh": "Saya ingin bicara langsung dengan staf layanan mahasiswa"
  },
  {
    "id": "sapaan",
    "samples": 51,
    "kategori": "Percakapan Umum",
    "contoh": "Halo, selamat pagi!"
  },
  {
    "id": "terima_kasih",
    "samples": 48,
    "kategori": "Percakapan Umum",
    "contoh": "Terima kasih banyak atas bantuannya!"
  },
  {
    "id": "perpisahan",
    "samples": 37,
    "kategori": "Percakapan Umum",
    "contoh": "Sampai jumpa, dadah!"
  }
];

const CATEGORY_META = [
  { name: "Semua Layanan", emoji: "✨" },
  { name: "Informasi Akademik & Layanan", emoji: "🎓" },
  { name: "Pembayaran", emoji: "💳" },
  { name: "Refund & Pengembalian", emoji: "💸" },
  { name: "Manajemen Akun", emoji: "🔐" },
  { name: "Pelacakan & Permohonan", emoji: "📄" },
  { name: "Komplain & Dukungan Teknis", emoji: "🛠️" },
  { name: "Di Luar Topik", emoji: "💭" },
  { name: "Percakapan Umum", emoji: "💬" },
];

const QUICK_STARTERS = [
  "Kapan periode KRS kalau kelas penuh?",
  "Sudah transfer tapi pembayaran belum masuk",
  "Lupa password akun mahasiswa",
  "Cara ajukan surat keterangan aktif",
  "Syarat pendaftaran beasiswa",
];

const chatMessages = document.getElementById("chat-messages");
const chatForm = document.getElementById("chat-form");
const chatInput = document.getElementById("chat-input");
const quickPromptsEl = document.getElementById("quick-prompts");
const categoryNavEl = document.getElementById("category-nav");
const intentListEl = document.getElementById("intent-list");
const intentSearchEl = document.getElementById("intent-search");
const reset = document.getElementById("reset-chat");
const connPill = document.getElementById("conn-pill");
const connText = document.getElementById("conn-text");
const lastIntentName = document.getElementById("last-intent-name");
const lastIntentCat = document.getElementById("last-intent-cat");
const lastIntentConf = document.getElementById("last-intent-conf");


let activeCategory = "Semua Layanan";
let busy = false;

function formatTime() {
  return new Date().toLocaleTimeString("id-ID", {
    hour: "2-digit",
    minute: "2-digit",
  });
}

function appendMessage(role, text, meta = null) {
  const row = document.createElement("div");
  row.className = "msg-row " + role;

  const bubble = document.createElement("div");
  bubble.className = "bubble";
  bubble.textContent = text;

  if (role === "bot" && meta) {
    const tags = document.createElement("div");
    tags.className = "bot-tags";
    const entries = [
      ["intent-tag", meta.intent],
      ["cat-tag", meta.kategori],
      ["conf-tag", (meta.confidence * 100).toFixed(1) + "%"]
    ];
    if (meta.fallback) entries.push(["fallback-tag", meta.reason === "low_confidence" ? "Perlu klarifikasi" : "Di luar topik"]);
    for (const [cls, label] of entries) {
      const tag = document.createElement("span");
      tag.className = cls;
      tag.textContent = label;
      tags.appendChild(tag);
    }
    bubble.appendChild(tags);
  }

  const timeEl = document.createElement("div");
  timeEl.className = "msg-time";
  timeEl.textContent = formatTime();

  row.appendChild(bubble);
  row.appendChild(timeEl);
  chatMessages.appendChild(row);
  chatMessages.scrollTop = chatMessages.scrollHeight;
}

function showTyping() {
  const row = document.createElement("div");
  row.className = "msg-row bot";
  row.id = "typing-indicator";
  row.innerHTML = `
    <div class="bubble">
      <div class="typing-dots"><span></span><span></span><span></span></div>
    </div>
  `;
  chatMessages.appendChild(row);
  chatMessages.scrollTop = chatMessages.scrollHeight;
}

function hideTyping() {
  const el = document.getElementById("typing-indicator");
  if (el) el.remove();
}

function connection(ok) {
  connPill.className = "conn-pill " + (ok ? "conn-online" : "conn-error");
  connText.textContent = ok ? "Terhubung" : "Terputus";
}

function setBusy(value) {
  busy = value;
  reset.disabled = value;
  chatInput.readOnly = value;
  chatMessages.setAttribute("aria-busy", String(value));
  document.querySelectorAll(".btn-send,.intent-item,.qchip").forEach(btn => btn.disabled = value);
}

async function sendUserMessage(text) {
  const trimmed = text.trim();
  if (busy || !trimmed) return;
  setBusy(true);
  appendMessage("user", trimmed);
  chatInput.value = "";
  showTyping();
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 60000);
  try {
    const response = await fetch("/chat", {
      method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({text: trimmed, model: "transformer"}),
      signal: controller.signal
    });
    if (response.status === 422) {
      hideTyping();
      appendMessage("bot", "Ketik pertanyaan yang berisi teks, maksimal 1.000 karakter.");
      chatInput.value = trimmed;
      return;
    }
    if (!response.ok) throw new Error("API " + response.status);
    const data = await response.json();
    if (data.model !== "transformer" || !Number.isFinite(data.confidence) ||
        typeof data.respons !== "string" || typeof data.intent !== "string") {
      throw new Error("Respons API tidak lengkap");
    }
    hideTyping();
    connection(true);
    appendMessage("bot", data.respons, data);
    lastIntentName.textContent = data.intent;
    lastIntentCat.textContent = "Kategori: " + data.kategori;
    lastIntentConf.textContent = "Confidence: " + (data.confidence * 100).toFixed(1) + "%";
  } catch (error) {
    hideTyping();
    connection(false);
    appendMessage("bot", "Belum ada jawaban dari server. Periksa terminal FastAPI, lalu tekan Kirim untuk mencoba lagi.");
    chatInput.value = trimmed;
    clearInspector();
  } finally {
    clearTimeout(timer);
    setBusy(false);
    chatInput.focus();
  }
}

function renderCategories() {
  categoryNavEl.innerHTML = "";
  CATEGORY_META.forEach((cat) => {
    const count =
      cat.name === "Semua Layanan"
        ? INTENTS.length
        : INTENTS.filter((i) => i.kategori === cat.name).length;

    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "cat-btn" + (activeCategory === cat.name ? " active" : "");
    btn.innerHTML = `
      <span class="cat-left">
        <span class="cat-emoji">${cat.emoji}</span>
        <span class="cat-name">${cat.name}</span>
      </span>
      <span class="cat-count">${count}</span>
    `;
    btn.title = cat.name;
    btn.addEventListener("click", () => {
      activeCategory = cat.name;
      renderCategories();
      renderIntents();
    });
    categoryNavEl.appendChild(btn);
  });
}

function renderIntents() {
  const q = intentSearchEl.value.trim().toLowerCase();
  const list = INTENTS.filter((i) => {
    const matchCat = activeCategory === "Semua Layanan" || i.kategori === activeCategory;
    const matchQ =
      !q ||
      i.id.toLowerCase().includes(q) ||
      i.kategori.toLowerCase().includes(q) ||
      i.contoh.toLowerCase().includes(q);
    return matchCat && matchQ;
  });

  intentListEl.innerHTML = "";
  if (!list.length) intentListEl.textContent = "Tidak ada intent yang cocok.";
  list.forEach((item) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "intent-item";
    btn.disabled = busy;
    btn.title = item.contoh;
    btn.innerHTML = `
      <div class="intent-item-top">
        <span class="intent-code">${item.id}</span>
        <span class="intent-samples">${item.samples} data</span>
      </div>
      <div class="intent-cat-sub">${item.kategori}</div>
    `;
    btn.addEventListener("click", () => sendUserMessage(item.contoh));
    intentListEl.appendChild(btn);
  });
}

function renderQuickPrompts() {
  quickPromptsEl.innerHTML = "";
  QUICK_STARTERS.forEach((prompt) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "qchip";
    btn.textContent = prompt;
    btn.addEventListener("click", () => sendUserMessage(prompt));
    quickPromptsEl.appendChild(btn);
  });
}

function clearInspector() {
  lastIntentName.textContent = "Belum ada prediksi";
  lastIntentCat.textContent = "Kategori: —";
  lastIntentConf.textContent = "Confidence: —";
}

function initChat() {
  chatMessages.replaceChildren();
  chatInput.value = "";
  clearInspector();
  appendMessage("bot", "Halo! Aku bisa membantu seputar KRS, jadwal, pembayaran, dan layanan BINUS. Apa yang ingin kamu tanyakan?");
}

async function checkApi() {
  try {
    const res = await fetch("/health", {cache: "no-store"});
    const health = await res.json();
    if (!busy) connection(res.ok && health.status === "ok" && health.model === "transformer");
  } catch {
    if (!busy) connection(false);
  }
}

chatForm.addEventListener("submit", (e) => {
  e.preventDefault();
  sendUserMessage(chatInput.value);
});

document.getElementById("reset-chat").addEventListener("click", initChat);
intentSearchEl.addEventListener("input", renderIntents);

renderCategories();
renderIntents();
renderQuickPrompts();
initChat();
checkApi();
