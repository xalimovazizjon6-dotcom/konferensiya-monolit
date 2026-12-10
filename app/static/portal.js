const portalState = {
  token: localStorage.getItem("sciconf_token") || null,
  data: null,
};

const TRACKS = [
  "Sun’iy intellekt",
  "Bulutli texnologiyalar",
  "Kiberxavfsizlik",
  "Kvant hisoblash",
  "Ma’lumotlar fani",
  "Biotexnologiya",
];

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function showToast(msg, isError = false) {
  const container = document.getElementById("toastContainer");
  const el = document.createElement("div");
  el.className = `toast${isError ? " error" : ""}`;
  el.textContent = msg;
  container.appendChild(el);
  setTimeout(() => {
    el.style.opacity = "0";
    setTimeout(() => el.remove(), 250);
  }, 3800);
}

function formatDate(iso) {
  if (!iso) return "";
  return new Date(iso).toLocaleDateString("uz-UZ", {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

async function api(path, options = {}) {
  const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
  if (portalState.token) {
    headers["Authorization"] = `Bearer ${portalState.token}`;
  }
  const res = await fetch(path, { ...options, headers });
  if (res.status === 204) return null;
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = Array.isArray(data.detail)
      ? data.detail.map((e) => `${e.loc?.slice(-1)[0] || ""}: ${e.msg}`).join("; ")
      : data.detail || "Serverda xatolik yuz berdi";
    throw new Error(detail);
  }
  return data;
}

// ==================== THEME ====================
function initTheme() {
  const saved = localStorage.getItem("sciconf_theme") || "aurora-dark";
  document.documentElement.setAttribute("data-theme", saved);
  const syncIcons = (t) => {
    const icon = t === "aurora-dark" ? '<i class="bi bi-sun-fill"></i>' : '<i class="bi bi-moon-stars-fill"></i>';
    const b1 = document.getElementById("themeToggleAuth");
    const b2 = document.getElementById("themeToggleCab");
    if (b1) b1.innerHTML = icon;
    if (b2) b2.innerHTML = icon;
  };
  syncIcons(saved);
  const toggle = () => {
    const cur = document.documentElement.getAttribute("data-theme");
    const next = cur === "aurora-dark" ? "aurora-light" : "aurora-dark";
    document.documentElement.setAttribute("data-theme", next);
    localStorage.setItem("sciconf_theme", next);
    syncIcons(next);
  };
  document.getElementById("themeToggleAuth")?.addEventListener("click", toggle);
  document.getElementById("themeToggleCab")?.addEventListener("click", toggle);
}

// ==================== SCIENTIFIC CANVAS ====================
function initScienceCanvas() {
  const canvas = document.getElementById("scienceCanvas");
  const ctx = canvas.getContext("2d");
  let w = (canvas.width = window.innerWidth);
  let h = (canvas.height = window.innerHeight);

  const mouse = { x: null, y: null, radius: 145 };
  window.addEventListener("mousemove", (e) => { mouse.x = e.clientX; mouse.y = e.clientY; });
  window.addEventListener("mouseleave", () => { mouse.x = null; mouse.y = null; });
  window.addEventListener("resize", () => {
    w = canvas.width = window.innerWidth;
    h = canvas.height = window.innerHeight;
  });

  const palette = ["#38bdf8", "#34d399", "#a78bfa", "#fbbf24", "#f472b6"];
  const nodes = Array.from({ length: Math.min(58, Math.floor((w * h) / 23000)) }, () => ({
    x: Math.random() * w,
    y: Math.random() * h,
    vx: (Math.random() - 0.5) * 0.55,
    vy: (Math.random() - 0.5) * 0.55,
    r: Math.random() * 2.4 + 1.4,
    color: palette[Math.floor(Math.random() * palette.length)],
    pulse: Math.random() * Math.PI * 2,
  }));

  const symbols = ["∑", "π", "λ", "Δ", "∞", "⚛", "✦", "∫", "Ω"];
  const floaters = Array.from({ length: 14 }, () => ({
    x: Math.random() * w,
    y: Math.random() * h,
    vy: -(Math.random() * 0.25 + 0.12),
    vx: (Math.random() - 0.5) * 0.15,
    char: symbols[Math.floor(Math.random() * symbols.length)],
    size: Math.random() * 14 + 13,
    alpha: Math.random() * 0.14 + 0.06,
  }));

  function animate() {
    ctx.clearRect(0, 0, w, h);
    const isLight = document.documentElement.getAttribute("data-theme") === "aurora-light";

    ctx.textAlign = "center";
    for (const f of floaters) {
      f.y += f.vy;
      f.x += f.vx;
      if (f.y < -30) { f.y = h + 30; f.x = Math.random() * w; }
      ctx.font = `600 ${f.size}px "Space Grotesk", sans-serif`;
      ctx.fillStyle = isLight ? `rgba(14,116,144,${f.alpha})` : `rgba(186,230,253,${f.alpha})`;
      ctx.fillText(f.char, f.x, f.y);
    }

    for (let i = 0; i < nodes.length; i++) {
      const a = nodes[i];
      a.pulse += 0.025;
      a.x += a.vx;
      a.y += a.vy;
      if (a.x < 0 || a.x > w) a.vx *= -1;
      if (a.y < 0 || a.y > h) a.vy *= -1;

      if (mouse.x !== null) {
        const dist = Math.hypot(mouse.x - a.x, mouse.y - a.y);
        if (dist < mouse.radius) {
          ctx.beginPath();
          ctx.strokeStyle = `rgba(56, 189, 248, ${(1 - dist / mouse.radius) * 0.42})`;
          ctx.lineWidth = 1;
          ctx.moveTo(a.x, a.y);
          ctx.lineTo(mouse.x, mouse.y);
          ctx.stroke();
        }
      }
      for (let j = i + 1; j < nodes.length; j++) {
        const b = nodes[j];
        const dist = Math.hypot(a.x - b.x, a.y - b.y);
        if (dist < 130) {
          ctx.beginPath();
          ctx.strokeStyle = isLight
            ? `rgba(79,70,229,${(1 - dist / 130) * 0.18})`
            : `rgba(125,211,252,${(1 - dist / 130) * 0.28})`;
          ctx.lineWidth = 0.85;
          ctx.moveTo(a.x, a.y);
          ctx.lineTo(b.x, b.y);
          ctx.stroke();
        }
      }
      ctx.beginPath();
      ctx.arc(a.x, a.y, Math.max(1, a.r + Math.sin(a.pulse) * 0.7), 0, Math.PI * 2);
      ctx.fillStyle = a.color;
      ctx.globalAlpha = isLight ? 0.65 : 0.85;
      ctx.fill();
      ctx.globalAlpha = 1;
    }
    requestAnimationFrame(animate);
  }
  animate();
}

// ==================== DOUBLE-SLIDER CONTROLS ====================
function toggleSlider(showSignUp) {
  const box = document.getElementById("sliderContainer");
  box.classList.toggle("right-panel-active", showSignUp);
}

// ==================== AUTH HANDLERS ====================
function initAuthForms() {
  document.getElementById("signUpSlideBtn").addEventListener("click", () => toggleSlider(true));
  document.getElementById("signInSlideBtn").addEventListener("click", () => toggleSlider(false));

  // Register (Sign Up)
  document.getElementById("portalRegisterForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = document.getElementById("portalRegBtn");
    btn.disabled = true;
    btn.textContent = "Saqlanmoqda...";
    const body = Object.fromEntries(new FormData(e.target).entries());
    try {
      const res = await api("/api/auth/register", {
        method: "POST",
        body: JSON.stringify(body),
      });
      portalState.token = res.access_token;
      localStorage.setItem("sciconf_token", res.access_token);
      showToast(`🎉 Xush kelibsiz, ${res.user.full_name}! Akkauntingiz bazaga saqlandi.`);
      e.target.reset();
      await enterCabinet();
    } catch (err) {
      showToast(err.message, true);
    } finally {
      btn.disabled = false;
      btn.textContent = "✨ Ro‘yxatdan o‘tish";
    }
  });

  // Login (Sign In)
  document.getElementById("portalLoginForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = document.getElementById("portalLoginBtn");
    btn.disabled = true;
    btn.textContent = "Kirilmoqda...";
    const body = Object.fromEntries(new FormData(e.target).entries());
    try {
      const res = await api("/api/auth/login", {
        method: "POST",
        body: JSON.stringify(body),
      });
      portalState.token = res.access_token;
      localStorage.setItem("sciconf_token", res.access_token);
      showToast(`Xush kelibsiz, ${res.user.full_name}! 🎉`);
      await enterCabinet();
    } catch (err) {
      showToast(err.message, true);
    } finally {
      btn.disabled = false;
      btn.textContent = "KIRISH";
    }
  });
}

function prefillAndSlideLogin(username) {
  document.getElementById("loginField").value = username;
  toggleSlider(false);
  document.getElementById("passwordField").focus();
}

// ==================== CABINET ====================
async function enterCabinet() {
  try {
    await loadCabinet();
    document.getElementById("authScreen").classList.add("hidden");
    document.getElementById("cabinetScreen").classList.remove("hidden");
  } catch {
    portalLogout(true);
  }
}

function portalLogout(silent = false) {
  portalState.token = null;
  portalState.data = null;
  localStorage.removeItem("sciconf_token");
  document.getElementById("cabinetScreen").classList.add("hidden");
  document.getElementById("authScreen").classList.remove("hidden");
  if (!silent) showToast("Kabinetdan chiqdingiz");
}

function switchCabTab(tab) {
  document.querySelectorAll("[data-cab-tab]").forEach((b) => {
    b.classList.toggle("active", b.dataset.cabTab === tab);
  });
  ["my-papers", "my-notifs", "accepted"].forEach((t) => {
    document.getElementById(`cab-${t}`).classList.toggle("active", t === tab);
  });
}

async function loadCabinet() {
  const data = await api("/api/portal/my-data");
  portalState.data = data;

  document.getElementById("cabWelcomeName").textContent = data.user.full_name;
  document.getElementById("cabHeaderEmail").textContent = `${data.user.username} · ${data.user.email}`;
  document.getElementById("cabAffiliationPill").textContent = data.author.affiliation;

  const acceptedCount = data.my_papers.filter((p) => p.status_code === "accepted").length;
  document.getElementById("cabTotalPapers").textContent = data.my_papers.length;
  document.getElementById("cabAcceptedPapers").textContent = acceptedCount;
  document.getElementById("cabTotalNotifs").textContent = data.my_notifications.length;

  renderMyPapers(data.my_papers);
  renderMyNotifs(data.my_notifications);
  renderAcceptedPapers(data.accepted_papers);
}

function renderAttachmentButtons(p) {
  let html = "";
  if (p.has_file) {
    html += `<a href="/api/papers/${p.id}/file" target="_blank" class="btn btn-secondary btn-sm" title="${escapeHtml(p.file_name || "Maqola fayli")}">
      <i class="bi bi-file-earmark-pdf-fill"></i> ${escapeHtml((p.file_name || "Faylni ko‘rish").slice(0, 22))}
    </a>`;
  }
  if (p.paper_url) {
    html += `<a href="${escapeHtml(p.paper_url)}" target="_blank" rel="noopener noreferrer" class="btn btn-ghost btn-sm">
      <i class="bi bi-link-45deg"></i> Havola
    </a>`;
  }
  return html ? `<div style="display:flex; gap:8px; flex-wrap:wrap; margin-top:4px;">${html}</div>` : "";
}

function renderMyPapers(papers) {
  const grid = document.getElementById("cabPapersGrid");
  if (!papers.length) {
    grid.innerHTML = `
      <div class="empty-state glass">
        <i class="bi bi-file-earmark-plus" style="font-size:2.4rem; display:block; margin-bottom:10px;"></i>
        Siz hali konferensiyaga maqola topshirmagansiz.<br/><br/>
        <button class="btn btn-primary" onclick="openMyPaperModal()"><i class="bi bi-cloud-arrow-up-fill"></i> Birinchi maqolangizni topshiring</button>
      </div>`;
    return;
  }
  grid.innerHTML = papers
    .map((p) => {
      const keywords = p.keywords.split(",").map((k) => k.trim()).filter(Boolean).slice(0, 4);
      return `
      <article class="card glass">
        <div class="card-top">
          <span class="track-badge"><i class="bi bi-bookmark-star-fill"></i> ${escapeHtml(p.track)}</span>
          <span class="status-badge" style="background:${p.status_color}22; color:${p.status_color}; border-color:${p.status_color}55">
            ● ${escapeHtml(p.status_name)}
          </span>
        </div>
        <h3 class="card-title">${escapeHtml(p.title)}</h3>
        <p class="card-abstract">${escapeHtml(p.abstract)}</p>
        ${renderAttachmentButtons(p)}
        <div class="tags">${keywords.map((k) => `<span class="tag">#${escapeHtml(k)}</span>`).join("")}</div>
        <div class="card-meta">
          <span><i class="bi bi-star-fill text-warning"></i> ${p.avg_score !== null ? p.avg_score + "/10" : "Taqriz kutilmoqda"} (${p.review_count})</span>
          <div style="display:flex; gap:6px;">
            <button class="btn btn-ghost btn-sm" onclick="viewPaperDetail(${p.id})"><i class="bi bi-eye-fill"></i> Ko‘rish</button>
            <button class="btn btn-danger btn-sm" onclick="deleteMyPaper(${p.id})"><i class="bi bi-trash3-fill"></i></button>
          </div>
        </div>
      </article>`;
    })
    .join("");
}

function renderMyNotifs(items) {
  const list = document.getElementById("cabNotifsList");
  if (!items.length) {
    list.innerHTML = `<div class="empty-state glass">📨 Hozircha sizga yuborilgan qabul xabarnomalari yo‘q. Maqolangiz qabul qilinganda bu yerda va Gmail pochtangizda paydo bo‘ladi!</div>`;
    return;
  }
  list.innerHTML = items
    .map(
      (n) => `
    <article class="notif-card glass">
      <span class="pill pill-live" style="margin-bottom:6px;">✓ ${escapeHtml(n.channel.toUpperCase())}</span>
      <h3 class="card-title">${escapeHtml(n.subject)}</h3>
      <div class="notif-message">${escapeHtml(n.message)}</div>
      <div class="muted" style="font-size:0.78rem">🕒 ${formatDate(n.created_at)}</div>
    </article>`
    )
    .join("");
}

function renderAcceptedPapers(papers) {
  const grid = document.getElementById("cabAcceptedGrid");
  if (!papers.length) {
    grid.innerHTML = `<div class="empty-state glass">Hozircha qabul qilingan maqolalar yo‘q.</div>`;
    return;
  }
  grid.innerHTML = papers
    .map(
      (p) => `
    <article class="card glass">
      <div class="card-top">
        <span class="track-badge"><i class="bi bi-bookmark-star-fill"></i> ${escapeHtml(p.track)}</span>
        <span class="status-badge" style="background:#34d39922; color:#34d399; border-color:#34d39955"><i class="bi bi-trophy-fill"></i> Qabul qilingan</span>
      </div>
      <h3 class="card-title">${escapeHtml(p.title)}</h3>
      <p class="card-abstract">${escapeHtml(p.abstract)}</p>
      ${renderAttachmentButtons(p)}
      <div class="card-meta">
        <span><i class="bi bi-person-fill"></i> ${escapeHtml(p.author_name)}</span>
        <span>${p.doi ? `DOI: ${escapeHtml(p.doi)}` : `${p.page_count} bet`}</span>
      </div>
    </article>`
    )
    .join("");
}

function openMyPaperModal() {
  if (!portalState.data?.author?.id) return;
  const trackOpts = TRACKS.map((tr) => `<option value="${tr}">${tr}</option>`).join("");
  openModal(
    "<i class='bi bi-cloud-arrow-up-fill'></i> Yangi ilmiy maqola topshirish",
    `
    <form id="myPaperForm" class="form-grid">
      <div class="form-group full">
        <label>Maqola sarlavhasi *</label>
        <input name="title" required minlength="5" placeholder="Ilmiy maqolangiz nomi..." />
      </div>
      <div class="form-group">
        <label>Ilmiy sho‘ba (Track) *</label>
        <select name="track" required>${trackOpts}</select>
      </div>
      <div class="form-group">
        <label>Sahifalar soni (2–50)</label>
        <input type="number" name="page_count" min="2" max="50" value="8" required />
      </div>
      <div class="form-group full">
        <label>Kalit so‘zlar (vergul bilan) *</label>
        <input name="keywords" required minlength="3" placeholder="sun'iy intellekt, bulut, ta'lim" />
      </div>
      <div class="form-group full">
        <label>Annotatsiya (kamida 20 ta belgi) *</label>
        <textarea name="abstract" rows="3" required minlength="20" placeholder="Tadqiqot maqsadi, metodologiyasi va asosiy natijalari..."></textarea>
      </div>
      <div class="form-group full">
        <label><i class="bi bi-file-earmark-arrow-up-fill"></i> Maqola faylini yuklash (PDF, DOCX, TXT — maks. 5 MB)</label>
        <input type="file" id="myPaperFileInput" accept=".pdf,.doc,.docx,.txt,.png,.jpg" />
      </div>
      <div class="form-group full">
        <label><i class="bi bi-link-45deg"></i> Yoki maqola havolasi / Link (ixtiyoriy — Google Drive, arXiv, Overleaf)</label>
        <input type="url" name="paper_url" placeholder="https://drive.google.com/file/d/..." />
      </div>
      <div class="form-actions full">
        <button type="button" class="btn btn-ghost" onclick="closeModal()">Bekor qilish</button>
        <button type="submit" class="btn btn-primary" id="myPaperSubmitBtn"><i class="bi bi-send-fill"></i> Maqolani yuborish</button>
      </div>
    </form>
  `
  );

  document.getElementById("myPaperForm").onsubmit = async (e) => {
    e.preventDefault();
    const btn = document.getElementById("myPaperSubmitBtn");
    btn.disabled = true;
    btn.innerHTML = '<i class="bi bi-hourglass-split"></i> Yuklanmoqda...';
    const fd = new FormData(e.target);
    const body = {
      title: fd.get("title"),
      track: fd.get("track"),
      page_count: Number(fd.get("page_count")),
      keywords: fd.get("keywords"),
      abstract: fd.get("abstract"),
      paper_url: fd.get("paper_url") || null,
      author_id: portalState.data.author.id,
    };
    try {
      const created = await api("/api/papers", { method: "POST", body: JSON.stringify(body) });
      const fileInput = document.getElementById("myPaperFileInput");
      if (fileInput?.files?.length) {
        const up = new FormData();
        up.append("file", fileInput.files[0]);
        const upRes = await fetch(`/api/papers/${created.id}/upload`, {
          method: "POST",
          body: up,
        });
        if (!upRes.ok) {
          const errData = await upRes.json().catch(() => ({}));
          throw new Error(errData.detail || "Faylni yuklashda xatolik");
        }
      }
      showToast("✨ Maqola va biriktirilgan fayl muvaffaqiyatli yuborildi!");
      closeModal();
      loadCabinet();
    } catch (err) {
      showToast(err.message, true);
    } finally {
      btn.disabled = false;
      btn.innerHTML = '<i class="bi bi-send-fill"></i> Maqolani yuborish';
    }
  };
}

async function viewPaperDetail(id) {
  try {
    const p = await api(`/api/papers/${id}`);
    const reviewsHtml = p.reviews.length
      ? p.reviews
          .map(
            (r) => `
          <div class="card glass" style="padding:12px; margin-top:8px;">
            <div class="card-top">
              <strong>${escapeHtml(r.reviewer_name)}</strong>
              <span class="pill pill-accent"><i class="bi bi-star-fill"></i> ${r.score}/10</span>
            </div>
            <p style="font-size:0.86rem; margin-top:6px;">${escapeHtml(r.comment)}</p>
          </div>`
          )
          .join("")
      : `<p class="muted" style="margin-top:6px;">Hozircha ekspert taqrizi qo‘yilmagan.</p>`;

    openModal(
      "<i class='bi bi-file-earmark-text-fill'></i> Maqola holati va fayllar",
      `
      <div style="display:flex; gap:8px; flex-wrap:wrap; margin-bottom:10px;">
        <span class="track-badge">${escapeHtml(p.track)}</span>
        <span class="status-badge" style="background:${p.status_color}22; color:${p.status_color}; border-color:${p.status_color}55">● ${escapeHtml(p.status_name)}</span>
        ${p.doi ? `<span class="tag">DOI: ${escapeHtml(p.doi)}</span>` : ""}
      </div>
      <h3 style="margin-bottom:8px;">${escapeHtml(p.title)}</h3>
      <p style="font-size:0.9rem; margin-bottom:12px;">${escapeHtml(p.abstract)}</p>
      <div style="margin-bottom:14px;">${renderAttachmentButtons(p)}</div>
      <h4>Ekspert taqrizlari (${p.reviews.length})</h4>
      ${reviewsHtml}
    `
    );
  } catch (err) {
    showToast(err.message, true);
  }
}

async function deleteMyPaper(id) {
  if (!confirm("Maqolani o‘chirishni tasdiqlaysizmi?")) return;
  try {
    await api(`/api/papers/${id}`, { method: "DELETE" });
    showToast("Maqola o‘chirildi");
    loadCabinet();
  } catch (err) {
    showToast(err.message, true);
  }
}

// ==================== MODAL ====================
function openModal(title, html) {
  document.getElementById("modalTitle").innerHTML = title;
  document.getElementById("modalBody").innerHTML = html;
  document.getElementById("modalOverlay").classList.remove("hidden");
}

function closeModal() {
  document.getElementById("modalOverlay").classList.add("hidden");
}

function closeModalOnBackdrop(e) {
  if (e.target.id === "modalOverlay") closeModal();
}

// ==================== BOOTSTRAP ====================
document.addEventListener("DOMContentLoaded", async () => {
  initTheme();
  initScienceCanvas();
  initAuthForms();

  if (portalState.token) {
    await enterCabinet();
  }
});
